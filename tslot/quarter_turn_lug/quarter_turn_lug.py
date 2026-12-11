"""Drop-in quarter-turn T-slot locking lug component.

Drops straight into a T-slot opening and locks with a 90° turn, featuring
sweep corners on an arc centred on the turn axis, optional square stop
shoulders that bear on the cavity walls at exactly 90°, and 45° back bevels to
clear diagonal extrusion webs (such as TNUTZ EX-1515).

Also provides a reusable 2-piece sliding dovetail interface so parent models
can print support-free in their ideal orientation while the lug prints flat on
its side for maximum tensile and torsional layer strength:
- ``slide_axis="Z"``: vertical bottom-entry half-dovetail with a self-supporting
  45° top stop (for upright-printed parts like ``panel_mount_block``).
- ``slide_axis="Y"``: side-entry symmetric dovetail with a closed floor stop
  (for side-printed parts like ``tslot_hook``).
"""

from __future__ import annotations

__role__ = "component"

from dataclasses import dataclass
import math
from typing import Literal, Optional

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    FontStyle,
    Location,
    Locations,
    Mode,
    Part,
    Plane,
    Polygon,
    Pos,
    Rectangle,
    Rot,
    Text,
    extrude,
    fillet,
    insert,
    loft,
)
from slidercad import base_preset, group, param, register_libraries, run_model

register_libraries(__file__)
from tslot.tslot_extrusion import TslotExtrusionParams, create_tslot_extrusion
from tslot.tslot_profile import TSlotProfileParams

# ==============================================================================
# Standardized Export Configuration
# ==============================================================================
EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)


@base_preset(
    "Snug Cam Fit",
    desc="Drop-in quarter-turn T-lug with sweeping cam corners, 45° web bevels, and 90° hard stop",
)
@dataclass
class QuarterTurnLugParams:
    """Clearances, head thickness, cam-stop geometry, and dovetail fit for quarter-turn T-lugs."""

    profile: TSlotProfileParams = group(TSlotProfileParams, preset="15_series")
    standalone_style: Literal["test_plug", "dovetail_vertical", "dovetail_side"] = param(
        "dovetail_side",
        label="Standalone Output",
        desc="Thumb-turn test plug, vertical 45° half-dovetail insert, or symmetric side-entry dovetail insert",
    )
    width_clearance: float = param(
        0.25,
        label="Slot Width Clearance",
        desc="Per-side clearance between the lug neck/head width and the slot opening",
        unit="mm", min=0.05, max=0.8, step=0.05,
    )
    cavity_clearance: float = param(
        0.2,
        label="Sweep Clearance",
        desc="Per-side clearance between the cavity walls and the rounded T-head corners that lead the turn",
        unit="mm", min=0.05, max=1.0, step=0.05,
    )
    neck_clearance: float = param(
        0.05,
        label="Neck Length Offset",
        desc="Neck offset relative to extrusion lip thickness (0 = flush behind lip)",
        unit="mm", min=-0.2, max=0.8, step=0.05,
    )
    head_thickness: Optional[float] = param(
        None,
        label="T-Head Depth Override",
        desc="Axial thickness of the locking T-head (Auto fills down to the slot floor to bottom out cleanly)",
        unit="mm", min=2.0, max=14.0, step=0.1,
    )
    floor_clearance: float = param(
        0.25,
        label="Slot Floor Clearance",
        desc="Clearance between the back of the lug and the slot floor when auto-sizing depth",
        unit="mm", min=0.05, max=2.0, step=0.05,
    )
    rotation_stop: bool = param(
        True,
        label="90° Rotation Stop",
        desc="Square stop shoulders on two diagonal quadrants that bear on the cavity walls at 90°",
    )
    turn_direction: Literal["clockwise", "counterclockwise"] = param(
        "clockwise",
        label="Lock Turn Direction",
        desc="Quarter-turn direction to lock (viewed from outside the extrusion face)",
        when={"rotation_stop": True},
    )
    stop_clearance: float = param(
        0.0,
        label="Stop Clearance",
        desc="Per-side gap between the square stop shoulders and the cavity walls at 90° (0 = stops at exactly 90°, negative = snug wedge just before 90°)",
        unit="mm", min=-0.2, max=0.5, step=0.05,
        when={"rotation_stop": True},
    )
    lead_in_chamfer: float = param(
        0.5,
        label="Back Lead-In Chamfer",
        desc="Chamfer on the back face of the T-head for smooth drop-in insertion",
        unit="mm", min=0.0, max=1.5, step=0.1,
    )
    dovetail_clearance: float = param(
        0.15,
        label="Dovetail Fit Clearance",
        desc="Per-side sliding clearance between the lug dovetail tenon and parent socket",
        unit="mm", min=0.05, max=0.5, step=0.05,
        when={"standalone_style": ["dovetail_vertical", "dovetail_side"]},
    )
    test_label: Optional[str] = param(
        None,
        label="Test Plug Marking",
        desc="Text debossed on the test plug handle, up to 3 lines split by / (Auto stamps W width, S stop and N neck clearances; empty string disables)",
        when={"standalone_style": "test_plug"},
    )


