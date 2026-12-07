"""Drop-in quarter-turn T-slot locking lug component.

Drops straight into a T-slot opening and locks with a 90° turn, featuring
asymmetric sweeping cam corners, optional 90° hard-stop corners, and 45° back
bevels to clear diagonal extrusion webs (such as TNUTZ EX-1515).
"""

from __future__ import annotations

__role__ = "component"

from dataclasses import dataclass

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Locations,
    Part,
    Plane,
    Pos,
    Rectangle,
    chamfer,
    extrude,
    fillet,
    loft,
)
from slidercad import default_preset, group, param, register_libraries, run_model

register_libraries(__file__)
from tslot.tslot_profile import TSlotProfileParams, create_tslot_profile

# ==============================================================================
# Standardized Export Configuration
# ==============================================================================
EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)


@default_preset(
    "Snug Cam Fit",
    desc="Drop-in quarter-turn T-lug with sweeping cam corners, 45° web bevels, and 90° hard stop",
)
@dataclass
class QuarterTurnLugParams:
    """Clearances, head thickness, and cam-stop geometry for quarter-turn T-lugs."""

    profile: TSlotProfileParams = group(TSlotProfileParams)
    width_clearance: float = param(
        0.25,
        label="Slot Width Clearance",
        desc="Per-side clearance between the lug neck/head width and the slot opening",
        unit="mm", min=0.05, max=0.8, step=0.05,
    )
    cavity_clearance: float = param(
        0.3,
        label="Cavity Length Clearance",
        desc="Per-side clearance between the locked T-head wings and the inner slot cavity",
        unit="mm", min=0.1, max=1.0, step=0.05,
    )
    neck_clearance: float = param(
        0.05,
        label="Neck Length Offset",
        desc="Neck offset relative to extrusion lip thickness (0 = flush behind lip)",
        unit="mm", min=-0.2, max=0.8, step=0.05,
    )
    head_thickness: float = param(
        3.5,
        label="T-Head Thickness",
        desc="Axial thickness of the locking T-head flange inside the slot cavity",
        unit="mm", min=1.8, max=7.0, step=0.1,
    )
    rotation_stop: bool = param(
        True,
        label="90° Rotation Stop",
        desc="Keep square stop corners on two diagonal edges to arrest rotation at 90°",
    )
    lead_in_chamfer: float = param(
        0.5,
        label="Lead-In Chamfer",
        desc="Chamfer on the back face of the T-head for smooth drop-in insertion",
        unit="mm", min=0.0, max=1.5, step=0.1,
    )


def _draw_head_profile(
    plane: Plane,
    *,
    width: float,
    length: float,
    rotation_stop: bool,
) -> BuildSketch:
    """Draw a cam-profiled T-head cross-section in local 2D sketch coordinates."""
    r_sweep = min(width / 2.0 - 0.05, length / 2.0 - 0.4)
    r_stop = min(0.4, width / 4.0)
    with BuildSketch(plane) as sk:
        Rectangle(width, length)
        verts = sk.vertices()
        # Note: inside BuildSketch(Plane.YZ), vertices are in local 2D (X, Y) coordinates.
        sweep_verts = [
            v for v in verts if (v.X < 0 and v.Y > 0) or (v.X > 0 and v.Y < 0)
        ]
        stop_verts = [
            v for v in verts if (v.X > 0 and v.Y > 0) or (v.X < 0 and v.Y < 0)
        ]
        if rotation_stop:
            if sweep_verts and r_sweep > 0.05:
                fillet(sweep_verts, radius=r_sweep)
            if stop_verts and r_stop > 0.05:
                fillet(stop_verts, radius=r_stop)
        else:
            if verts and r_sweep > 0.05:
                fillet(verts, radius=r_sweep)
    return sk


def _build_lug_part(
    params: QuarterTurnLugParams,
    profile: TSlotProfileParams,
    *,
    overlap: float,
) -> Part:
    """Build the raw lug solid with mounting plane at X=0 and head along -X."""
    neck_w = max(2.5, profile.slot_opening - 2.0 * params.width_clearance)
    head_l_front = max(neck_w + 1.2, profile.slot_inner_width - 2.0 * params.cavity_clearance)
    neck_len = max(1.0, profile.effective_lip_depth + params.neck_clearance)
    head_t = min(params.head_thickness, max(1.5, profile.slot_depth - neck_len - 0.8))

    # Taper the back of the T-head only where 45° diagonal webs narrow below slot_inner_width.
    back_depth = neck_len + head_t
    cavity_w_back = min(
        profile.slot_inner_width,
        profile.slot_floor_width + 2.0 * max(0.0, profile.slot_depth - back_depth),
    )
    head_l_back = min(
        head_l_front,
        max(neck_w + 0.4, cavity_w_back - 2.0 * params.cavity_clearance),
    )

    with BuildPart() as lug:
        front_sk = _draw_head_profile(
            Plane.YZ.offset(-neck_len),
            width=neck_w,
            length=head_l_front,
            rotation_stop=params.rotation_stop,
        )
        back_sk = _draw_head_profile(
            Plane.YZ.offset(-(neck_len + head_t)),
            width=neck_w,
            length=head_l_back,
            rotation_stop=params.rotation_stop,
        )
        loft([front_sk.sketch, back_sk.sketch])

        safe_chamfer = min(params.lead_in_chamfer, head_t * 0.35, neck_w * 0.2)
        if safe_chamfer > 0.05:
            back_face = lug.faces().sort_by(Axis.X)[0]
            chamfer(back_face.edges(), length=safe_chamfer)

        with BuildSketch(Plane.YZ.offset(overlap)):
            Circle(neck_w / 2.0)
        extrude(amount=-(neck_len + 0.5 + overlap))

    return lug.part


def create_quarter_turn_lug(
    params: QuarterTurnLugParams,
    *,
    profile: TSlotProfileParams | None = None,
    overlap: float = 1.0,
) -> Part:
    """Build a quarter-turn T-lug (standalone test plug when ``profile`` is None, or lug solid when embedded).

    When a parent model passes ``profile`` explicitly, that parent profile
    overrides ``params.profile`` so all features stay synchronized.
    """
    standalone = profile is None
    active_profile = params.profile if standalone else profile

    if not standalone:
        return _build_lug_part(params, active_profile, overlap=overlap)

    lug_part = _build_lug_part(params, active_profile, overlap=1.0)
    with BuildPart() as plug:
        with Locations((0, 0, 0)):
            Box(
                12.0,
                14.0,
                18.0,
                align=(Align.MIN, Align.CENTER, Align.CENTER),
            )
        fillet(plug.edges().filter_by(Axis.X), radius=1.5)
        plug.part = plug.part + lug_part

    plug_part = plug.part
    plug_part.label = "Quarter-Turn Lug (Test Plug)"
    return plug_part


def preview_quarter_turn_lug(params: QuarterTurnLugParams) -> Part:
    """Context T-slot extrusion bar for standalone preview."""
    ref_bar = Pos(-params.profile.profile_width / 2.0, 0, 0) * create_tslot_profile(
        params.profile,
        length=50.0,
    )
    ref_bar.label = "Reference Extrusion"
    return ref_bar


def export_filename(params: QuarterTurnLugParams) -> str:
    mode = "stop" if params.rotation_stop else "bi"
    return (
        f"quarter_turn_lug_{params.profile.profile_width:g}mm_"
        f"c{params.width_clearance:g}mm_{mode}"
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
