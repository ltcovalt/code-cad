"""Replacement latch for Sterilite 1931–1943 Gasket Box containers (1932-L).

Pivots at the bottom on the base tub ears and swings up to hook over the lid
rim, compressing the gasket. Stands on one end for strong, support-free printing.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from build123d import *
from slidercad import group, param, register_libraries

register_libraries(__file__)
from slidercad_models.specs.machine_screw import MachineScrewParams

MODEL_NAME: str = "Sterilite Gasket Box Latch"

# The Sterilite base ear is a fixed part of the box, so these are not parameters.
EAR_THICKNESS = 2.5
EAR_RADIUS = 7.5
EAR_HOLE_DIAMETER = 5.2
# Wall left around the pilot bore in the hinge barrel (mm per side).
MIN_BARREL_WALL = 2.0


@dataclass
class CoreParams:
    """Main latch body dimensions (defaults fit Sterilite 1931–1943 Gasket Boxes)."""

    width: float = param(
        101.0,
        description="Latch width between the base hinge ears, excluding pins",
        unit="mm",
        min=12.0,
        max=180.0,
        step=0.5,
    )
    pivot_to_hook: float = param(
        41.0,
        label="Pivot-to-Hook Reach",
        description="Height from pivot pin center to the hook underside; shorter clamps tighter",
        unit="mm",
        min=20.0,
        max=80.0,
        step=0.1,
    )
    wall_thickness: float = param(
        3.8,
        description="Spine wall thickness along the upper channel and lower pocket",
        unit="mm",
        min=2.0,
        max=7.0,
        step=0.1,
    )
    barrel_diameter: float = param(
        16.2,
        description="Outer diameter of the bottom hinge barrel around the pivot axis",
        unit="mm",
        min=8.0,
        max=26.0,
        step=0.1,
    )
    crease_height: float = param(
        23.0,
        description="Height of the outer spine bend crease above the pivot pin center",
        unit="mm",
        min=10.0,
        max=50.0,
        step=0.1,
    )
    crease_offset: float = param(
        12.2,
        description="Outward distance from the pivot pin center to the outer bend crease",
        unit="mm",
        min=6.0,
        max=25.0,
        step=0.1,
    )
    upper_tilt: float = param(
        11.0,
        description="Inward lean of the upper outer spine toward the lid",
        unit="°",
        min=0.0,
        max=25.0,
        step=0.2,
    )
    cheek_thickness: float = param(
        5.0,
        description="Thickness of each side cheek enclosing the lower clearance pocket",
        unit="mm",
        min=2.0,
        max=15.0,
        step=0.1,
    )


@dataclass
class HookParams:
    """Top hook flange, entry bevel, and rounded nose that clamp over the lid rim."""

    depth: float = param(
        17.8,
        description="Inward hook length from the inner upper channel wall to the hook nose",
        unit="mm",
        min=6.0,
        max=35.0,
        step=0.1,
    )
    thickness: float = param(
        4.5,
        description="Vertical thickness of the top hook flange above the clamping crest",
        unit="mm",
        min=2.0,
        max=10.0,
        step=0.1,
    )
    bevel_length: float = param(
        4.0,
        description="Horizontal run of the angled entry bevel under the hook nose",
        unit="mm",
        min=0.0,
        max=20.0,
        step=0.1,
    )
    nose_thickness: float = param(
        2.5,
        description="Vertical thickness of the hook nose tip; smaller creates a deeper entry bevel",
        unit="mm",
        min=0.8,
        max=10.0,
        step=0.1,
    )
    nose_radius: float = param(
        1.2,
        description="Rounding radius of the outer hook nose face (clamps smoothly to a full bullnose)",
        unit="mm",
        min=0.0,
        max=4.0,
        step=0.1,
    )
    inner_corner_radius: float = param(
        1.2,
        description="Fillet radius at the back inside corner where the spine meets the hook underside",
        unit="mm",
        min=0.0,
        max=5.0,
        step=0.1,
    )


@dataclass
class HookDetentParams:
    """Back-corner snap recess under the top hook that catches the lid's raised outer lip."""

    depth: float = param(
        1.2,
        description="Upward depth of the back-corner snap recess behind the clamping crest",
        unit="mm",
        min=0.2,
        max=4.0,
        step=0.1,
    )
    width: float = param(
        10.0,
        description="Distance from the inner spine wall to the midpoint of the detent transition",
        unit="mm",
        min=1.5,
        max=25.0,
        step=0.1,
    )
    radius: float = param(
        2.4,
        description="Blend radius of the detent S-curve and crest-to-bevel transition",
        unit="mm",
        min=0.5,
        max=10.0,
        step=0.1,
    )


@dataclass
class SkirtRidgeParams:
    """Middle horizontal ridge that sits under the lid's outer skirt."""

    lid_rim_height: float = param(
        14.5,
        description="Clear vertical height between the hook clamping crest and the skirt ridge",
        unit="mm",
        min=6.0,
        max=30.0,
        step=0.1,
    )
    depth: float = param(
        3.5,
        description="How far the skirt ridge protrudes inward past the upper channel wall",
        unit="mm",
        min=0.0,
        max=10.0,
        step=0.1,
    )
    height: float = param(
        6.0,
        description="Vertical height of the skirt ridge along the spine",
        unit="mm",
        min=2.0,
        max=15.0,
        step=0.1,
    )