@dataclass(frozen=True)
class DovetailSpec:
    """Computed sliding-dovetail geometry shared by a lug tenon and its parent socket."""

    slide_axis: Literal["Z", "Y"]
    neck_w: float
    depth: float
    flare: float
    clearance: float
    # Used when slide_axis == "Z" (45°-stopped bottom-entry half-dovetail):
    z_bottom: float = 0.0
    z_back: float = 0.0
    # Used when slide_axis == "Y" (side-entry symmetric dovetail):
    open_y_extent: float = 0.0
    open_side: Literal["-Y", "+Y"] = "-Y"


def _neck_width(params: QuarterTurnLugParams, profile: TSlotProfileParams) -> float:
    return max(2.5, profile.slot_opening - 2.0 * params.width_clearance)


def compute_dovetail_spec(
    params: QuarterTurnLugParams,
    profile: TSlotProfileParams,
    *,
    slide_axis: Literal["Z", "Y"],
    max_depth: float = 4.2,
    max_flare: float = 3.2,
    z_bottom: float = -10.0,
    max_z_top: float = 12.0,
    open_y_extent: float = 14.0,
    open_side: Literal["-Y", "+Y"] = "-Y",
) -> DovetailSpec:
    """Compute validated dovetail dimensions for either upright (``Z``) or side-printed (``Y``) hosts."""
    neck_w = _neck_width(params, profile)
    depth = max(2.2, min(4.2, max_depth))
    flare = max(1.0, min(3.2, depth * 0.75, max_flare))
    tol = params.dovetail_clearance

    if slide_axis == "Z":
        tol_z_45 = tol * math.sqrt(2.0)
        max_z_back = max_z_top - depth - tol_z_45 - 1.5
        z_back = min(max_z_back, max(neck_w / 2.0 + 1.0, 5.2))
        neck_overlap = min(1.5, depth * 0.5)
        if z_back + (depth - neck_overlap) <= neck_w / 2.0 + 0.3:
            raise ValueError(
                "Insufficient ceiling height above the lug neck for a 45°-stopped dovetail."
            )
        return DovetailSpec(
            slide_axis="Z",
            neck_w=neck_w,
            depth=depth,
            flare=flare,
            clearance=tol,
            z_bottom=z_bottom,
            z_back=z_back,
        )

    return DovetailSpec(
        slide_axis="Y",
        neck_w=neck_w,
        depth=depth,
        flare=flare,
        clearance=tol,
        open_y_extent=open_y_extent,
        open_side=open_side,
    )


def create_lug_dovetail_socket(
    spec: DovetailSpec,
    *,
    sweep_width: float = 60.0,
) -> Part:
    """Build the matching dovetail socket cutter (subtract from host via ``Mode.SUBTRACT``)."""
    tol = spec.clearance
    slope = spec.flare / spec.depth
    tol_slope = tol * math.hypot(spec.depth, spec.flare) / spec.depth
    x_open = -0.5
    x_back = spec.depth + tol

    if spec.slide_axis == "Z":
        tol_z_45 = tol * math.sqrt(2.0)
        y0 = -spec.neck_w / 2.0 - tol
        y1_nom = spec.neck_w / 2.0
        y_open_top = y1_nom + tol_slope + slope * x_open
        y_back_top = y1_nom + tol_slope + slope * x_back
        z_roof_open = spec.z_back + tol_z_45 + (spec.depth - x_open)
        z_roof_back = spec.z_back + tol_z_45 + (spec.depth - x_back)
        z_sock_min = spec.z_bottom - 0.5

        with BuildPart() as cutter:
            with BuildSketch(Plane.XY.offset(z_sock_min)):
                Polygon(
                    (x_open, y0),
                    (x_back, y0),
                    (x_back, y_back_top),
                    (x_open, y_open_top),
                    align=Align.NONE,
                )
            extrude(amount=(z_roof_open - z_sock_min) + 1.0)
            with BuildSketch(Plane.XZ):
                Polygon(
                    (x_open - 0.5, z_sock_min - 0.5),
                    (x_back + 0.5, z_sock_min - 0.5),
                    (x_back + 0.5, z_roof_back - 0.5),
                    (x_open - 0.5, z_roof_open + 0.5),
                    align=Align.NONE,
                )
            extrude(amount=sweep_width, both=True, mode=Mode.INTERSECT)
        return cutter.part

    # slide_axis == "Y": symmetric 60° dovetail in Plane.XZ extruded along Y from open side to stop wall.
    z_nom = spec.neck_w / 2.0
    z_open = z_nom + tol_slope + slope * x_open
    z_back = z_nom + tol_slope + slope * x_back
    if spec.open_side == "-Y":
        y_start = -(spec.open_y_extent / 2.0 + 0.5)
        y_end = spec.neck_w / 2.0 + tol
    else:
        y_start = -(spec.neck_w / 2.0 + tol)
        y_end = spec.open_y_extent / 2.0 + 0.5

    # Note: Plane.XZ has normal (0, -1, 0), so Plane.XZ.offset(-y) sits at world Y = y,
    # and extrude(amount=-length) sweeps toward +Y.
    with BuildPart() as cutter:
        with BuildSketch(Plane.XZ.offset(-y_start)):
            Polygon(
                (x_open, -z_open),
                (x_back, -z_back),
                (x_back, z_back),
                (x_open, z_open),
                align=Align.NONE,
            )
        extrude(amount=-(y_end - y_start))
    return cutter.part


def _build_dovetail_tenon(spec: DovetailSpec) -> Part:
    """Build the integral dovetail tenon on +X matching ``spec``."""
    if spec.slide_axis == "Z":
        y0 = -spec.neck_w / 2.0
        y1 = spec.neck_w / 2.0
        y2 = spec.neck_w / 2.0 + spec.flare
        z_front = spec.z_back + spec.depth
        z_back = spec.z_back

        with BuildPart() as tenon:
            with BuildSketch(Plane.XY.offset(spec.z_bottom)):
                Polygon(
                    (0.0, y0),
                    (spec.depth, y0),
                    (spec.depth, y2),
                    (0.0, y1),
                    align=Align.NONE,
                )
            extrude(amount=(z_front - spec.z_bottom) + 1.0)
            with BuildSketch(Plane.XZ):
                Polygon(
                    (-0.5, spec.z_bottom - 0.5),
                    (spec.depth + 0.5, spec.z_bottom - 0.5),
                    (spec.depth + 0.5, z_back - 0.5),
                    (-0.5, z_front + 0.5),
                    align=Align.NONE,
                )
            extrude(amount=spec.neck_w + spec.flare + 2.0, both=True, mode=Mode.INTERSECT)
        return tenon.part

    # slide_axis == "Y": full symmetric dovetail in Plane.XZ with uniform thickness neck_w along Y.
    z_mouth = spec.neck_w / 2.0
    z_back = z_mouth + spec.flare
    with BuildPart() as tenon:
        with BuildSketch(Plane.XZ):
            Polygon(
                (0.0, -z_mouth),
                (spec.depth, -z_back),
                (spec.depth, z_back),
                (0.0, z_mouth),
                align=Align.NONE,
            )
        extrude(amount=spec.neck_w / 2.0, both=True)
    return tenon.part