@dataclass
class PivotParams:
    """Bottom pivot hardware or printed pins that mount into the base ears."""

    style: Literal["screw", "through_hole", "separate_pins", "integral"] = param(
        "screw",
        description="Pivot style: end screws, full through-bore, separate flat-printed pins, or integral pins",
    )
    screw: MachineScrewParams = group(
        MachineScrewParams,
        preset="m4",
        description="Machine screw. Heads that fit the ear hole snap in; wider ones thread in from outside the ear",
        when={"style": "screw"},
        compatible=lambda screw, p: _screw_problem(screw, p),
    )
    screw_head: Literal["socket", "pan", "flat", "cheese"] = param(
        "socket",
        label="Screw Head (Preview)",
        description="Reference preview only — does not change the printed latch; shows how the head sits against the base ear",
        when={"style": "screw"},
    )
    screw_pilot_adjustment: float = param(
        0.0,
        label="Pilot Fit Adjustment",
        description="Lower bites harder; higher is easier to drive",
        unit="mm",
        min=-0.4,
        max=0.6,
        step=0.05,
        when={"style": "screw"},
    )
    diameter: float = param(
        5.0,
        description="Nominal pivot pin or rod diameter (factory base ear holes are ~5.2 mm)",
        unit="mm",
        min=2.0,
        max=8.0,
        step=0.05,
        when={"style": ["through_hole", "separate_pins", "integral"]},
    )
    length: float = param(
        3.2,
        description="How far each printed pin protrudes past the latch end cheek",
        unit="mm",
        min=1.0,
        max=8.0,
        step=0.1,
        when={"style": ["separate_pins", "integral"]},
    )
    socket_depth: float = param(
        10.0,
        description="How deep each separate printed pin seats into the hinge barrel",
        unit="mm",
        min=4.0,
        max=25.0,
        step=0.5,
        when={"style": "separate_pins"},
    )
    fit_clearance: float = param(
        0.2,
        description="Shrinks printed pins or widens the through-bore for printer tolerance",
        unit="mm",
        min=-0.3,
        max=0.6,
        step=0.05,
        when={"style": ["through_hole", "separate_pins", "integral"]},
    )
    tip_chamfer: float = param(
        0.7,
        description="Lead-in bevel on printed pin tips for easier snap-in",
        unit="mm",
        min=0.0,
        max=2.0,
        step=0.05,
        when={"style": ["separate_pins", "integral"]},
    )


@dataclass
class PrintParams:
    """Print orientation and bridge-free printing options."""

    orientation: Literal["print", "installed"] = param(
        "print",
        description="Stand on one end for strong, support-free printing, or show as installed on the box",
    )
    self_supporting_pocket: bool = param(
        True,
        label="Self-Supporting Pocket",
        description="Add 45° inner ramps to the side cheeks so the upper cheek prints without bridging",
    )


@dataclass
class SteriliteGasketBoxLatchParams:
    """Parameters for the Sterilite 1932-L Gasket Box replacement latch."""

    core: CoreParams = group(CoreParams)
    hook: HookParams = group(HookParams, label="Top Hook")
    hook_detent: HookDetentParams | None = group(HookDetentParams, label="Hook Detent")
    skirt_ridge: SkirtRidgeParams = group(SkirtRidgeParams, label="Skirt Ridge")
    pivot: PivotParams = group(PivotParams)
    printing: PrintParams = group(PrintParams)


@dataclass(frozen=True)
class _LatchLayout:
    barrel_r: float
    z_hook_in: float
    z_hook_det: float
    z_top: float
    z_det_top: float
    z_det_bot: float
    z_chan_bot: float | None
    ramp_dz: float
    y_tip: float
    p_top_out: tuple[float, float]
    p_crease: tuple[float, float]
    p_hook_in: tuple[float, float]
    p_hook_det_in: tuple[float, float]
    p_s_start: tuple[float, float] | None
    p_s_mid_top: tuple[float, float] | None
    p_s_inflect: tuple[float, float] | None
    p_s_mid_bot: tuple[float, float] | None
    p_s_end: tuple[float, float] | None
    p_hook_taper: tuple[float, float] | None
    p_tip_top: tuple[float, float]
    p_tip_bot: tuple[float, float]
    p_chan_bot: tuple[float, float] | None
    p_det_top: tuple[float, float] | None
    p_det_bot: tuple[float, float]
    t_out: tuple[float, float]
    t_in: tuple[float, float]
    p_barrel_bot: tuple[float, float]
    p_floor_top: tuple[float, float]
    p_floor_bot: tuple[float, float]


def _circle_tangent(py: float, pz: float, radius: float, side: int) -> tuple[float, float]:
    """Return tangent point from (py, pz) to origin circle of given radius."""
    dist = math.hypot(py, pz)
    ang_p = math.atan2(pz, py)
    delta = math.acos(radius / dist)
    ang = ang_p + side * delta
    return (radius * math.cos(ang), radius * math.sin(ang))


def _layout(params: SteriliteGasketBoxLatchParams) -> _LatchLayout:
    """Compute 2D profile coordinates in the installed YZ frame (origin at pivot)."""
    core, hook, hook_detent, skirt_ridge = params.core, params.hook, params.hook_detent, params.skirt_ridge
    barrel_r = core.barrel_diameter / 2.0
    z_hook_in = core.pivot_to_hook
    z_top = z_hook_in + hook.thickness
    y_crease = -core.crease_offset
    z_crease = core.crease_height

    tilt = math.radians(core.upper_tilt)
    tan_tilt = math.tan(tilt)
    inv_cos_tilt = 1.0 / math.cos(tilt)

    def y_upper_out(z: float) -> float:
        return y_crease + (z - z_crease) * tan_tilt

    def y_upper_in(z: float) -> float:
        return y_upper_out(z) + core.wall_thickness * inv_cos_tilt

    p_crease = (y_crease, z_crease)
    p_top_out = (y_upper_out(z_top), z_top)
    p_hook_in = (y_upper_in(z_hook_in), z_hook_in)
    y_tip = p_hook_in[0] + hook.depth
    bevel_depth = hook.thickness - hook.nose_thickness
    has_bevel = hook.bevel_length > 0.0 and bevel_depth > 0.0
    p_tip_top = (y_tip, z_top)
    p_tip_bot = (y_tip, z_hook_in + bevel_depth) if has_bevel else (y_tip, z_hook_in)
    p_hook_taper = (y_tip - hook.bevel_length, z_hook_in) if has_bevel else None

    det_depth = hook_detent.depth if (hook_detent is not None and hook_detent.depth > 0.0) else 0.0
    z_hook_det = z_hook_in + det_depth
    p_hook_det_in = (y_upper_in(z_hook_det), z_hook_det)
    if hook_detent is not None and det_depth > 0.0:
        d = det_depth
        y_crest_end = p_hook_taper[0] if p_hook_taper is not None else y_tip
        y_mid = p_hook_det_in[0] + hook_detent.width
        half_dx_max = min(hook_detent.width - 0.6, (y_crest_end - y_mid) - 0.6)
        r_min = d / 2.0 + 0.05
        r_max = (half_dx_max * half_dx_max + (d / 2.0) ** 2) / d
        r_eff = max(r_min, min(hook_detent.radius, r_max))
        theta = math.acos(max(-1.0, min(1.0, 1.0 - d / (2.0 * r_eff))))
        half_dx = r_eff * math.sin(theta)
        p_s_start = (y_mid - half_dx, z_hook_det)
        p_s_mid_top = (
            y_mid - half_dx + r_eff * math.sin(theta / 2.0),
            z_hook_det - r_eff * (1.0 - math.cos(theta / 2.0)),
        )
        p_s_inflect = (y_mid, z_hook_in + d / 2.0)
        p_s_mid_bot = (
            y_mid + half_dx - r_eff * math.sin(theta / 2.0),
            z_hook_in + r_eff * (1.0 - math.cos(theta / 2.0)),
        )
        p_s_end = (y_mid + half_dx, z_hook_in)
    else:
        p_s_start = None
        p_s_mid_top = None
        p_s_inflect = None
        p_s_mid_bot = None
        p_s_end = None

    z_det_top = z_hook_in - skirt_ridge.lid_rim_height
    z_det_bot = z_det_top - skirt_ridge.height
    if skirt_ridge.depth > 0.0:
        ramp_dz = min(1.8, skirt_ridge.depth * 0.6, (z_hook_in - z_det_top) * 0.25)
        z_chan_bot = z_det_top + ramp_dz
        p_chan_bot = (y_upper_in(z_chan_bot), z_chan_bot)
        p_det_top = (y_upper_in(z_det_top) + skirt_ridge.depth, z_det_top)
        p_det_bot = (y_upper_in(z_det_bot) + skirt_ridge.depth, z_det_bot)
    else:
        ramp_dz = 0.0
        z_chan_bot = None
        p_chan_bot = None
        p_det_top = None
        p_det_bot = (y_upper_in(z_det_bot), z_det_bot)

    t_out = _circle_tangent(y_crease, z_crease, barrel_r, side=1)
    t_in = _circle_tangent(p_det_bot[0], p_det_bot[1], barrel_r, side=-1)
    p_barrel_bot = (0.0, -barrel_r)

    # Lower pocket floor runs parallel to the lower outer spine, shifted inward by wall_thickness.
    dy = p_crease[0] - t_out[0]
    dz = p_crease[1] - t_out[1]
    seg_len = math.hypot(dy, dz)
    ny, nz = dz / seg_len, -dy / seg_len
    p0_y = t_out[0] + core.wall_thickness * ny
    p0_z = t_out[1] + core.wall_thickness * nz
    t_top = (z_det_bot - p0_z) / dz
    t_bot = (-barrel_r - p0_z) / dz
    p_floor_top = (p0_y + t_top * dy, z_det_bot)
    p_floor_bot = (p0_y + t_bot * dy, -barrel_r)

    return _LatchLayout(
        barrel_r=barrel_r,
        z_hook_in=z_hook_in,
        z_hook_det=z_hook_det,
        z_top=z_top,
        z_det_top=z_det_top,
        z_det_bot=z_det_bot,
        z_chan_bot=z_chan_bot,
        ramp_dz=ramp_dz,
        y_tip=y_tip,
        p_top_out=p_top_out,
        p_crease=p_crease,
        p_hook_in=p_hook_in,
        p_hook_det_in=p_hook_det_in,
        p_s_start=p_s_start,
        p_s_mid_top=p_s_mid_top,
        p_s_inflect=p_s_inflect,
        p_s_mid_bot=p_s_mid_bot,
        p_s_end=p_s_end,
        p_hook_taper=p_hook_taper,
        p_tip_top=p_tip_top,
        p_tip_bot=p_tip_bot,
        p_chan_bot=p_chan_bot,
        p_det_top=p_det_top,
        p_det_bot=p_det_bot,
        t_out=t_out,
        t_in=t_in,
        p_barrel_bot=p_barrel_bot,
        p_floor_top=p_floor_top,
        p_floor_bot=p_floor_bot,
    )


def _resolve_screw_pilot(pivot: PivotParams) -> float:
    """Return the effective self-tapping pilot diameter (mm) for the selected pivot screw."""
    return pivot.screw.pilot_diameter + pivot.screw_pilot_adjustment


def _nominal_head(
    screw: MachineScrewParams,
    head_style: Literal["socket", "pan", "flat", "cheese"],
) -> tuple[float, float, float]:
    """Return the selected head's (diameter, height, countersink_angle) from the spec, with a nominal fallback."""
    head = getattr(screw, head_style)
    if head is not None:
        return head.diameter, head.height, getattr(head, "angle", 90.0)
    return 1.75 * screw.major_diameter, screw.major_diameter, 90.0


def _screw_seats_outside(pivot: PivotParams) -> bool:
    """True when the head is too wide for the ear hole, so the screw threads in from outside the ear."""
    return _nominal_head(pivot.screw, pivot.screw_head)[0] > EAR_HOLE_DIAMETER