def orient_lug_for_print(lug_part: Part, spec: DovetailSpec) -> Part:
    """Lay any dovetail lug insert flat on its -Y face at Z=0 for zero-support printing."""
    flat = Pos(0, 0, spec.neck_w / 2.0) * Rot(90, 0, 0) * lug_part
    flat.label = "Quarter-Turn Lug Insert"
    return flat


def _draw_head_profile(
    plane: Plane,
    *,
    width: float,
    cavity_width: float,
    sweep_clearance: float,
    stop_clearance: float,
    rotation_stop: bool,
    turn_direction: Literal["clockwise", "counterclockwise"] = "clockwise",
) -> BuildSketch:
    """Draw one T-head cross-section in local 2D sketch coordinates.

    Local X is the head width (it passes through the slot opening) and local Y is
    its length (it spans the cavity once locked). The sweep quadrants follow an arc
    centred on the turn axis, so they clear the cavity walls by ``sweep_clearance``
    through the whole turn. The stop quadrants are square out to ``stop_clearance``
    from the walls: every point in them is farthest across the cavity exactly at
    90°, so they bear on the walls at 90° instead of after rotating through the
    clearance gap.
    """
    half_w = width / 2.0
    r_sweep = max(half_w + 0.15, cavity_width / 2.0 - sweep_clearance)
    step = sweep_clearance - stop_clearance
    v_stop = r_sweep + step

    # Inside BuildSketch(Plane.YZ), local +X = world +Y (right) and local +Y = world +Z (up)
    # when viewed from +X toward -X. Clockwise-to-lock sweeps the top-right/bottom-left
    # quadrants and stops on the top-left/bottom-right quadrants.
    stop_sign = -1.0 if turn_direction == "clockwise" else 1.0

    with BuildSketch(plane) as sk:
        Circle(r_sweep)
        Rectangle(width, 2.0 * r_sweep, mode=Mode.INTERSECT)
        if rotation_stop:
            ramp = min(max(step, 0.0), half_w * 0.5)
            for end in (1.0, -1.0):
                u = stop_sign * end
                if step > 0.01:
                    # 45° ramp up from the sweep arc keeps the end face free of slivers.
                    pts = [
                        (0.0, 0.0),
                        (0.0, end * r_sweep),
                        (u * ramp, end * (r_sweep + ramp)),
                        (u * half_w, end * v_stop),
                        (u * half_w, 0.0),
                    ]
                else:
                    pts = [
                        (0.0, 0.0),
                        (0.0, end * v_stop),
                        (u * half_w, end * v_stop),
                        (u * half_w, 0.0),
                    ]
                Polygon(*pts, align=Align.NONE)
    return sk


def _cavity_width_at_depth(profile: TSlotProfileParams, depth: float) -> float:
    """Return the exact clear internal cavity width of ``profile`` at ``depth`` from the outer face."""
    width = max(12.0, profile.profile_width)
    scale = width / 38.1
    slot_open = min(profile.slot_opening, width * 0.45)
    lip_t = max(1.0, min(profile.lip_thickness, profile.slot_depth - 1.5))
    inner_w = max(slot_open + 1.0, min(profile.slot_inner_width, width - 3.2 * scale))
    floor_w = max(2.0, min(profile.slot_floor_width, inner_w - 0.5))

    w = min(inner_w, floor_w + 2.0 * max(0.0, profile.slot_depth - depth))

    # Floor-to-web sweep fillet (EX-1515 R4.76 * scale).
    r_floor = min(4.76 * scale, floor_w * 0.42 / math.tan(math.pi / 8.0))
    t_fillet = r_floor * math.tan(math.pi / 8.0)
    d_tan = profile.slot_depth - t_fillet / math.sqrt(2.0)
    if depth > d_tan:
        dz = depth - (profile.slot_depth - r_floor)
        if dz < r_floor:
            y_arc = (floor_w / 2.0 - t_fillet) + math.sqrt(max(0.0, r_floor ** 2 - dz ** 2))
            w = min(w, 2.0 * y_arc)
        else:
            w = min(w, floor_w - 2.0 * t_fillet)

    # Outer cavity corner fillet on non-beaded (flat-back-lip) profiles.
    lip_bead_half = min(
        slot_open / 2.0 + 2.795 * scale,
        slot_open / 2.0 + (inner_w - slot_open) * 0.42,
    )
    has_bead_step = (inner_w / 2.0 - lip_bead_half) >= 1.6 * scale and lip_t >= 2.2
    if not has_bead_step:
        r_cav = min(1.27 * scale, (inner_w / 2.0 - slot_open / 2.0) * 0.42)
        d_from_lip = depth - profile.effective_lip_depth
        if 0.0 <= d_from_lip < r_cav:
            dy = r_cav - math.sqrt(max(0.0, r_cav ** 2 - (r_cav - d_from_lip) ** 2))
            w = min(w, inner_w - 2.0 * dy)
    return w