def _make_reference_screw_head(
    screw: MachineScrewParams,
    head_style: Literal["socket", "pan", "flat", "cheese"],
    seat_x: float,
    sx: float,
    *,
    seats_outside: bool,
) -> Shape:
    """Build a reference screw head extending outward from seat_x along sx."""
    head_d, head_h, angle = _nominal_head(screw, head_style)
    head_r = head_d / 2.0
    out_axis = Axis((0.0, 0.0, 0.0), (sx, 0.0, 0.0))
    if head_style == "flat":
        shank_r = screw.major_diameter / 2.0
        half_angle = math.radians(angle / 2.0)
        drop = (
            min(head_h, max(0.0, (EAR_HOLE_DIAMETER - screw.major_diameter) / (2.0 * math.tan(half_angle))))
            if seats_outside and math.tan(half_angle) > 1e-6
            else 0.0
        )
        cone_plane = Plane((seat_x - sx * drop, 0.0, 0.0), z_dir=(sx, 0.0, 0.0))
        return Solid.make_cone(shank_r, head_r, head_h, cone_plane)

    out_plane = Plane((seat_x, 0.0, 0.0), z_dir=(sx, 0.0, 0.0))
    head = Solid.make_cylinder(head_r, head_h, out_plane)
    top_edges = head.faces().sort_by(out_axis)[-1].edges()
    if head_style == "pan":
        fillet_r = min(head_h * 0.65, head_r * 0.55)
        if fillet_r > 0.05:
            head = head.fillet(fillet_r, top_edges)
    elif head_style == "socket":
        ch = min(0.25, head_h * 0.1, head_r * 0.1)
        if ch > 0.05:
            head = head.chamfer(ch, ch, top_edges)
    elif head_style == "cheese":
        ch = min(0.2, head_h * 0.08, head_r * 0.08)
        if ch > 0.05:
            head = head.chamfer(ch, ch, top_edges)
    return head


def _screw_problem(screw: MachineScrewParams, params: SteriliteGasketBoxLatchParams) -> str | None:
    """Return why this screw cannot be used with the base ear and barrel, or None if it fits."""
    if screw.major_diameter > EAR_HOLE_DIAMETER:
        return f"Thread too thick for the {EAR_HOLE_DIAMETER:g} mm ear hole"
    pilot_d = screw.pilot_diameter + params.pivot.screw_pilot_adjustment
    if params.core.barrel_diameter - pilot_d < 2.0 * MIN_BARREL_WALL:
        return f"Pilot bore leaves under {MIN_BARREL_WALL:g} mm barrel wall"
    return None


def _validate(params: SteriliteGasketBoxLatchParams) -> None:
    core, hook, hook_detent, skirt_ridge, pivot = (
        params.core,
        params.hook,
        params.hook_detent,
        params.skirt_ridge,
        params.pivot,
    )
    for name, value in (
        ("core.width", core.width),
        ("core.pivot_to_hook", core.pivot_to_hook),
        ("core.wall_thickness", core.wall_thickness),
        ("core.barrel_diameter", core.barrel_diameter),
        ("core.crease_height", core.crease_height),
        ("core.crease_offset", core.crease_offset),
        ("core.cheek_thickness", core.cheek_thickness),
        ("hook.depth", hook.depth),
        ("hook.thickness", hook.thickness),
        ("hook.nose_thickness", hook.nose_thickness),
        ("skirt_ridge.lid_rim_height", skirt_ridge.lid_rim_height),
        ("skirt_ridge.height", skirt_ridge.height),
    ):
        if value <= 0.0:
            raise ValueError(f"{name} must be positive, got {value}")

    if hook.bevel_length < 0.0:
        raise ValueError(f"hook.bevel_length must be non-negative, got {hook.bevel_length}")
    if hook.nose_radius < 0.0:
        raise ValueError(f"hook.nose_radius must be non-negative, got {hook.nose_radius}")
    if hook.inner_corner_radius < 0.0:
        raise ValueError(f"hook.inner_corner_radius must be non-negative, got {hook.inner_corner_radius}")
    if hook.nose_thickness < 0.8:
        raise ValueError(f"hook.nose_thickness ({hook.nose_thickness}mm) must be at least 0.8mm")
    if hook.nose_thickness > hook.thickness:
        raise ValueError(
            f"hook.nose_thickness ({hook.nose_thickness}mm) cannot exceed hook.thickness ({hook.thickness}mm)"
        )
    if hook.bevel_length > hook.depth - 1.5:
        raise ValueError(
            f"hook.bevel_length ({hook.bevel_length}mm) must leave at least 1.5mm catch surface "
            f"(max {hook.depth - 1.5:.1f}mm)"
        )
    if hook_detent is not None:
        if hook_detent.depth < 0.0:
            raise ValueError(f"hook_detent.depth must be non-negative, got {hook_detent.depth}")
        if hook_detent.width <= 0.0:
            raise ValueError(f"hook_detent.width must be positive, got {hook_detent.width}")
        if hook_detent.radius <= 0.0:
            raise ValueError(f"hook_detent.radius must be positive, got {hook_detent.radius}")
        if hook_detent.depth > 0.0:
            if hook.thickness - hook_detent.depth < 1.5:
                raise ValueError(
                    f"hook_detent.depth ({hook_detent.depth}mm) must leave at least 1.5mm roof wall "
                    f"(max {hook.thickness - 1.5:.1f}mm)"
                )
            req_half_dx = math.sqrt((hook_detent.depth / 2.0) ** 2 + 0.05 * hook_detent.depth) + 0.05
            if hook_detent.width - 0.6 < req_half_dx:
                raise ValueError(
                    f"hook_detent.width ({hook_detent.width}mm) is too narrow for depth "
                    f"({hook_detent.depth}mm); need at least {req_half_dx + 0.6:.1f}mm"
                )
            tilt = math.radians(core.upper_tilt)
            bevel_depth = hook.thickness - hook.nose_thickness
            bevel_run = hook.bevel_length if (hook.bevel_length > 0.0 and bevel_depth > 0.0) else 0.0
            crest_avail = hook.depth - bevel_run - hook_detent.depth * math.tan(tilt) - hook_detent.width
            if crest_avail - 0.6 < req_half_dx:
                raise ValueError(
                    f"Not enough room between hook detent and bevel for depth "
                    f"({hook_detent.depth}mm); reduce hook.bevel_length, hook_detent.width, or hook_detent.depth"
                )
    if skirt_ridge.depth < 0.0:
        raise ValueError(f"skirt_ridge.depth must be non-negative, got {skirt_ridge.depth}")

    barrel_r = core.barrel_diameter / 2.0
    z_det_top = core.pivot_to_hook - skirt_ridge.lid_rim_height
    z_det_bot = z_det_top - skirt_ridge.height
    if core.pivot_to_hook <= z_det_top + 2.0:
        raise ValueError("skirt_ridge.lid_rim_height must be at least 2mm")
    if z_det_bot <= barrel_r + 1.5:
        raise ValueError(
            f"Bottom of skirt ridge ({z_det_bot:.1f}mm) must stay above barrel radius + 1.5mm ({barrel_r + 1.5:.1f}mm)"
        )
    if math.hypot(-core.crease_offset, core.crease_height) <= barrel_r + 1.0:
        raise ValueError("core.crease_height and crease_offset must place the crease outside the hinge barrel")

    # Compute skirt ridge inner point to verify it clears the barrel tangent circle.
    tilt = math.radians(core.upper_tilt)
    y_det_bot = (
        -core.crease_offset
        + (z_det_bot - core.crease_height) * math.tan(tilt)
        + core.wall_thickness / math.cos(tilt)
        + skirt_ridge.depth
    )
    if math.hypot(y_det_bot, z_det_bot) <= barrel_r + 1.0:
        raise ValueError("Bottom of skirt ridge must stay outside the hinge barrel")

    if pivot.style == "screw":
        pilot_d = _resolve_screw_pilot(pivot)
        if pilot_d <= 0.0:
            raise ValueError("Effective screw pilot diameter must be positive")
        problem = _screw_problem(pivot.screw, params)
        if problem is not None:
            raise ValueError(f"pivot.screw: {problem}")
    else:
        if pivot.diameter <= 0.0:
            raise ValueError(f"pivot.diameter must be positive, got {pivot.diameter}")
        if pivot.style == "through_hole":
            bore_d = pivot.diameter + pivot.fit_clearance
            if bore_d <= 0.0:
                raise ValueError(f"Effective through-bore ({bore_d:.2f}mm) must be positive")
            if core.barrel_diameter - bore_d < 4.0:
                raise ValueError(
                    f"core.barrel_diameter ({core.barrel_diameter}mm) must leave >= 2mm wall around "
                    f"the {bore_d:.2f}mm through-bore"
                )
        else:
            pin_d = pivot.diameter - pivot.fit_clearance
            if pin_d <= 0.0:
                raise ValueError(f"Effective pin diameter ({pin_d:.2f}mm) must be positive")
            if pin_d >= core.barrel_diameter - 2.0:
                raise ValueError(
                    f"Effective pin diameter ({pin_d:.2f}mm) is too large for barrel_diameter ({core.barrel_diameter}mm)"
                )
            if pivot.tip_chamfer < 0.0 or pivot.tip_chamfer >= min(pivot.length, pin_d / 2.0):
                raise ValueError("pivot.tip_chamfer must be non-negative and smaller than pin length and radius")
            if pivot.style == "separate_pins":
                socket_d = pin_d + 0.15
                if core.barrel_diameter - socket_d < 4.0:
                    raise ValueError(
                        f"core.barrel_diameter ({core.barrel_diameter}mm) must leave >= 2mm wall around "
                        f"the {socket_d:.2f}mm pin socket"
                    )
                if pivot.socket_depth <= 0.0:
                    raise ValueError("pivot.socket_depth must be positive")