def _standalone_transform(params: QuarterTurnLugParams) -> Location:
    """Lay the standalone lug flat on Z=0 for support-free, maximum-strength printing."""
    neck_w = _neck_width(params, params.profile)
    return Pos(0, 0, neck_w / 2.0) * Rot(90, 0, 0)


def _build_lug_part(
    params: QuarterTurnLugParams,
    profile: TSlotProfileParams,
    *,
    overlap: float,
) -> Part:
    """Build the raw full-depth cavity-matched lug solid (mounting plane at X=0, head along -X)."""
    neck_w = _neck_width(params, profile)
    neck_len = max(1.0, profile.effective_lip_depth + params.neck_clearance)
    max_head_t = max(1.5, profile.slot_depth - neck_len - params.floor_clearance)
    head_t = (
        min(params.head_thickness, max_head_t)
        if params.head_thickness is not None
        else max_head_t
    )
    back_depth = neck_len + head_t

    width = max(12.0, profile.profile_width)
    scale = width / 38.1
    slot_open = min(profile.slot_opening, width * 0.45)
    lip_t = max(1.0, min(profile.lip_thickness, profile.slot_depth - 1.5))
    inner_w = max(slot_open + 1.0, min(profile.slot_inner_width, width - 3.2 * scale))
    floor_w = max(2.0, min(profile.slot_floor_width, inner_w - 0.5))
    r_floor = min(4.76 * scale, floor_w * 0.42 / math.tan(math.pi / 8.0))
    t_fillet = r_floor * math.tan(math.pi / 8.0)
    d_web = profile.slot_depth - (inner_w - floor_w) / 2.0
    d_tan = profile.slot_depth - t_fillet / math.sqrt(2.0)
    lip_bead_half = min(
        slot_open / 2.0 + 2.795 * scale,
        slot_open / 2.0 + (inner_w - slot_open) * 0.42,
    )
    has_bead_step = (inner_w / 2.0 - lip_bead_half) >= 1.6 * scale and lip_t >= 2.2
    r_cav = min(1.27 * scale, (inner_w / 2.0 - slot_open / 2.0) * 0.42)

    # Sample exact cavity transitions so the straight side-wall stop zone stays full width
    # and the 45° web bevel follows the extrusion cavity down to the slot floor.
    cand: list[float] = []
    if not has_bead_step:
        cand.append(profile.effective_lip_depth + 0.45 * r_cav)
        cand.append(profile.effective_lip_depth + r_cav)
    cand.extend([d_web, d_tan])
    if back_depth - d_tan > 1.2:
        cand.append((d_tan + back_depth) / 2.0)
    cand.sort()

    depths = [neck_len]
    for d in cand:
        if depths[-1] + 0.35 < d < back_depth - 0.45:
            depths.append(d)
    depths.append(back_depth)

    def section(depth: float, *, inset: float = 0.0, cavity_depth: float | None = None):
        return _draw_head_profile(
            Plane.YZ.offset(-depth),
            width=neck_w - 2.0 * inset,
            cavity_width=_cavity_width_at_depth(
                profile, depth if cavity_depth is None else cavity_depth
            ) - 2.0 * inset,
            sweep_clearance=params.cavity_clearance,
            stop_clearance=params.stop_clearance,
            rotation_stop=params.rotation_stop,
            turn_direction=params.turn_direction,
        ).sketch

    # The back lead-in is a final ruled section inset on every side rather than a
    # chamfer operation, which fails on the short ramps beside the stop shoulders.
    lead_in = min(
        params.lead_in_chamfer,
        (depths[-1] - depths[-2]) * 0.4,
        head_t * 0.25,
        neck_w * 0.15,
    )
    if lead_in > 0.05:
        depths[-1] = back_depth - lead_in

    with BuildPart() as lug:
        for d0, d1 in zip(depths, depths[1:]):
            loft([section(d0), section(d1)], ruled=True)
        if lead_in > 0.05:
            loft(
                [
                    section(depths[-1]),
                    section(back_depth, inset=lead_in, cavity_depth=depths[-1]),
                ],
                ruled=True,
            )

        with BuildSketch(Plane.YZ.offset(overlap)):
            Circle(neck_w / 2.0)
        extrude(amount=-(neck_len + 0.8 + overlap))

    return lug.part