def _fillet_sketch_vertex(
    sk: BuildSketch,
    target_yz: tuple[float, float],
    radius: float,
    tol: float = 0.05,
    edge_fraction: float = 0.45,
) -> None:
    """Fillet the sketch vertex closest to (target_y, target_z) if within tolerance."""
    if radius <= 0.0:
        return
    ty, tz = target_yz
    candidates = sk.vertices()
    if not candidates:
        return
    # BuildSketch(Plane.YZ) stores vertices and tangents in local sketch XY (X=Y, Y=Z).
    best = min(candidates, key=lambda v: math.hypot(v.X - ty, v.Y - tz))
    if math.hypot(best.X - ty, best.Y - tz) > tol:
        return
    # Guard radius against adjacent edges using the actual bend angle so shallow
    # bends (like the crest-to-bevel transition) keep their requested radius.
    adj_edges = [
        e for e in sk.edges() if any(math.hypot(ev.X - best.X, ev.Y - best.Y) <= 0.02 for ev in e.vertices())
    ]
    if not adj_edges:
        return
    min_len = min(e.length for e in adj_edges)
    if len(adj_edges) == 2:
        vecs: list[tuple[float, float]] = []
        for e in adj_edges:
            p0 = e.position_at(0.0)
            if math.hypot(p0.X - best.X, p0.Y - best.Y) <= 0.02:
                t = e.tangent_at(0.0)
                vy, vz = t.X, t.Y
            else:
                t = e.tangent_at(1.0)
                vy, vz = -t.X, -t.Y
            mag = math.hypot(vy, vz)
            if mag <= 1e-9:
                return
            vecs.append((vy / mag, vz / mag))
        dot = max(-1.0, min(1.0, vecs[0][0] * vecs[1][0] + vecs[0][1] * vecs[1][1]))
        alpha = math.acos(dot)
        if alpha <= 0.05 or alpha >= math.pi - 0.02:
            return
        tan_half_deflection = math.tan((math.pi - alpha) / 2.0)
        safe_r = min(radius, (edge_fraction * min_len) / tan_half_deflection)
    else:
        safe_r = min(radius, 0.45 * min_len)
    if safe_r > 0.05:
        fillet(best, radius=safe_r)


def _orient_shape(shape: Shape, body_ref: Shape, params: SteriliteGasketBoxLatchParams) -> Shape:
    """Transform a shape from the installed frame to the requested output orientation."""
    if params.printing.orientation == "print":
        rotated_ref = body_ref.rotate(Axis.Y, 90.0)
        bb = rotated_ref.bounding_box()
        offset = (-bb.center().X, -bb.center().Y, -bb.min.Z)
        return shape.rotate(Axis.Y, 90.0).translate(offset)
    return shape.translate((0.0, 0.0, params.core.barrel_diameter / 2.0))


def _make_separate_pin(pin_d: float, total_len: float, outer_chamfer: float, inner_chamfer: float) -> Part:
    """Build a printable snap-in pivot pin along +X with a flat bed-contact side on -Z."""
    pin_r = pin_d / 2.0
    flat_cut = min(0.35, pin_r * 0.15)
    with BuildPart() as pin:
        Cylinder(
            radius=pin_r,
            height=total_len,
            rotation=(0.0, 90.0, 0.0),
            align=(Align.MIN, Align.CENTER, Align.CENTER),
        )
        if outer_chamfer > 0.0:
            outer_edges = pin.faces().sort_by(Axis.X)[-1].edges()
            chamfer(outer_edges, length=outer_chamfer)
        if inner_chamfer > 0.0:
            inner_edges = pin.faces().sort_by(Axis.X)[0].edges()
            chamfer(inner_edges, length=inner_chamfer)
        if flat_cut > 0.05:
            slice_h = 2.0 * pin_r
            with Locations((total_len / 2.0, 0.0, -pin_r + flat_cut - slice_h / 2.0)):
                Box(total_len + 2.0, 2.0 * pin_d, slice_h, mode=Mode.SUBTRACT)
    return pin.part


def _build_latch_body(params: SteriliteGasketBoxLatchParams, *, include_integral_pins: bool) -> Part:
    """Build the main latch solid in the installed frame (pivot on X through origin)."""
    core, hook, hook_detent, skirt_ridge, pivot = (
        params.core,
        params.hook,
        params.hook_detent,
        params.skirt_ridge,
        params.pivot,
    )
    lay = _layout(params)
    w = core.width

    lower_pts: list[tuple[float, float]] = [lay.t_in, lay.p_det_bot]
    if lay.p_det_top is not None and lay.p_chan_bot is not None:
        lower_pts.extend([lay.p_det_top, lay.p_chan_bot])

    upper_pts: list[tuple[float, float]] = [lay.p_s_end] if lay.p_s_end is not None else [lay.p_hook_in]
    if lay.p_hook_taper is not None:
        upper_pts.append(lay.p_hook_taper)
    upper_pts.extend([lay.p_tip_bot, lay.p_tip_top, lay.p_top_out, lay.p_crease, lay.t_out])

    with BuildPart() as latch:
        with BuildSketch(Plane.YZ) as profile_sk:
            with BuildLine():
                if (
                    lay.p_s_start is not None
                    and lay.p_s_mid_top is not None
                    and lay.p_s_inflect is not None
                    and lay.p_s_mid_bot is not None
                    and lay.p_s_end is not None
                ):
                    Polyline(*lower_pts, lay.p_hook_det_in, lay.p_s_start)
                    ThreePointArc(lay.p_s_start, lay.p_s_mid_top, lay.p_s_inflect)
                    ThreePointArc(lay.p_s_inflect, lay.p_s_mid_bot, lay.p_s_end)
                    Polyline(*upper_pts)
                else:
                    Polyline(*lower_pts, *upper_pts)
                ThreePointArc(lay.t_out, lay.p_barrel_bot, lay.t_in)
            make_face()

            _fillet_sketch_vertex(profile_sk, lay.p_top_out, min(3.0, hook.thickness * 0.7))
            _fillet_sketch_vertex(profile_sk, lay.p_crease, 2.0)

            # Fillet both nose corners together so they stay symmetric up to a full bullnose.
            bevel_depth = hook.thickness - hook.nose_thickness
            has_bevel = lay.p_hook_taper is not None
            eff_nose_thick = hook.nose_thickness if has_bevel else hook.thickness
            tan_top = 1.0
            if has_bevel:
                beta = math.atan2(bevel_depth, hook.bevel_length)
                tan_bot = math.tan((math.pi / 2.0 - beta) / 2.0)
                r_max_bot = (0.45 * math.hypot(hook.bevel_length, bevel_depth)) / tan_bot
            else:
                tan_bot = 1.0
                bot_edge_len = lay.y_tip - (lay.p_s_end[0] if lay.p_s_end is not None else lay.p_hook_in[0])
                r_max_bot = (0.45 * bot_edge_len) / tan_bot
            top_edge_len = lay.y_tip - lay.p_top_out[0]
            r_max_vert = (0.94 * eff_nose_thick) / (tan_top + tan_bot)
            r_nose = min(hook.nose_radius, r_max_vert, r_max_bot, 0.45 * top_edge_len)
            if r_nose > 0.05:
                vs = profile_sk.vertices()
                v_top = min(vs, key=lambda v: math.hypot(v.X - lay.p_tip_top[0], v.Y - lay.p_tip_top[1]))
                v_bot = min(vs, key=lambda v: math.hypot(v.X - lay.p_tip_bot[0], v.Y - lay.p_tip_bot[1]))
                if (
                    math.hypot(v_top.X - lay.p_tip_top[0], v_top.Y - lay.p_tip_top[1]) <= 0.05
                    and math.hypot(v_bot.X - lay.p_tip_bot[0], v_bot.Y - lay.p_tip_bot[1]) <= 0.05
                ):
                    fillet([v_top, v_bot], radius=r_nose)

            if lay.p_hook_taper is not None:
                taper_r = (
                    hook_detent.radius
                    if (hook_detent is not None and lay.p_s_end is not None)
                    else min(3.0, hook.bevel_length * 0.6)
                )
                _fillet_sketch_vertex(
                    profile_sk,
                    lay.p_hook_taper,
                    taper_r,
                    edge_fraction=0.70 if lay.p_s_end is not None else 0.45,
                )
            if lay.p_s_start is not None and hook_detent is not None:
                _fillet_sketch_vertex(profile_sk, lay.p_hook_det_in, hook.inner_corner_radius, edge_fraction=0.70)
            else:
                _fillet_sketch_vertex(profile_sk, lay.p_hook_in, hook.inner_corner_radius)
            if lay.p_chan_bot is not None and lay.p_det_top is not None and lay.z_chan_bot is not None:
                _fillet_sketch_vertex(
                    profile_sk,
                    lay.p_chan_bot,
                    min(1.5, lay.ramp_dz * 0.75, (lay.z_hook_in - lay.z_chan_bot) * 0.25),
                )
                _fillet_sketch_vertex(
                    profile_sk,
                    lay.p_det_top,
                    min(0.8, skirt_ridge.height * 0.25, skirt_ridge.depth * 0.3),
                )
            _fillet_sketch_vertex(profile_sk, lay.p_det_bot, min(1.0, skirt_ridge.height * 0.25))
        extrude(amount=w / 2.0, both=True)

        # Recessed lower clearance pocket between the two side cheeks.
        pocket_half_w = w / 2.0 - core.cheek_thickness
        if pocket_half_w > 0.25:
            y_far = max(lay.barrel_r, lay.y_tip) + 10.0
            with BuildPart(mode=Mode.PRIVATE) as pocket:
                with BuildSketch(Plane.YZ) as pocket_sk:
                    Polygon(
                        lay.p_floor_bot,
                        lay.p_floor_top,
                        (y_far, lay.z_det_bot),
                        (y_far, -lay.barrel_r),
                        align=None,
                    )
                    Circle(lay.barrel_r, mode=Mode.SUBTRACT)
                    _fillet_sketch_vertex(pocket_sk, lay.p_floor_top, 1.0)
                extrude(amount=pocket_half_w, both=True)
                if params.printing.self_supporting_pocket:
                    diag_dy = lay.t_in[0] - lay.p_det_bot[0]
                    diag_dz = lay.t_in[1] - lay.p_det_bot[1]
                    diag_len = math.hypot(diag_dy, diag_dz)
                    u_ny, u_nz = -diag_dz / diag_len, diag_dy / diag_len
                    for sx in (-1.0, 1.0):
                        if pocket.part is None or len(pocket.solids()) == 0:
                            break
                        cut_plane = Plane(
                            (sx * pocket_half_w, lay.p_det_bot[0], lay.p_det_bot[1]),
                            z_dir=(-sx, u_ny, u_nz),
                        )
                        split(bisect_by=cut_plane, keep=Keep.TOP)

            if pocket.part is not None and len(pocket.solids()) > 0 and pocket.part.volume > 1e-3:
                insert(pocket.part, mode=Mode.SUBTRACT)

        if pivot.style == "screw":
            pilot_r = _resolve_screw_pilot(pivot) / 2.0
            with BuildSketch(Plane.YZ.offset(-w / 2.0)):
                Circle(pilot_r)
            extrude(amount=w, mode=Mode.SUBTRACT)
            csk = 0.4
            for sx in (-1.0, 1.0):
                plane = Plane((sx * w / 2.0, 0.0, 0.0), z_dir=(-sx, 0.0, 0.0))
                insert(Solid.make_cone(pilot_r + csk, pilot_r, csk, plane), mode=Mode.SUBTRACT)
        elif pivot.style == "through_hole":
            bore_r = (pivot.diameter + pivot.fit_clearance) / 2.0
            with BuildSketch(Plane.YZ.offset(-w / 2.0)):
                Circle(bore_r)
            extrude(amount=w, mode=Mode.SUBTRACT)
        elif pivot.style == "integral" and include_integral_pins:
            pin_r = (pivot.diameter - pivot.fit_clearance) / 2.0
            for sx in (-1.0, 1.0):
                axis = Axis((sx * w / 2.0, 0.0, 0.0), (sx, 0.0, 0.0))
                pin_solid = Solid.make_cylinder(pin_r, pivot.length, Plane(axis.position, z_dir=axis.direction))
                if pivot.tip_chamfer > 0.0:
                    tip_edges = pin_solid.faces().sort_by(axis)[-1].edges()
                    pin_solid = pin_solid.chamfer(pivot.tip_chamfer, pivot.tip_chamfer, tip_edges)
                insert(pin_solid)
        elif pivot.style == "separate_pins":
            pin_d = pivot.diameter - pivot.fit_clearance
            socket_r = (pin_d + 0.15) / 2.0
            eff_socket_depth = min(pivot.socket_depth, w / 2.0 - 1.0)
            for sx in (-1.0, 1.0):
                plane = Plane((sx * w / 2.0, 0.0, 0.0), z_dir=(-sx, 0.0, 0.0))
                insert(Solid.make_cylinder(socket_r, eff_socket_depth, plane), mode=Mode.SUBTRACT)

    return latch.part