def _format_clearance_short(val: float, *, signed: bool = False) -> str:
    """Format a small mm clearance compactly for debossed text (e.g. .25, +.05, -.05, 0)."""
    if abs(val) < 1e-4:
        return "0"
    sign = "-" if val < 0 else ("+" if signed else "")
    mag = abs(val)
    text = f"{mag:.2f}".rstrip("0") if mag >= 1.0 else f"{mag:.2f}".lstrip("0")
    if text.endswith("."):
        text += "0"
    return f"{sign}{text}"


def _resolve_test_label_lines(params: QuarterTurnLugParams) -> list[str]:
    """Return 0–3 compact lines to deboss onto the standalone test plug handle.

    Auto marks the three settings that change the fit, each with a letter: ``W``
    width clearance (drop-in and neck wobble), ``S`` stop clearance (lock angle),
    and ``N`` neck offset (axial clamp). Sweep clearance only sets the gap during
    the turn, so it is left off. ``S`` is dropped when there is no rotation stop.
    """
    if params.test_label is not None:
        raw = params.test_label.strip()
        if not raw:
            return []
        return [line.strip() for line in raw.replace("/", "\n").splitlines() if line.strip()][:3]

    lines = [f"W{_format_clearance_short(params.width_clearance)}"]
    if params.rotation_stop:
        lines.append(f"S{_format_clearance_short(params.stop_clearance, signed=True)}")
    lines.append(f"N{_format_clearance_short(params.neck_clearance, signed=True)}")
    return lines