def create_sterilite_gasket_box_latch(params: SteriliteGasketBoxLatchParams) -> Part | Compound:
    """Build the Sterilite 1932-L Gasket Box replacement latch.

    Installed frame: pivot axis on global X through the origin, width centered
    in X, +Y pointing inward toward the box, and +Z pointing up toward the lid.
    """
    _validate(params)
    core, pivot = params.core, params.pivot
    w = core.width

    body = _build_latch_body(params, include_integral_pins=True)
    oriented_body = _orient_shape(body, body, params)

    if pivot.style == "separate_pins":
        pin_d = pivot.diameter - pivot.fit_clearance
        pin_r = pin_d / 2.0
        eff_socket_depth = min(pivot.socket_depth, w / 2.0 - 1.0)
        total_len = eff_socket_depth + pivot.length
        inner_chamfer = min(0.4, pin_r * 0.25)
        raw_pin = _make_separate_pin(pin_d, total_len, pivot.tip_chamfer, inner_chamfer)

        if params.printing.orientation == "installed":
            pin_pos = Pos(w / 2.0 - eff_socket_depth, 0.0, 0.0) * raw_pin
            pin_neg = Pos(-(w / 2.0 - eff_socket_depth), 0.0, 0.0) * raw_pin.rotate(Axis.Z, 180.0)
            children = [
                oriented_body,
                _orient_shape(pin_pos, body, params),
                _orient_shape(pin_neg, body, params),
            ]
        else:
            body_bb = oriented_body.bounding_box()
            pin_bb = raw_pin.bounding_box()
            pin_y = body_bb.max.Y + 10.0 + pin_r
            pin_z = -pin_bb.min.Z
            pin_spacing = 10.0
            pin_1 = raw_pin.translate((-total_len - pin_spacing / 2.0, pin_y, pin_z))
            pin_2 = raw_pin.translate((pin_spacing / 2.0, pin_y, pin_z))
            children = [oriented_body, pin_1, pin_2]

        return Compound(children=children, label=MODEL_NAME)

    oriented_body.label = MODEL_NAME
    return oriented_body