def create_quarter_turn_lug(
    params: QuarterTurnLugParams,
    *,
    profile: TSlotProfileParams | None = None,
    overlap: float = 1.0,
    dovetail: DovetailSpec | None = None,
) -> Part:
    """Build a quarter-turn T-lug (standalone piece, raw lug, or dovetail insert).

    - When ``profile`` is ``None`` (standalone): builds the selected ``standalone_style``
      laid flat on ``Z = 0`` for support-free printing.
    - When ``profile`` is passed and ``dovetail`` is ``None``: returns the raw canonical
      lug solid (mounting plane at ``X = 0``, head along ``-X``).
    - When ``profile`` and ``dovetail`` are passed: returns the canonical lug fused with
      its integral dovetail tenon along ``+X`` (call ``orient_lug_for_print`` to lay flat).
    """
    standalone = profile is None
    active_profile = params.profile if standalone else profile

    if not standalone:
        if dovetail is None:
            return _build_lug_part(params, active_profile, overlap=overlap)
        tenon = _build_dovetail_tenon(dovetail)
        lug_part = _build_lug_part(
            params,
            active_profile,
            overlap=min(1.5, dovetail.depth * 0.5),
        )
        with BuildPart() as insert_part:
            insert(tenon)
            insert(lug_part)
        out = insert_part.part
        out.label = "Quarter-Turn Lug Insert"
        return out

    if params.standalone_style == "dovetail_vertical":
        neck_w = _neck_width(params, active_profile)
        lug_half_z = max(neck_w + 1.2, active_profile.slot_inner_width - 2.0 * params.cavity_clearance) / 2.0
        dt = compute_dovetail_spec(
            params,
            active_profile,
            slide_axis="Z",
            z_bottom=-lug_half_z,
            max_z_top=active_profile.profile_width / 2.0 - 4.0,
        )
        return orient_lug_for_print(
            create_quarter_turn_lug(params, profile=active_profile, dovetail=dt),
            dt,
        )

    if params.standalone_style == "dovetail_side":
        dt = compute_dovetail_spec(params, active_profile, slide_axis="Y")
        return orient_lug_for_print(
            create_quarter_turn_lug(params, profile=active_profile, dovetail=dt),
            dt,
        )

    neck_w = _neck_width(params, active_profile)
    paddle_len = 18.0
    paddle_w = 20.0
    lug_part = _build_lug_part(params, active_profile, overlap=1.0)
    with BuildPart() as plug:
        with Locations((0, 0, 0)):
            Box(
                paddle_len,
                neck_w,
                paddle_w,
                align=(Align.MIN, Align.CENTER, Align.CENTER),
            )
        outer_corners = [e for e in plug.edges().filter_by(Axis.Y) if e.center().X > 1.0]
        if outer_corners:
            fillet(outer_corners, radius=2.0)
        insert(lug_part)

    plug_part = _standalone_transform(params) * plug.part

    # Deboss clearance text on the top face (Z = neck_w) of the thumb-turn paddle.
    label_lines = _resolve_test_label_lines(params)
    if label_lines:
        deboss_depth = min(0.6, neck_w * 0.15)
        n = len(label_lines)
        max_chars = max(len(line) for line in label_lines)
        pitch = (paddle_w - 4.0) / n
        font_sz = min(8.0 if n == 1 else pitch * 0.85, (paddle_len - 4.0) / max(1.0, max_chars * 0.6))
        y_positions = [pitch * ((n - 1) / 2.0 - i) for i in range(n)]

        with BuildPart() as marked:
            insert(plug_part)
            with BuildSketch(Plane.XY.offset(neck_w)):
                for line, y_pos in zip(label_lines, y_positions):
                    with Locations((paddle_len / 2.0, y_pos)):
                        Text(
                            line,
                            font_size=max(3.5, font_sz),
                            font_style=FontStyle.BOLD,
                            align=(Align.CENTER, Align.CENTER),
                        )
            extrude(amount=-deboss_depth, mode=Mode.SUBTRACT)
        plug_part = marked.part

    plug_part.label = "Quarter-Turn Lug (Test Plug)"
    return plug_part


def preview_quarter_turn_lug(params: QuarterTurnLugParams) -> Part:
    """Context T-slot extrusion bar for standalone preview."""
    canonical_bar = (
        Pos(-params.profile.profile_width / 2.0, 0, 0)
        * Rot(90, 0, 0)
        * create_tslot_extrusion(
            TslotExtrusionParams(profile=params.profile, length=50.0, centered=True)
        )
    )
    ref_bar = _standalone_transform(params) * canonical_bar
    ref_bar.label = "Reference Extrusion"
    return ref_bar


def export_filename(params: QuarterTurnLugParams) -> str:
    mode = f"stop{params.stop_clearance:g}mm" if params.rotation_stop else "bi"
    return (
        f"quarter_turn_lug_{params.profile.profile_width:g}mm_"
        f"{params.standalone_style}_c{params.width_clearance:g}mm_{mode}"
    )


if __name__ == "__main__":
    params = QuarterTurnLugParams()
    part = create_quarter_turn_lug(params)
    run_model(
        part,
        export_filename(params),
        preview=preview_quarter_turn_lug(params),
        stl=EXPORT_STL,
        step=EXPORT_STEP,
    )