def preview_sterilite_gasket_box_latch(params: SteriliteGasketBoxLatchParams) -> Compound:
    """Show mating pivot hardware and a translucent Sterilite box rim & base ears."""
    _validate(params)
    core, pivot = params.core, params.pivot
    lay = _layout(params)
    w = core.width

    body_ref = _build_latch_body(params, include_integral_pins=True)

    hardware_color = Color(0.55, 0.58, 0.64)
    ref_shapes: list[Shape] = []

    if pivot.style == "screw":
        eff_depth = min(12.0, w / 2.0 - 0.5)
        pilot_d = _resolve_screw_pilot(pivot)
        outside = _screw_seats_outside(pivot)
        for sx in (-1.0, 1.0):
            if outside:
                seat_x = sx * (w / 2.0 + 0.5 + EAR_THICKNESS)
                in_plane = Plane((seat_x, 0.0, 0.0), z_dir=(-sx, 0.0, 0.0))
                shank_r = pivot.screw.major_diameter / 2.0
                shank_len = eff_depth + 3.0
            else:
                seat_x = sx * w / 2.0
                in_plane = Plane((seat_x, 0.0, 0.0), z_dir=(-sx, 0.0, 0.0))
                shank_r = pilot_d / 2.0
                shank_len = eff_depth
            head = _make_reference_screw_head(pivot.screw, pivot.screw_head, seat_x, sx, seats_outside=outside)
            screw = Solid.make_cylinder(shank_r, shank_len, in_plane) + head
            screw.color = hardware_color
            screw.label = "Reference Pivot Screw"
            ref_shapes.append(_orient_shape(screw, body_ref, params))
    elif pivot.style == "through_hole":
        rod = Solid.make_cylinder(
            pivot.diameter / 2.0,
            w + 10.0,
            Plane((-(w + 10.0) / 2.0, 0.0, 0.0), z_dir=(1.0, 0.0, 0.0)),
        )
        rod.color = hardware_color
        rod.label = "Reference Pivot Rod"
        ref_shapes.append(_orient_shape(rod, body_ref, params))

    # Translucent Sterilite base hinge ears + lid rim ledge (no color = 25% gray in SliderCAD).
    ear_thick = EAR_THICKNESS
    ear_r = EAR_RADIUS
    ear_hole_r = EAR_HOLE_DIAMETER / 2.0
    ear_top_z = lay.z_det_top + 0.2
    for sx in (-1.0, 1.0):
        ear_x = sx * (w / 2.0 + 0.5)
        with BuildPart() as ear:
            with BuildSketch(Plane.YZ.offset(ear_x)):
                with BuildLine():
                    Polyline(
                        (-ear_r, 0.0),
                        (-ear_r, ear_top_z),
                        (ear_r, ear_top_z),
                        (ear_r, 0.0),
                    )
                    CenterArc((0.0, 0.0), ear_r, 0.0, -180.0)
                make_face()
                Circle(ear_hole_r, mode=Mode.SUBTRACT)
            extrude(amount=sx * ear_thick)
        ear_part = _orient_shape(ear.part, body_ref, params)
        ear_part.label = "Reference Sterilite Base Ear"
        ref_shapes.append(ear_part)

    # Simplified lid rim ledge sitting inside the upper hook channel.
    lid_bot_z = lay.z_det_top + 0.6
    lid_deck_z = lay.z_hook_in - 0.3
    detent_active = params.hook_detent is not None and params.hook_detent.depth > 0.0
    lid_front_y = (lay.p_hook_det_in[0] if detent_active else lay.p_hook_in[0]) + 0.5
    lid_back_y = lay.y_tip + 4.0
    if (
        detent_active
        and lay.p_s_start is not None
        and lay.p_s_end is not None
        and lay.p_s_end[0] - lid_front_y >= 1.0
    ):
        lid_lip_z = lay.z_hook_det - 0.3
        lip_top_y = max(lid_front_y + 0.5, lay.p_s_start[0])
        with BuildPart() as lid:
            with BuildSketch(Plane.YZ):
                Polygon(
                    (lid_front_y, lid_bot_z),
                    (lid_front_y, lid_lip_z),
                    (lip_top_y, lid_lip_z),
                    (lay.p_s_end[0], lid_deck_z),
                    (lid_back_y, lid_deck_z),
                    (lid_back_y, lid_bot_z),
                    align=None,
                )
            extrude(amount=(w + 20.0) / 2.0, both=True)
        lid_ledge = lid.part
    else:
        lid_ledge = Box(
            w + 20.0,
            lid_back_y - lid_front_y,
            lid_deck_z - lid_bot_z,
            align=(Align.CENTER, Align.MIN, Align.MIN),
        ).translate((0.0, lid_front_y, lid_bot_z))
    lid_part = _orient_shape(lid_ledge, body_ref, params)
    lid_part.label = "Reference Sterilite Lid Rim"
    ref_shapes.append(lid_part)

    return Compound(children=ref_shapes, label="Reference")


def export_filename(params: SteriliteGasketBoxLatchParams) -> str:
    """Return the standardized export stem (no extension)."""
    core = params.core
    return f"sterilite_gasket_box_latch_{core.width:g}x{core.pivot_to_hook:g}mm_{params.pivot.style}".lower()


if __name__ == "__main__":
    from slidercad import main

    main()
