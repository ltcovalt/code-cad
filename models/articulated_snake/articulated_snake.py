"""
Parametric print-in-place articulated snake with staggered diamond scales and optional rattle tail.

Designed for support-free FDM 3D printing on a flat build plate (Z = 0):
- Bottom-enclosed vertical-pin (or optional open cross-bar) hinges printed in place with tunable clearance
- Staggered 1-2-1 raised diamond scales (or keeled chevrons / smooth lofted links)
- Simple sculpted viper head with recessed eye sockets and domed eyeballs
- Choice of sleek tapered tail or segmented rattlesnake rattle
- S-curve, straight, or coiled spiral build-plate layouts
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from build123d import *
from slidercad import group, param


@dataclass
class BodyParams:
    """Overall size, proportions, and build-plate posture."""

    total_length: float = param(
        152.0,
        description="Total spine length from snout to tail tip (152 mm ≈ 6 inches)",
        unit="mm",
        min=90.0,
        max=380.0,
        step=2.0,
    )
    width: float = param(
        18.0,
        description="Maximum body width at the widest mid-front segment",
        unit="mm",
        min=13.0,
        max=34.0,
        step=0.5,
    )
    height: float = param(
        11.5,
        description="Maximum body height from flat belly to dorsal ridge",
        unit="mm",
        min=8.5,
        max=24.0,
        step=0.5,
    )
    segment_count: int | None = param(
        None,
        description="Number of articulated body segments (Auto computes from length and width)",
        min=6,
        max=40,
        step=1,
    )
    layout: Literal["s_curve", "straight", "coiled"] = param(
        "s_curve",
        description="Print-bed posture: S-curve, straight line, or coiled spiral",
    )
    curve_amplitude: float = param(
        16.0,
        description="Peak joint bend angle along the S-curve",
        unit="deg",
        min=4.0,
        max=22.0,
        step=1.0,
        when={"layout": "s_curve"},
    )


@dataclass
class HeadParams:
    """Head shape, size, and venomous-viper proportions."""

    shape: Literal["arrowhead", "viper", "rounded"] = param(
        "arrowhead",
        description="Broad triangular arrowhead (pit viper / rattlesnake), balanced viper, or sleek rounded python head",
    )
    length_scale: float = param(
        1.0,
        description="Head length multiplier",
        min=0.75,
        max=1.45,
        step=0.05,
    )
    width_scale: float = param(
        1.0,
        description="Head width / venom-gland jowl flare multiplier",
        min=0.80,
        max=1.45,
        step=0.05,
    )
    height_scale: float = param(
        1.0,
        description="Head height multiplier (lower = flatter venomous profile)",
        min=0.75,
        max=1.30,
        step=0.05,
    )
    snout_taper: float = param(
        0.45,
        description="Snout shape from very broad/blunt (0) to sleeker tapered viper nose (1)",
        min=0.0,
        max=1.0,
        step=0.05,
    )
    snout_length: float = param(
        0.82,
        description="Snout length in front of the eyes (lower = shorter, stubbier snout)",
        min=0.40,
        max=1.45,
        step=0.05,
    )
    nose_tip_radius: float = param(
        4.2,
        description="Rounding radius at the tip of the nose",
        unit="mm",
        min=0.6,
        max=9.0,
        step=0.2,
    )
    cheek_length: float = param(
        3.0,
        description="Length of the straight/flat outer cheekbone section",
        unit="mm",
        min=0.0,
        max=12.0,
        step=0.5,
    )
    cheek_radius: float = param(
        3.0,
        description="Rounding radius entering and leaving the cheekbone",
        unit="mm",
        min=0.6,
        max=8.0,
        step=0.2,
    )
    eye_size: float = param(
        1.0,
        description="Eye socket and eyeball size multiplier",
        min=0.6,
        max=1.4,
        step=0.05,
    )
    scale_blend: float = param(
        0.35,
        description="Subtle scale texture on the back of the head to blend into the body (0 = smooth head)",
        min=0.0,
        max=1.0,
        step=0.05,
        when={"scales.style": ["overlapping", "spiky", "viper_scales"]},
    )


@dataclass
class ScaleParams:
    """Surface scale pattern and tail style."""

    style: Literal["overlapping", "spiky", "viper_scales", "smooth"] = param(
        "overlapping",
        description="Multi-row brick-laid overlapping scales, swept bush-viper spikes, single-row viper columns, or smooth textureless links",
    )
    scale_relief: float = param(
        1.3,
        description="Radial flare height of the overlapping scales or spikes",
        unit="mm",
        min=0.4,
        max=3.2,
        step=0.1,
        when={"style": ["overlapping", "spiky", "viper_scales"]},
    )
    scale_rows: int = param(
        3,
        description="Number of staggered overlapping scale rows per segment",
        min=2,
        max=4,
        step=1,
        when={"style": "overlapping"},
    )
    tail_style: Literal["tapered", "rattle"] = param(
        "tapered",
        description="Articulated tapered tail or individually articulated rattlesnake rattle",
    )
    tail_segments: int = param(
        3,
        description="Number of articulated pieces in the tapered tail",
        min=1,
        max=5,
        step=1,
        when={"tail_style": "tapered"},
    )
    rattle_beads: int = param(
        4,
        description="Number of individually articulated beads on the rattle tail",
        min=2,
        max=7,
        step=1,
        when={"tail_style": "rattle"},
    )
    tail_scale: float = param(
        0.85,
        description="Size multiplier for the articulated tail or rattle (width, height, and length)",
        min=0.60,
        max=1.35,
        step=0.05,
    )


@dataclass
class JointParams:
    """Print-in-place hinge style, clearance, and outer shell spacing."""

    style: Literal["enclosed", "open_hinge"] = param(
        "enclosed",
        description="Bottom-enclosed vertical-pin hinge (solid flat belly) or bottom-open horizontal cross-bar hinge (looser vertical drape)",
    )
    clearance: float = param(
        0.4,
        description="Air gap between interlocking hinge parts (0.35–0.45 mm typical for 0.4 mm nozzle)",
        unit="mm",
        min=0.2,
        max=0.7,
        step=0.05,
    )
    segment_gap: float = param(
        0.8,
        description="Minimum gap between outer segment shells along the dorsal centerline",
        unit="mm",
        min=0.4,
        max=2.0,
        step=0.1,
    )


@dataclass
class ArticulatedSnakeParams:
    """Parametric print-in-place articulated snake."""

    body: BodyParams = group(BodyParams)
    head: HeadParams = group(HeadParams)
    scales: ScaleParams = group(ScaleParams)
    joints: JointParams = group(JointParams)


@dataclass(frozen=True)
class _HingeSpec:
    """Derived dimensions for either a bottom-enclosed vertical-pin or open cross-bar joint."""

    style: str
    clearance: float
    z_slot_top: float
    slot_front_x: float
    slot_hw_0: float
    x_rear_0: float
    # Enclosed vertical-pin fields
    floor_h: float = 0.0
    r_pin: float = 0.0
    r_hole: float = 0.0
    ring_wall: float = 0.0
    r_ring: float = 0.0
    neck_hw: float = 0.0
    r_pocket: float = 0.0
    slope: float = 0.0
    z_at_rear: float = 0.0
    z_ring_top: float = 0.0
    y_pock_flat: float = 0.0
    y_ring_flat: float = 0.0
    # Open cross-bar hinge fields
    loop_w: float = 0.0
    bar_d: float = 0.0
    rail_h: float = 0.0
    z_loop_bot_1: float = 0.0
    z_bar_0: float = 0.0
    z_bar_1: float = 0.0
    z_loop_top_0: float = 0.0
    z_loop_top_1: float = 0.0
    hole_rx: float = 0.0
    loop_front_x: float = 0.0


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _viper_shell_hw(hw: float, h: float, z: float) -> float:
    """Return the viper body cross-section half-width at height z."""
    if z >= h:
        return 0.0
    z_c = 0.24 * h
    if z <= z_c:
        t = max(0.0, z / max(0.1, z_c))
        return hw * (0.72 + 0.28 * t)
    b = max(0.5, h - z_c)
    u = (z - z_c) / b
    return hw * math.sqrt(max(0.0, 1.0 - u * u))


def _min_tail_dims_for_clearance(clearance: float, style: str = "enclosed") -> tuple[float, float]:
    """Return safe minimum (width, height) for an intermediate articulated tail pivot."""
    if style == "open_hinge":
        z_slot_min = 2.0 * 1.00 + 1.15 + 3.0 * clearance
        hole_rx_min = 1.15 / 2.0 + clearance + 0.50 * 1.35 * math.sin(math.radians(22.0)) + 0.14
        loop_front_min = hole_rx_min + 1.00
        max_swing = math.radians(21.0)
        hw_front_min = (
            max(0.0, loop_front_min - 0.25) * math.sin(max_swing)
            + (1.35 / 2.0) * math.cos(max_swing)
            + clearance
            + 0.15
        )
        return 2.0 * (hw_front_min + 0.90), z_slot_min + 1.45

    slope = 0.88
    floor_h = 0.65
    r_pin = 0.80
    ring_wall = 0.85
    front_edge_h = 0.80
    floor_margin = 0.40

    r_hole = r_pin + clearance
    r_ring = r_hole + ring_wall
    r_pocket = r_ring + clearance + 0.12
    x_rear_0 = -(r_pin + floor_margin)
    z_at_rear = floor_h + clearance * math.hypot(1.0, slope)
    z_ring_top = z_at_rear + slope * (r_ring - x_rear_0) + front_edge_h
    z_slot_top = z_ring_top + clearance

    gable_cham = min(0.95, max(0.45, 0.34 * r_pocket))
    h_min = z_slot_top + 1.35
    hw_min = 0.0
    for idx in range(41):
        z = floor_h + (z_slot_top - floor_h) * idx / 40.0
        p_hw = r_pocket - max(0.0, z - (z_slot_top - gable_cham))
        f = _viper_shell_hw(1.0, h_min, z)
        hw_min = max(hw_min, (p_hw + 0.85) / max(0.1, f))
    return 2.0 * hw_min, h_min


def _make_hinge_spec(
    width: float,
    height: float,
    clearance: float,
    *,
    compact: bool = False,
    style: str = "enclosed",
) -> _HingeSpec:
    """Compute a self-consistent, support-free hinge spec for a joint of given width/height."""
    if style == "open_hinge":
        if compact:
            loop_w = _clamp(0.18 * width, 1.35, 2.1)
            bar_d = _clamp(0.18 * height, 1.15, 1.70)
            rail_h = _clamp(0.16 * height, 1.00, 1.40)
            z_budget = height - 1.15 - 3.0 * clearance
            raw_stack = 2.0 * rail_h + bar_d
            if raw_stack > z_budget and raw_stack > 0.0:
                scale = max(0.95 / min(rail_h, bar_d), z_budget / raw_stack)
                rail_h = max(0.95, rail_h * scale)
                bar_d = max(1.10, bar_d * scale)
            hole_rx = bar_d / 2.0 + clearance + 0.50 * loop_w * math.sin(math.radians(22.0)) + 0.14
            loop_front_x = hole_rx + rail_h
            slot_front_x = loop_front_x + clearance + 0.30
            slot_hw_0 = loop_w / 2.0 + clearance + 0.18
            x_rear_0 = -(bar_d / 2.0 + 1.05)
        else:
            loop_w = _clamp(0.145 * width, 2.0, 2.9)
            bar_d = _clamp(0.18 * height, 1.7, 2.3)
            rail_h = _clamp(0.16 * height, 1.4, 1.9)
            z_budget = height - 0.9 - 3.0 * clearance
            raw_stack = 2.0 * rail_h + bar_d
            if raw_stack > z_budget and raw_stack > 0.0:
                scale = max(1.25 / min(rail_h, bar_d), z_budget / raw_stack)
                rail_h = max(1.25, rail_h * scale)
                bar_d = max(1.30, bar_d * scale)
            hole_rx = bar_d / 2.0 + clearance + 0.50 * loop_w * math.sin(math.radians(22.0)) + 0.18
            loop_front_x = hole_rx + rail_h
            slot_front_x = loop_front_x + clearance + 0.45
            slot_hw_0 = loop_w / 2.0 + clearance + 0.35
            x_rear_0 = -(bar_d / 2.0 + 1.35)

        z_loop_bot_1 = rail_h
        z_bar_0 = z_loop_bot_1 + clearance
        z_bar_1 = z_bar_0 + bar_d
        z_loop_top_0 = z_bar_1 + clearance
        z_loop_top_1 = z_loop_top_0 + rail_h
        z_slot_top = z_loop_top_1 + clearance
        return _HingeSpec(
            style="open_hinge",
            clearance=clearance,
            z_slot_top=z_slot_top,
            slot_front_x=slot_front_x,
            slot_hw_0=slot_hw_0,
            x_rear_0=x_rear_0,
            loop_w=loop_w,
            bar_d=bar_d,
            rail_h=rail_h,
            z_loop_bot_1=z_loop_bot_1,
            z_bar_0=z_bar_0,
            z_bar_1=z_bar_1,
            z_loop_top_0=z_loop_top_0,
            z_loop_top_1=z_loop_top_1,
            hole_rx=hole_rx,
            loop_front_x=loop_front_x,
        )

    slope = 0.88
    if compact:
        floor_h = 0.65
        r_pin = _clamp(0.085 * width, 0.80, 1.05)
        ring_wall = _clamp(0.085 * width, 0.85, 1.05)
        front_edge_h = 0.80
        floor_margin = 0.40
        neck_hw = _clamp(0.090 * width, 0.80, 1.05)
    else:
        floor_h = 0.80
        r_pin = _clamp(0.072 * width, 0.95, 1.30)
        ring_wall = _clamp(0.068 * width, 0.95, 1.20)
        front_edge_h = 0.90
        floor_margin = 0.50
        neck_hw = _clamp(0.085 * width, 0.95, 1.40)

    for _ in range(4):
        r_hole = r_pin + clearance
        r_ring = r_hole + ring_wall
        x_rear_0 = -(r_pin + floor_margin)
        z_at_rear = floor_h + clearance * math.hypot(1.0, slope)
        z_ring_top = z_at_rear + slope * (r_ring - x_rear_0) + front_edge_h
        z_slot_top = z_ring_top + clearance
        if z_slot_top <= height - 1.25:
            break
        r_pin = max(0.75, r_pin - 0.08)
        ring_wall = max(0.80, ring_wall - 0.08)
        front_edge_h = max(0.75, front_edge_h - 0.05)
        floor_h = max(0.60, floor_h - 0.04)
        floor_margin = max(0.38, floor_margin - 0.03)

    neck_hw = min(neck_hw, 0.72 * r_ring)
    r_pocket = r_ring + clearance + 0.12
    gable_cham = min(0.95, max(0.45, 0.34 * r_pocket))
    y_pock_flat = r_pocket - gable_cham
    y_ring_flat = max(0.25, y_pock_flat - r_ring * math.sin(math.radians(21.0)) - clearance * 0.45)

    return _HingeSpec(
        style="enclosed",
        clearance=clearance,
        z_slot_top=z_slot_top,
        slot_front_x=r_pocket,
        slot_hw_0=r_pocket,
        x_rear_0=x_rear_0,
        floor_h=floor_h,
        r_pin=r_pin,
        r_hole=r_hole,
        ring_wall=ring_wall,
        r_ring=r_ring,
        neck_hw=neck_hw,
        r_pocket=r_pocket,
        slope=slope,
        z_at_rear=z_at_rear,
        z_ring_top=z_ring_top,
        y_pock_flat=y_pock_flat,
        y_ring_flat=y_ring_flat,
    )


def _body_profile_points(hw: float, h: float) -> list[tuple[float, float]]:
    """Return 7-point symmetric viper cross-section in (Y, Z) with flat belly on Z = 0."""
    return [
        (-0.72 * hw, 0.0),
        (-hw, 0.30 * h),
        (-0.60 * hw, 0.76 * h),
        (0.0, h),
        (0.60 * hw, 0.76 * h),
        (hw, 0.30 * h),
        (0.72 * hw, 0.0),
    ]


def _make_section_wire(x: float, hw: float, h: float) -> Wire:
    """Create a closed Wire for the viper cross-section on plane YZ shifted to X = x."""
    pts = [Vector(x, y, z) for y, z in _body_profile_points(hw, h)]
    return Wire.make_polygon(pts)


def _make_rattle_section_wire(x: float, hw: float, h: float) -> Wire:
    """Create a plump 9-point rounded rattle-lobe cross-section with flat belly on Z = 0."""
    pts = [
        Vector(x, -0.72 * hw, 0.0),
        Vector(x, -hw, 0.34 * h),
        Vector(x, -0.96 * hw, 0.64 * h),
        Vector(x, -0.78 * hw, 0.86 * h),
        Vector(x, 0.0, h),
        Vector(x, 0.78 * hw, 0.86 * h),
        Vector(x, 0.96 * hw, 0.64 * h),
        Vector(x, hw, 0.34 * h),
        Vector(x, 0.72 * hw, 0.0),
    ]
    return Wire.make_polygon(pts)


def _make_head_section_wire(
    x: float,
    hw: float,
    h: float,
    brow_w: float,
    brow_h: float,
    relief: float = 0.0,
    phase: int = 0,
    scale_pitch_deg: float = 30.0,
    *,
    detailed: bool = False,
) -> Wire:
    """Create a head cross-section with flat belly on YZ at X = x and optional subtle scale texture."""
    if not detailed and relief <= 0.0:
        pts = [
            Vector(x, -0.74 * hw, 0.0),
            Vector(x, -hw, 0.32 * h),
            Vector(x, -0.92 * hw, 0.62 * h),
            Vector(x, -brow_w * hw, brow_h * h),
            Vector(x, 0.0, h),
            Vector(x, brow_w * hw, brow_h * h),
            Vector(x, 0.92 * hw, 0.62 * h),
            Vector(x, hw, 0.32 * h),
            Vector(x, 0.74 * hw, 0.0),
        ]
        return Wire.make_polygon(pts)

    # Smooth 13-point arch interpolated across the 9 key profile angles for subtle crown/jowl scales
    # Map angle theta in [-90, 90] through the viper arch control profile
    key_t = [-90.0, -72.0, -52.0, -28.0, 0.0, 28.0, 52.0, 72.0, 90.0]
    key_y = [-0.74 * hw, -hw, -0.92 * hw, -brow_w * hw, 0.0, brow_w * hw, 0.92 * hw, hw, 0.74 * hw]
    key_z = [0.0, 0.32 * h, 0.62 * h, brow_h * h, h, brow_h * h, 0.62 * h, 0.32 * h, 0.0]

    half_p = 0.5 * scale_pitch_deg
    pts: list[Vector] = []
    for idx in range(13):
        theta = -90.0 + idx * 15.0
        # Piecewise linear interpolation along the arch
        y0, z0 = key_y[0], key_z[0]
        for k in range(len(key_t) - 1):
            if key_t[k] <= theta <= key_t[k + 1]:
                t = (theta - key_t[k]) / (key_t[k + 1] - key_t[k])
                y0 = key_y[k] + t * (key_y[k + 1] - key_y[k])
                z0 = key_z[k] + t * (key_z[k + 1] - key_z[k])
                break
        if relief <= 0.0 or abs(theta) >= 78.0:
            bump = 0.0
        else:
            u = (theta + (half_p if phase == 1 else 0.0)) % scale_pitch_deg
            d = min(u, scale_pitch_deg - u)
            raw = max(0.0, 1.0 - d / half_p) ** 1.4
            atten = 1.0 - max(0.0, (abs(theta) - 52.0) / 26.0)
            bump = raw * atten
        ny = math.sin(math.radians(theta))
        nz = math.cos(math.radians(theta))
        pts.append(Vector(x, y0 + relief * bump * ny, max(0.0, z0 + relief * bump * nz)))
    return Wire.make_polygon(pts)


def _build_loop(hinge: _HingeSpec, embed_rear_x: float) -> Solid:
    """Build the forward-extending hinge loop or corbelled ring around local X = 0."""
    if hinge.style == "open_hinge":
        outer_pts = [
            (embed_rear_x, 0.0),
            (hinge.loop_front_x, 0.0),
            (hinge.loop_front_x, hinge.z_loop_top_1),
            (embed_rear_x, hinge.z_loop_top_1),
        ]
        cham = min(0.40, 0.45 * hinge.rail_h)
        inner_pts = [
            (-hinge.hole_rx, hinge.z_loop_bot_1),
            (hinge.hole_rx, hinge.z_loop_bot_1),
            (hinge.hole_rx, hinge.z_loop_top_0 - cham),
            (hinge.hole_rx - cham, hinge.z_loop_top_0),
            (-hinge.hole_rx + cham, hinge.z_loop_top_0),
            (-hinge.hole_rx, hinge.z_loop_top_0 - cham),
        ]
        with BuildPart() as bp:
            with BuildSketch(Plane.XZ):
                Polygon(*outer_pts, align=Align.NONE)
                Polygon(*inner_pts, align=Align.NONE, mode=Mode.SUBTRACT)
            extrude(amount=hinge.loop_w / 2.0, both=True)
            front_edges = bp.edges().filter_by(Axis.Z).sort_by(Axis.X)[-2:]
            chamfer(front_edges, length=min(0.35, 0.35 * hinge.loop_w))
        return bp.part.solids()[0]

    neck_front_x = -0.25 * hinge.r_pin
    neck_len = max(0.5, neck_front_x - embed_rear_x)
    neck_cx = 0.5 * (embed_rear_x + neck_front_x)
    with BuildPart() as bp_ring:
        with BuildSketch(Plane.XY):
            Circle(hinge.r_ring)
            with Locations((neck_cx, 0.0)):
                Rectangle(neck_len, 2.0 * hinge.neck_hw)
            Circle(hinge.r_hole, mode=Mode.SUBTRACT)
        extrude(amount=hinge.z_ring_top)

    x_clip_0 = embed_rear_x - 1.0
    x_clip_1 = hinge.r_ring + 1.0
    x_zero = hinge.x_rear_0 - hinge.z_at_rear / hinge.slope
    z_bot_1 = hinge.z_at_rear + hinge.slope * (x_clip_1 - hinge.x_rear_0)
    z_embed_top = min(hinge.z_ring_top, hinge.z_at_rear + 1.85)
    x_taper_start = -hinge.r_hole
    x_taper_end = max(x_clip_0 + 0.2, min(x_taper_start - 0.1, embed_rear_x))

    xz_pts: list[tuple[float, float]] = []
    if x_zero > x_clip_0 + 1e-3:
        xz_pts.extend([(x_clip_0, 0.0), (x_zero, 0.0)])
    else:
        z_bot_0 = max(0.0, hinge.z_at_rear + hinge.slope * (x_clip_0 - hinge.x_rear_0))
        xz_pts.append((x_clip_0, z_bot_0))
    xz_pts.extend(
        [
            (x_clip_1, z_bot_1),
            (x_clip_1, hinge.z_ring_top + 0.5),
            (x_taper_start, hinge.z_ring_top + 0.5),
            (x_taper_end, z_embed_top),
            (x_clip_0, z_embed_top),
        ]
    )
    with BuildPart() as bp_slope:
        with BuildSketch(Plane.XZ):
            Polygon(*xz_pts, align=Align.NONE)
        extrude(amount=hinge.r_ring + 2.0, both=True)

    y_ext = hinge.r_ring + 1.0
    z_side = hinge.z_ring_top - max(0.0, y_ext - hinge.y_ring_flat)
    yz_ring_pts = [
        (-y_ext, -0.5),
        (y_ext, -0.5),
        (y_ext, z_side),
        (hinge.y_ring_flat, hinge.z_ring_top),
        (-hinge.y_ring_flat, hinge.z_ring_top),
        (-y_ext, z_side),
    ]
    with BuildPart() as bp_gable:
        with BuildSketch(Plane.YZ):
            Polygon(*yz_ring_pts, align=Align.NONE)
        extrude(amount=max(abs(embed_rear_x), hinge.r_ring) + 2.0, both=True)

    return (bp_ring.part & bp_slope.part & bp_gable.part).solids()[0]


def _build_rear_slot_cutter(hinge: _HingeSpec, max_hw: float, rear_extent: float) -> Solid:
    """Build the rear slot or bottom-enclosed pocket cutter around X = 0 for +/-21 deg yaw."""
    max_swing = math.radians(21.0)
    if hinge.style == "open_hinge":
        x0 = -rear_extent
        x1 = hinge.slot_front_x
        hw_0 = hinge.slot_hw_0
        hw_front_need = (
            max(0.0, hinge.loop_front_x - 0.25) * math.sin(max_swing)
            + (hinge.loop_w / 2.0) * math.cos(max_swing)
            + hinge.clearance
            + 0.15
        )
        hw_back_need = (
            abs(x0) * math.sin(max_swing) + (hinge.loop_w / 2.0) * math.cos(max_swing) + hinge.clearance + 0.15
        )
        hw_back = min(max_hw, max(hw_0, hw_back_need))
        hw_front = min(max_hw, max(hw_0, hw_front_need))
        pts = [
            (x0, -hw_back),
            (0.0, -hw_0),
            (x1, -hw_front),
            (x1, hw_front),
            (0.0, hw_0),
            (x0, hw_back),
        ]
        with BuildPart() as bp:
            with BuildSketch(Plane.XY.offset(-0.1)):
                Polygon(*pts, align=Align.NONE)
            extrude(amount=hinge.z_slot_top + 0.1)
        return bp.part.solids()[0]

    r_pock = min(max_hw, hinge.r_pocket)
    hw_back = min(
        max_hw,
        rear_extent * math.sin(max_swing) + hinge.neck_hw * math.cos(max_swing) + hinge.clearance + 0.15,
    )
    hw_zero = min(max_hw, hinge.neck_hw * math.cos(max_swing) + hinge.clearance + 0.15)
    with BuildPart() as bp_pock:
        with BuildSketch(Plane.XY.offset(hinge.floor_h)):
            Circle(r_pock)
            Polygon(
                (-rear_extent, -hw_back),
                (0.0, -hw_zero),
                (0.0, hw_zero),
                (-rear_extent, hw_back),
                align=Align.NONE,
            )
        extrude(amount=hinge.z_slot_top - hinge.floor_h)

    y_ext = max(r_pock, hw_back) + 1.0
    z_side = hinge.z_slot_top - max(0.0, y_ext - hinge.y_pock_flat)
    yz_pock_pts = [
        (-y_ext, hinge.floor_h - 0.5),
        (y_ext, hinge.floor_h - 0.5),
        (y_ext, z_side),
        (hinge.y_pock_flat, hinge.z_slot_top),
        (-hinge.y_pock_flat, hinge.z_slot_top),
        (-y_ext, z_side),
    ]
    with BuildPart() as bp_gable:
        with BuildSketch(Plane.YZ):
            Polygon(*yz_pock_pts, align=Align.NONE)
        extrude(amount=max(rear_extent, r_pock) + 2.0, both=True)

    return (bp_pock.part & bp_gable.part).solids()[0]


def _build_hinge_anchor(
    hinge: _HingeSpec,
    shell: Solid,
    max_z: float,
    anchor_hw: float = 1.2,
) -> Solid:
    """Build the segment's hinge pin (enclosed) or cross-bar (open_hinge) at X = 0."""
    if hinge.style == "open_hinge":
        half_d = hinge.bar_d / 2.0
        z_mid = 0.5 * (hinge.z_bar_0 + hinge.z_bar_1)
        cham = min(0.38, 0.25 * hinge.bar_d)
        pts = [
            (-half_d + cham, hinge.z_bar_0),
            (half_d - cham, hinge.z_bar_0),
            (half_d, hinge.z_bar_0 + cham),
            (half_d, z_mid),
            (half_d, hinge.z_bar_1 - cham),
            (half_d - cham, hinge.z_bar_1),
            (-half_d + cham, hinge.z_bar_1),
            (-half_d, hinge.z_bar_1 - cham),
            (-half_d, hinge.z_bar_0 + cham),
        ]
        span_y = hinge.slot_hw_0 + anchor_hw
        with BuildPart() as bp:
            with BuildSketch(Plane.XZ):
                Polygon(*pts, align=Align.NONE)
            extrude(amount=span_y, both=True)
        return (bp.part & shell).solids()[0]

    z0 = max(0.25, hinge.floor_h - 0.45)
    z1 = min(hinge.z_slot_top + 0.45, max(z0 + 0.5, max_z))
    return Cylinder(
        hinge.r_pin,
        z1 - z0,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).translate(Vector(0.0, 0.0, z0))


def _dorsal_slant_for_style(style: str) -> float:
    """Return backward dorsal sweep (dX / dZ) above the hinge zone."""
    if style == "spiky":
        return 0.56
    if style in ("overlapping", "viper_scales"):
        return 0.42
    return 0.16


def _build_chevron_mask(
    x_rear_0: float,
    x_front_0: float,
    half_w: float,
    height: float,
    tan_rear: float,
    tan_front: float,
    z_hinge_top: float = 7.5,
    dorsal_slant: float = 0.0,
    z_hinge_top_front: float | None = None,
) -> Solid:
    """Build a V-chevron prism mask, vertical in the hinge zone and shingled above it."""
    y_max = half_w + 4.0
    z_r = z_hinge_top
    z_f = z_hinge_top if z_hinge_top_front is None else z_hinge_top_front

    def _wire_at(z: float, dx_rear: float, dx_front: float) -> Wire:
        pts = [
            Vector(x_rear_0 + y_max * tan_rear + dx_rear, -y_max, z),
            Vector(x_rear_0 + dx_rear, 0.0, z),
            Vector(x_rear_0 + y_max * tan_rear + dx_rear, y_max, z),
            Vector(x_front_0 + y_max * tan_front + dx_front, y_max, z),
            Vector(x_front_0 + dx_front, 0.0, z),
            Vector(x_front_0 + y_max * tan_front + dx_front, -y_max, z),
        ]
        return Wire.make_polygon(pts)

    z_top = max(max(z_r, z_f) + 1.0, height + 4.0)
    if dorsal_slant <= 0.0:
        return Solid.loft([_wire_at(-1.0, 0.0, 0.0), _wire_at(z_top, 0.0, 0.0)], ruled=True)

    raw_zs = sorted([-1.0, min(z_r, z_f), max(z_r, z_f), z_top])
    z_stations: list[float] = [raw_zs[0]]
    for z in raw_zs[1:]:
        if z - z_stations[-1] > 1e-3:
            z_stations.append(z)
    wires = [_wire_at(z, -dorsal_slant * max(0.0, z - z_r), -dorsal_slant * max(0.0, z - z_f)) for z in z_stations]
    return Solid.loft(wires, ruled=True)


def _make_scaled_section_wire(
    x: float,
    hw: float,
    h: float,
    relief: float,
    phase: int,
    style: str,
) -> Wire:
    """Create a cross-section with full-coverage alternating viper scales, spikes, or overlapping rows."""
    z_c = 0.24 * h
    a = hw
    b = max(0.5, h - z_c)
    if style == "spiky":
        eff_relief = relief * 1.85
        power = 2.1
        pitch_deg = 36.0
        step_deg = 9.0
        n_arch = 21
        atten_start = 54.0
        atten_scale = 0.30
    elif style == "overlapping":
        eff_relief = relief * 1.15
        power = 1.45
        pitch_deg = 30.0
        step_deg = 15.0
        n_arch = 13
        atten_start = 55.0
        atten_scale = 0.25
    elif style == "smooth":
        eff_relief = relief
        power = 1.35
        pitch_deg = 36.0
        step_deg = 15.0
        n_arch = 13
        atten_start = 54.0
        atten_scale = 0.30
    else:
        eff_relief = relief
        power = 1.35
        pitch_deg = 36.0
        step_deg = 18.0
        n_arch = 11
        atten_start = 54.0
        atten_scale = 0.30

    half_p = 0.5 * pitch_deg
    pts: list[Vector] = [Vector(x, -0.72 * hw, 0.0)]
    for idx in range(n_arch):
        theta_deg = -90.0 + idx * step_deg
        rad = math.radians(theta_deg)
        sin_t = math.sin(rad)
        cos_t = math.cos(rad)
        y0 = a * sin_t
        z0 = z_c + b * cos_t

        nx_y = sin_t / max(0.5, a)
        nx_z = cos_t / b
        n_len = math.hypot(nx_y, nx_z) or 1.0
        ny = nx_y / n_len
        nz = nx_z / n_len

        if style == "smooth" or eff_relief <= 0.0 or abs(theta_deg) >= 89.9:
            bump = 0.0
        else:
            u = (theta_deg + (half_p if phase == 1 else 0.0)) % pitch_deg
            d = min(u, pitch_deg - u)
            raw = max(0.0, 1.0 - d / half_p) ** power
            flank_atten = 1.0 - atten_scale * max(0.0, (abs(theta_deg) - atten_start) / (90.0 - atten_start))
            bump = raw * flank_atten

        y = y0 + eff_relief * bump * ny
        z = max(0.0, z0 + eff_relief * bump * nz)
        pts.append(Vector(x, y, z))

    pts.append(Vector(x, 0.72 * hw, 0.0))
    return Wire.make_polygon(pts)


def _taper_factors(u: float, w_max: float, h_max: float) -> tuple[float, float]:
    """Return (width_scale, height_scale) at normalized spine position u in [0, 1]."""
    if u < 0.25:
        t = u / 0.25
        w_scale = 0.85 + 0.15 * math.sin(0.5 * math.pi * t)
        h_scale = 0.90 + 0.10 * math.sin(0.5 * math.pi * t)
    else:
        t = (u - 0.25) / 0.75
        w_min = max(0.52, 9.2 / w_max)
        h_min = max(0.64, 7.2 / h_max)
        s = t * t * (3.0 - 2.0 * t)
        w_scale = 1.0 - (1.0 - w_min) * s
        h_scale = 1.0 - (1.0 - h_min) * s
    return w_scale, h_scale


def _build_body_segment(
    seg_index: int,
    pitch: float,
    w_rear: float,
    h_rear: float,
    w_front: float,
    h_front: float,
    rear_hinge: _HingeSpec,
    front_hinge: _HingeSpec,
    segment_gap: float,
    style: str,
    scale_relief: float,
    scale_rows: int,
) -> Solid:
    """Build one articulated body segment with rear pivot at X=0 and front pivot at X=pitch."""
    hw_r = 0.5 * w_rear
    hw_f = 0.5 * w_front
    hw_mid = 0.5 * (hw_r + hw_f)
    h_mid = 0.5 * (h_rear + h_front)

    x_rear_0 = rear_hinge.x_rear_0
    x_front_0 = pitch + front_hinge.x_rear_0 - segment_gap

    tan_rear = math.tan(math.radians(28.0))
    tan_front = math.tan(math.radians(10.0))
    dorsal_slant = _dorsal_slant_for_style(style)
    if style == "spiky":
        eff_relief = scale_relief * 1.85
    elif style == "overlapping":
        eff_relief = scale_relief * 1.15
    elif style == "viper_scales":
        eff_relief = scale_relief
    else:
        eff_relief = 0.0

    x_loft_0 = x_rear_0 - dorsal_slant * (h_mid + eff_relief) - 1.5
    x_loft_2 = x_front_0 + hw_f * tan_front + 1.2
    x_loft_1 = 0.50 * (x_loft_0 + x_loft_2)
    z_hinge_top = max(rear_hinge.z_slot_top, front_hinge.z_slot_top) + 0.3
    h_front_base = max(0.87 * h_front, rear_hinge.z_slot_top + 0.85)

    if style == "overlapping":
        dorsal_shift = 0.50 * dorsal_slant * max(0.0, h_mid - z_hinge_top)
        x_back = x_rear_0 - dorsal_shift
        x_front = x_front_0 - 0.30 * dorsal_shift
        vis_span = max(3.0, x_front - x_back)
        row_step = vis_span / scale_rows
        base_phase = (seg_index * scale_rows) % 2

        def _dims_at(x: float) -> tuple[float, float]:
            t = _clamp((x - x_loft_0) / max(1.0, x_loft_2 - x_loft_0), 0.0, 1.0)
            if t < 0.5:
                s = t / 0.5
                return (
                    (0.98 * hw_r) + s * (1.01 * hw_mid - 0.98 * hw_r),
                    (0.99 * h_rear) + s * (1.01 * h_mid - 0.99 * h_rear),
                )
            s = (t - 0.5) / 0.5
            return (
                (1.01 * hw_mid) + s * (0.87 * hw_f - 1.01 * hw_mid),
                (1.01 * h_mid) + s * (h_front_base - 1.01 * h_mid),
            )

        wires: list[Wire] = [
            _make_scaled_section_wire(x_loft_0, 0.98 * hw_r, 0.99 * h_rear, 1.10 * scale_relief, base_phase, style)
        ]
        prev_x = x_loft_0
        for r in range(1, scale_rows):
            ph = (base_phase + r) % 2
            x_b = x_back + r * row_step
            x_val = max(prev_x + 0.15, min(x_loft_2 - 0.45, x_b - 0.16 * row_step))
            x_pk = max(x_val + 0.15, min(x_loft_2 - 0.25, x_b + 0.12 * row_step))
            if x_pk > x_val + 0.08:
                hw_v, h_v = _dims_at(x_val)
                hw_p, h_p = _dims_at(x_pk)
                wires.append(_make_scaled_section_wire(x_val, hw_v, h_v, 0.0, ph, style))
                wires.append(_make_scaled_section_wire(x_pk, hw_p, h_p, 1.00 * scale_relief, ph, style))
                prev_x = x_pk

        last_ph = (base_phase + scale_rows - 1) % 2
        wires.append(_make_scaled_section_wire(x_loft_2, 0.87 * hw_f, h_front_base, 0.0, last_ph, style))
        unslotted = Solid.loft(wires, ruled=True)
    else:
        phase = seg_index % 2
        ruled = style != "smooth"
        unslotted = Solid.loft(
            [
                _make_scaled_section_wire(x_loft_0, 0.98 * hw_r, 0.99 * h_rear, scale_relief, phase, style),
                _make_scaled_section_wire(x_loft_1, 1.01 * hw_mid, 1.01 * h_mid, 0.45 * scale_relief, phase, style),
                _make_scaled_section_wire(x_loft_2, 0.87 * hw_f, h_front_base, 0.0, phase, style),
            ],
            ruled=ruled,
        )

    chevron_mask = _build_chevron_mask(
        x_rear_0=x_rear_0,
        x_front_0=x_front_0,
        half_w=max(hw_r, hw_f) + eff_relief + 2.0,
        height=max(h_rear, h_front) + eff_relief + 1.0,
        tan_rear=tan_rear,
        tan_front=tan_front,
        z_hinge_top=rear_hinge.z_slot_top + 0.3,
        dorsal_slant=dorsal_slant,
        z_hinge_top_front=front_hinge.z_slot_top + 0.3,
    )

    shell = (unslotted & chevron_mask).solids()[0]

    hw_margin = 0.85 if rear_hinge.style == "enclosed" else 1.15
    slot_max_hw = max(rear_hinge.slot_hw_0 + 0.15, hw_r - hw_margin)
    slot_cutter = _build_rear_slot_cutter(rear_hinge, slot_max_hw, abs(x_rear_0) + 1.0)
    slotted = shell - slot_cutter

    anchor_hw = min(1.3, max(0.85, hw_r - rear_hinge.slot_hw_0 - 0.25))
    hinge_anchor = _build_hinge_anchor(rear_hinge, shell, max_z=0.99 * h_rear - 0.45, anchor_hw=anchor_hw)
    embed_rear = max(rear_hinge.slot_front_x + 0.35 - pitch, x_front_0 - pitch - 0.8)
    front_loop = _build_loop(front_hinge, embed_rear_x=embed_rear).translate(Vector(pitch, 0.0, 0.0))

    return slotted.fuse(hinge_anchor, front_loop).solids()[0]


def _fillet_half_planform(
    pts: list[tuple[float, float]],
    radii: list[float],
    arc_steps: int = 6,
) -> list[tuple[float, float]]:
    """Fillet interior corners of a 2D half-planform polyline with circular arcs."""
    n = len(pts)
    if n < 3:
        return list(pts)

    edges: list[tuple[float, float, float]] = []
    for i in range(n - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        d = math.hypot(dx, dy)
        if d > 1e-6:
            edges.append((dx / d, dy / d, d))
        else:
            edges.append((1.0, 0.0, 0.0))

    alphas = [0.0] * n
    pullbacks = [0.0] * n
    for i in range(1, n - 1):
        u_in = (edges[i - 1][0], edges[i - 1][1])
        u_out = (edges[i][0], edges[i][1])
        dot = _clamp(-(u_in[0] * u_out[0] + u_in[1] * u_out[1]), -0.9995, 0.9995)
        alpha = 0.5 * math.acos(dot)
        alphas[i] = alpha
        if radii[i] > 1e-3 and abs(alpha - 0.5 * math.pi) > 1e-3 and math.tan(alpha) > 1e-3:
            pullbacks[i] = radii[i] / math.tan(alpha)

    # Clamp pullbacks against adjacent edge lengths
    if n >= 3:
        pullbacks[1] = min(pullbacks[1], 0.92 * edges[0][2])
        pullbacks[n - 2] = min(pullbacks[n - 2], 0.96 * edges[n - 2][2])
    for i in range(1, n - 2):
        d_edge = edges[i][2]
        total_t = pullbacks[i] + pullbacks[i + 1]
        if total_t > 0.96 * d_edge and total_t > 1e-6:
            scale = (0.96 * d_edge) / total_t
            pullbacks[i] *= scale
            pullbacks[i + 1] *= scale

    out: list[tuple[float, float]] = [pts[0]]
    for i in range(1, n - 1):
        t_i = pullbacks[i]
        alpha = alphas[i]
        if t_i <= 1e-3 or math.sin(alpha) <= 1e-3:
            out.append(pts[i])
            continue
        r_eff = t_i * math.tan(alpha)
        u_in = (edges[i - 1][0], edges[i - 1][1])
        u_out = (edges[i][0], edges[i][1])
        t_in = (pts[i][0] - t_i * u_in[0], pts[i][1] - t_i * u_in[1])
        t_out = (pts[i][0] + t_i * u_out[0], pts[i][1] + t_i * u_out[1])

        bx = -u_in[0] + u_out[0]
        by = -u_in[1] + u_out[1]
        bl = math.hypot(bx, by)
        if bl <= 1e-6:
            out.append(pts[i])
            continue
        bx /= bl
        by /= bl
        dist_c = r_eff / math.sin(alpha)
        cx = pts[i][0] + dist_c * bx
        cy = pts[i][1] + dist_c * by

        a0 = math.atan2(t_in[1] - cy, t_in[0] - cx)
        a1 = math.atan2(t_out[1] - cy, t_out[0] - cx)
        da = (a1 - a0 + math.pi) % (2.0 * math.pi) - math.pi
        for s in range(arc_steps + 1):
            ang = a0 + da * (s / arc_steps)
            out.append((cx + r_eff * math.cos(ang), cy + r_eff * math.sin(ang)))
    out.append(pts[-1])

    # Enforce strictly increasing X (except final cap) while preserving nose tip
    cleaned: list[tuple[float, float]] = [out[0]]
    for pt in out[1:-1]:
        if pt[0] > cleaned[-1][0] + 0.08:
            cleaned.append(pt)
    if out[-1][0] > cleaned[-1][0] + 0.08:
        cleaned.append(out[-1])
    else:
        cleaned[-1] = (max(cleaned[-1][0] + 0.08, out[-1][0]), out[-1][1])
    return cleaned


def _compute_head_planform(
    w_max: float,
    w_neck: float,
    head_params: HeadParams,
) -> dict[str, object]:
    """Compute filleted 2D half-planform curve and key X anchors for the snake head."""
    if head_params.shape == "arrowhead":
        base_len = max(17.0, 1.22 * w_max) * head_params.length_scale
        jowl_mult, brow_w, brow_h, h_jowl_mult = 1.50, 0.78, 0.88, 1.00
    elif head_params.shape == "viper":
        base_len = max(17.0, 1.18 * w_max) * head_params.length_scale
        jowl_mult, brow_w, brow_h, h_jowl_mult = 1.32, 0.70, 0.84, 1.04
    else:
        base_len = max(16.0, 1.12 * w_max) * head_params.length_scale
        jowl_mult, brow_w, brow_h, h_jowl_mult = 1.14, 0.62, 0.78, 1.04

    hw_neck = 0.5 * w_neck
    hw_jowl = max(1.02 * hw_neck, hw_neck * jowl_mult * head_params.width_scale)
    x_neck = max(1.5, 0.08 * base_len)
    x_cheek_0 = x_neck + max(2.2, 0.16 * base_len)
    cheek_len = head_params.cheek_length * head_params.length_scale
    x_cheek_1 = x_cheek_0 + cheek_len
    x_eye = x_cheek_1 + max(3.0, 0.20 * base_len)
    snout_len = max(3.2, 0.40 * base_len * head_params.snout_length)
    x_tip = x_eye + snout_len

    hw_nose = min(0.96 * hw_jowl, max(2.4, (0.62 - 0.34 * head_params.snout_taper) * hw_jowl))

    if cheek_len > 0.15:
        pts = [
            (x_neck, 0.92 * hw_neck),
            (x_cheek_0, hw_jowl),
            (x_cheek_1, hw_jowl),
            (x_tip, hw_nose),
            (x_tip, 0.0),
        ]
        radii = [0.0, head_params.cheek_radius, head_params.cheek_radius, head_params.nose_tip_radius, 0.0]
    else:
        pts = [
            (x_neck, 0.92 * hw_neck),
            (x_cheek_0, hw_jowl),
            (x_tip, hw_nose),
            (x_tip, 0.0),
        ]
        radii = [0.0, head_params.cheek_radius, head_params.nose_tip_radius, 0.0]

    curve = _fillet_half_planform(pts, radii, arc_steps=4)
    min_tip_hw = max(0.9, 0.09 * hw_jowl)
    x_nose_arc_start = max(x_eye + 0.4, curve[-min(5, len(curve))][0])

    def _hw_at(x: float) -> float:
        if x <= curve[0][0]:
            return curve[0][1]
        if x >= curve[-1][0]:
            return max(min_tip_hw, curve[-1][1])
        for idx in range(len(curve) - 1):
            x0, y0 = curve[idx]
            x1, y1 = curve[idx + 1]
            if x0 <= x <= x1:
                t = (x - x0) / max(1e-6, x1 - x0)
                return max(min_tip_hw, y0 + t * (y1 - y0))
        return min_tip_hw

    return {
        "brow_w": brow_w,
        "brow_h": brow_h,
        "h_jowl_mult": h_jowl_mult,
        "hw_neck": hw_neck,
        "hw_jowl": hw_jowl,
        "x_neck": x_neck,
        "x_cheek_0": x_cheek_0,
        "x_cheek_1": x_cheek_1,
        "x_eye": x_eye,
        "x_tip": x_tip,
        "x_nose_arc_start": x_nose_arc_start,
        "curve": curve,
        "hw_at": _hw_at,
    }


def _build_head(
    w_max: float,
    w_neck: float,
    h_neck: float,
    neck_hinge: _HingeSpec,
    head_params: HeadParams,
    style: str,
    scale_relief: float,
) -> Solid:
    """Build a stout, organic venomous snake head with rear pivot at X = 0 and snout along +X."""
    plan = _compute_head_planform(w_max, w_neck, head_params)
    brow_w = float(plan["brow_w"])  # type: ignore[arg-type]
    brow_h = float(plan["brow_h"])  # type: ignore[arg-type]
    h_jowl_mult = float(plan["h_jowl_mult"])  # type: ignore[arg-type]
    hw_neck = float(plan["hw_neck"])  # type: ignore[arg-type]
    hw_jowl = float(plan["hw_jowl"])  # type: ignore[arg-type]
    x_neck = float(plan["x_neck"])  # type: ignore[arg-type]
    x_cheek_0 = float(plan["x_cheek_0"])  # type: ignore[arg-type]
    x_cheek_1 = float(plan["x_cheek_1"])  # type: ignore[arg-type]
    x_eye = float(plan["x_eye"])  # type: ignore[arg-type]
    head_len = float(plan["x_tip"])  # type: ignore[arg-type]
    x_nose_arc_start = float(plan["x_nose_arc_start"])  # type: ignore[arg-type]
    curve: list[tuple[float, float]] = plan["curve"]  # type: ignore[assignment]
    hw_at = plan["hw_at"]  # type: ignore[assignment]

    x_rear_0 = neck_hinge.x_rear_0
    tan_rear = math.tan(math.radians(28.0))
    h_neck_safe = max(h_neck * head_params.height_scale, neck_hinge.z_slot_top + 1.0)
    h_head = max(5.8, h_neck * head_params.height_scale)
    h_jowl = h_jowl_mult * h_head
    h_eye = 0.94 * h_head
    h_snout = 0.82 * h_head
    h_tip = max(2.4, 0.30 * h_head)

    def _h_at(x: float) -> float:
        if x <= x_neck:
            return 0.97 * h_neck_safe
        if x <= x_cheek_0:
            t = (x - x_neck) / max(1e-6, x_cheek_0 - x_neck)
            return 0.97 * h_neck_safe + t * (h_jowl - 0.97 * h_neck_safe)
        if x <= x_cheek_1:
            t = (x - x_cheek_0) / max(1e-6, x_cheek_1 - x_cheek_0)
            return h_jowl + t * (h_head - h_jowl)
        if x <= x_eye:
            t = (x - x_cheek_1) / max(1e-6, x_eye - x_cheek_1)
            return h_head + t * (h_eye - h_head)
        if x <= x_nose_arc_start:
            t = (x - x_eye) / max(1e-6, x_nose_arc_start - x_eye)
            return h_eye + t * (h_snout - h_eye)
        t = _clamp((x - x_nose_arc_start) / max(1e-6, head_len - x_nose_arc_start), 0.0, 1.0)
        return h_tip + (h_snout - h_tip) * math.sqrt(max(0.0, 1.0 - t * t))

    head_relief = (
        scale_relief * head_params.scale_blend * 0.65 if (style != "smooth" and head_params.scale_blend > 0.0) else 0.0
    )
    head_pitch = 30.0 if style == "overlapping" else 36.0

    # Assemble station X coordinates from filleted planform + key anchors + rear scale blend
    anchor_xs = {x_rear_0 - 0.6, x_neck, x_eye, head_len}
    raw_xs: list[float] = [x_rear_0 - 0.6, x_neck, x_eye, head_len]
    raw_xs.extend(pt[0] for pt in curve)

    blend_end = x_cheek_1 + 0.15 * (x_eye - x_cheek_1)
    blend_rows: list[tuple[float, float, int]] = []
    if head_relief > 0.0:
        b_span = max(2.0, blend_end - x_neck)
        blend_rows = [
            (x_rear_0 - 0.6, 1.0 * head_relief, 1),
            (x_neck, 0.9 * head_relief, 1),
            (x_neck + 0.30 * b_span, 0.0, 0),
            (x_neck + 0.42 * b_span, 0.85 * head_relief, 0),
            (x_neck + 0.72 * b_span, 0.0, 1),
            (x_neck + 0.84 * b_span, 0.45 * head_relief, 1),
            (blend_end, 0.0, 0),
        ]
        for bx, _, _ in blend_rows:
            raw_xs.append(bx)
            anchor_xs.add(bx)

    raw_xs.sort()
    station_xs: list[float] = [raw_xs[0]]
    for x in raw_xs[1:]:
        is_anchor = any(abs(x - ax) < 1e-6 for ax in anchor_xs)
        if x - station_xs[-1] >= 0.22:
            station_xs.append(x)
        elif is_anchor and len(station_xs) >= 2 and x - station_xs[-2] >= 0.22:
            station_xs[-1] = x

    def _blend_at(x: float) -> tuple[float, int]:
        if head_relief <= 0.0 or x >= blend_end:
            return 0.0, 0
        if x <= blend_rows[0][0]:
            return blend_rows[0][1], blend_rows[0][2]
        for idx in range(len(blend_rows) - 1):
            x0, r0, p0 = blend_rows[idx]
            x1, r1, p1 = blend_rows[idx + 1]
            if x0 <= x <= x1:
                t = (x - x0) / max(1e-6, x1 - x0)
                return r0 + t * (r1 - r0), p1 if t > 0.5 else p0
        return 0.0, 0

    sections = [
        _make_head_section_wire(
            x,
            0.98 * hw_neck if x < x_neck else hw_at(x),
            _h_at(x),
            brow_w,
            brow_h,
            _blend_at(x)[0],
            _blend_at(x)[1],
            head_pitch,
            detailed=True,
        )
        for x in station_xs
    ]
    unslotted = Solid.loft(sections, ruled=True)

    # Dedicated rear V-chevron cut capped outside the neck so wide jowls are never clipped,
    # vertical in the hinge zone and shingled above z_hinge_top to match Segment 01.
    dorsal_slant = _dorsal_slant_for_style(style)
    z_hinge_top = neck_hinge.z_slot_top + 0.3
    z_top = max(z_hinge_top + 1.0, max(h_neck_safe, h_head) + scale_relief + 6.0)
    y_cap = hw_neck + 1.5
    x_cap = x_rear_0 + y_cap * tan_rear
    y_outer = hw_jowl + 5.0

    def _head_mask_wire(z: float, dx: float) -> Wire:
        pts = [
            Vector(x_cap + dx, -y_outer, z),
            Vector(x_cap + dx, -y_cap, z),
            Vector(x_rear_0 + dx, 0.0, z),
            Vector(x_cap + dx, y_cap, z),
            Vector(x_cap + dx, y_outer, z),
            Vector(head_len + 4.0, y_outer, z),
            Vector(head_len + 4.0, -y_outer, z),
        ]
        return Wire.make_polygon(pts)

    dx_top = -dorsal_slant * (z_top - z_hinge_top)
    rear_chevron_mask = Solid.loft(
        [_head_mask_wire(-1.0, 0.0), _head_mask_wire(z_hinge_top, 0.0), _head_mask_wire(z_top, dx_top)],
        ruled=True,
    )

    head_shell = (unslotted & rear_chevron_mask).solids()[0]

    # Forward brow-tucked eye sockets + inset domed eyeballs aligned with eye station
    hw_eye = hw_at(x_eye)
    h_eye_actual = _h_at(x_eye)
    r_socket = _clamp(0.155 * hw_jowl * head_params.eye_size, 1.4, min(3.4, 0.38 * h_eye_actual))
    r_eye = max(1.0, r_socket - 0.32)
    eye_x = x_eye
    eye_y = 0.82 * hw_eye
    eye_z = 0.66 * h_eye_actual

    sockets = [Sphere(r_socket).translate(Vector(eye_x, sign * eye_y, eye_z)) for sign in (-1.0, 1.0)]
    eyeballs = [
        Sphere(r_eye).translate(Vector(eye_x + 0.10, sign * (eye_y - 0.15), eye_z + 0.04)) for sign in (-1.0, 1.0)
    ]

    hw_margin = 0.90 if neck_hinge.style == "enclosed" else 1.20
    slot_max_hw = max(neck_hinge.slot_hw_0 + 0.2, hw_neck - hw_margin)
    slot_cutter = _build_rear_slot_cutter(neck_hinge, slot_max_hw, abs(x_rear_0) + 1.0)
    slotted = head_shell.cut(*sockets, slot_cutter)
    hinge_anchor = _build_hinge_anchor(neck_hinge, head_shell, max_z=0.97 * h_neck_safe - 0.40, anchor_hw=1.4)

    return slotted.fuse(*eyeballs, hinge_anchor).solids()[0]


def _build_rattle_bead(
    pitch: float,
    w_rear: float,
    h_rear: float,
    w_front: float,
    h_front: float,
    rear_hinge: _HingeSpec,
    front_hinge: _HingeSpec,
    segment_gap: float,
    front_dorsal_slant: float = 0.0,
) -> Solid:
    """Build one individually articulated plump rattlesnake rattle bead with rear pivot X=0, front X=pitch."""
    hw_r = 0.5 * w_rear
    hw_f = 0.5 * w_front
    hw_mid = 0.5 * (hw_r + hw_f)
    h_mid = 0.5 * (h_rear + h_front)

    x_rear_0 = rear_hinge.x_rear_0
    x_front_0 = pitch + front_hinge.x_rear_0 - segment_gap
    tan_rear = math.tan(math.radians(28.0))
    tan_front = math.tan(math.radians(8.0))

    x_loft_0 = x_rear_0 - 0.5
    x_loft_4 = x_front_0 + hw_f * tan_front + 0.6
    span = x_loft_4 - x_loft_0
    unslotted = Solid.loft(
        [
            _make_rattle_section_wire(x_loft_0, 0.88 * hw_r, 0.95 * h_rear),
            _make_rattle_section_wire(x_loft_0 + 0.24 * span, 1.03 * hw_mid, 1.02 * h_mid),
            _make_rattle_section_wire(x_loft_0 + 0.50 * span, 1.08 * hw_mid, 1.06 * h_mid),
            _make_rattle_section_wire(x_loft_0 + 0.76 * span, 1.00 * hw_mid, 1.00 * h_mid),
            _make_rattle_section_wire(x_loft_4, 0.84 * hw_f, 0.94 * h_front),
        ],
        ruled=False,
    )

    z_hinge_top = front_hinge.z_slot_top + 0.3
    y_max = max(hw_r, hw_f) + 4.0
    z_top = max(max(rear_hinge.z_slot_top, front_hinge.z_slot_top) + 1.3, max(h_rear, h_front) + 4.0)

    def _rattle_mask_wire(z: float, dx_front: float) -> Wire:
        pts = [
            Vector(x_rear_0 + y_max * tan_rear, -y_max, z),
            Vector(x_rear_0, 0.0, z),
            Vector(x_rear_0 + y_max * tan_rear, y_max, z),
            Vector(x_front_0 + y_max * tan_front + dx_front, y_max, z),
            Vector(x_front_0 + dx_front, 0.0, z),
            Vector(x_front_0 + y_max * tan_front + dx_front, -y_max, z),
        ]
        return Wire.make_polygon(pts)

    if front_dorsal_slant > 0.0:
        dx_f = -front_dorsal_slant * (z_top - z_hinge_top)
        chevron_mask = Solid.loft(
            [_rattle_mask_wire(-1.0, 0.0), _rattle_mask_wire(z_hinge_top, 0.0), _rattle_mask_wire(z_top, dx_f)],
            ruled=True,
        )
    else:
        chevron_mask = Solid.loft(
            [_rattle_mask_wire(-1.0, 0.0), _rattle_mask_wire(z_top, 0.0)],
            ruled=True,
        )
    shell = (unslotted & chevron_mask).solids()[0]

    hw_margin = 0.75 if rear_hinge.style == "enclosed" else 0.85
    slot_max_hw = max(rear_hinge.slot_hw_0 + 0.12, hw_r - hw_margin)
    slot_cutter = _build_rear_slot_cutter(rear_hinge, slot_max_hw, abs(x_rear_0) + 1.0)
    slotted = shell - slot_cutter

    anchor_hw = min(1.1, max(0.75, hw_r - rear_hinge.slot_hw_0 - 0.20))
    hinge_anchor = _build_hinge_anchor(rear_hinge, shell, max_z=0.96 * h_rear - 0.35, anchor_hw=anchor_hw)
    embed_rear = max(rear_hinge.slot_front_x + 0.35 - pitch, x_front_0 - pitch - 0.8)
    front_loop = _build_loop(front_hinge, embed_rear_x=embed_rear).translate(Vector(pitch, 0.0, 0.0))

    return slotted.fuse(hinge_anchor, front_loop).solids()[0]


def _build_rattle_tip(
    w_root: float,
    h_root: float,
    tip_len: float,
    front_hinge: _HingeSpec,
    segment_gap: float,
) -> Solid:
    """Build the final terminal rattlesnake rattle button with front pivot at X=0."""
    hw = 0.5 * w_root
    x_front_0 = front_hinge.x_rear_0 - segment_gap
    tan_front = math.tan(math.radians(8.0))
    z_hinge_top = front_hinge.z_slot_top + 0.3

    x_tip = x_front_0 - tip_len
    bead = Solid.loft(
        [
            _make_rattle_section_wire(x_tip, max(1.1, 0.38 * hw), max(1.8, 0.44 * h_root)),
            _make_rattle_section_wire(x_front_0 - 0.45 * tip_len, 0.96 * hw, 0.98 * h_root),
            _make_rattle_section_wire(x_front_0 + hw * tan_front + 0.5, 0.84 * hw, 0.88 * h_root),
        ],
        ruled=False,
    )
    front_mask = _build_chevron_mask(
        x_rear_0=x_tip - 2.0,
        x_front_0=x_front_0,
        half_w=hw + 2.0,
        height=h_root + 2.0,
        tan_rear=0.0,
        tan_front=tan_front,
        z_hinge_top=z_hinge_top,
        dorsal_slant=0.0,
    )
    tail_body = (bead & front_mask).solids()[0]
    front_loop = _build_loop(front_hinge, embed_rear_x=x_front_0 - min(1.6, 0.35 * tip_len))
    return (tail_body + front_loop).solids()[0]


def _build_tapered_tail_tip(
    tail_phase: int,
    w_root: float,
    h_root: float,
    tail_len: float,
    front_hinge: _HingeSpec,
    segment_gap: float,
    style: str,
    scale_relief: float,
    scale_rows: int,
) -> Solid:
    """Build the final tapered tail tip with front pivot at X=0."""
    hw = 0.5 * w_root
    x_front_0 = front_hinge.x_rear_0 - segment_gap
    tan_front = math.tan(math.radians(10.0))
    dorsal_slant = _dorsal_slant_for_style(style)
    z_hinge_top = front_hinge.z_slot_top + 0.3
    if style == "spiky":
        eff_relief = scale_relief * 1.85
    elif style == "overlapping":
        eff_relief = scale_relief * 1.15
    elif style == "viper_scales":
        eff_relief = scale_relief
    else:
        eff_relief = 0.0

    x_tip = x_front_0 - tail_len
    tip_hw = max(1.15, 0.24 * hw)
    tip_h = max(1.8, 0.34 * h_root)
    if style == "overlapping":
        n_tail_rows = max(2, scale_rows)
        x_start = x_front_0 + hw * tan_front + 0.8
        tail_wires: list[Wire] = [_make_scaled_section_wire(x_tip, tip_hw, tip_h, 0.0, tail_phase, style)]
        for r in range(1, n_tail_rows):
            u_r = r / n_tail_rows
            ph = (tail_phase + r) % 2
            x_b = x_tip + u_r * (x_front_0 - x_tip)
            hw_r = tip_hw + u_r * (0.88 * hw - tip_hw)
            h_r = tip_h + u_r * (0.88 * h_root - tip_h)
            rel_r = 0.80 * scale_relief * math.sin(math.pi * u_r)
            x_val = max(x_tip + 0.4, x_b - 0.14 * (x_front_0 - x_tip) / n_tail_rows)
            x_pk = min(x_front_0 - 0.2, x_b + 0.10 * (x_front_0 - x_tip) / n_tail_rows)
            if x_pk > x_val + 0.08:
                tail_wires.append(_make_scaled_section_wire(x_val, hw_r, h_r, 0.0, ph, style))
                tail_wires.append(_make_scaled_section_wire(x_pk, hw_r, h_r, rel_r, ph, style))
        tail_wires.append(_make_scaled_section_wire(x_start, 0.88 * hw, 0.88 * h_root, 0.0, tail_phase, style))
        loft_body = Solid.loft(tail_wires, ruled=True)
    else:
        loft_body = Solid.loft(
            [
                _make_scaled_section_wire(x_tip, tip_hw, tip_h, 0.0, tail_phase, style),
                _make_scaled_section_wire(
                    x_front_0 - 0.45 * tail_len,
                    0.66 * hw,
                    0.72 * h_root,
                    0.75 * scale_relief,
                    tail_phase,
                    style,
                ),
                _make_scaled_section_wire(
                    x_front_0 + hw * tan_front + 0.8,
                    0.88 * hw,
                    0.88 * h_root,
                    0.0,
                    tail_phase,
                    style,
                ),
            ],
            ruled=style != "smooth",
        )
    front_mask = _build_chevron_mask(
        x_rear_0=x_tip - 2.0,
        x_front_0=x_front_0,
        half_w=hw + eff_relief + 2.0,
        height=h_root + eff_relief + 2.0,
        tan_rear=0.0,
        tan_front=tan_front,
        z_hinge_top=z_hinge_top,
        dorsal_slant=dorsal_slant,
    )
    tail_body = (loft_body & front_mask).solids()[0]
    front_loop = _build_loop(front_hinge, embed_rear_x=x_front_0 - min(1.6, 0.35 * tail_len))
    return (tail_body + front_loop).solids()[0]


def _max_safe_yaw_deg(w_max: float, clearance: float, segment_gap: float) -> float:
    """Compute maximum joint yaw angle that guarantees non-overlapping flanks."""
    tan_rear = math.tan(math.radians(28.0))
    tan_front = math.tan(math.radians(10.0))
    hw = 0.5 * w_max
    # At outer flank y = hw, gap along X when straight is segment_gap + hw * (tan_rear - tan_front)
    extra_gap = segment_gap + hw * (tan_rear - tan_front) - clearance
    sin_lim = _clamp(extra_gap / max(1.0, hw), 0.15, 0.38)
    return min(20.5, math.degrees(math.asin(sin_lim)))


def _compute_spine_chain(
    pitches: list[float],
    layout: str,
    curve_amplitude: float,
    max_yaw_deg: float,
    w_max: float,
) -> tuple[list[Vector], list[float]]:
    """Return pivot positions P_0..P_N and segment headings (deg) for head, N body segments, and tail.

    Head sits at P_0 pointing along +X (heading 0 deg). Body segment k has rear pivot at P_{k+1}
    and front pivot at P_k. Tail has front pivot at P_N.
    """
    n_seg = len(pitches)
    pivots: list[Vector] = [Vector(0.0, 0.0, 0.0)]
    seg_headings: list[float] = []

    if layout == "coiled":
        # Archimedean spiral from outer head inward, stepping exact chord lengths pitches[k]
        radial_pitch = w_max + 3.6
        b = radial_pitch / (2.0 * math.pi)
        total_body = sum(pitches)
        min_r = max(24.0, 1.4 * w_max)
        theta_min = min_r / b
        theta_start = math.sqrt(2.0 * total_body / max(0.5, b) + theta_min**2)
        theta = theta_start

        def _spiral_pt(th: float) -> Vector:
            r = b * th
            return Vector(r * math.cos(th), r * math.sin(th), 0.0)

        p0 = _spiral_pt(theta)
        pts = [p0]
        for pitch in pitches:
            lo = max(0.2, theta - 1.4)
            hi = theta
            for _ in range(36):
                mid = 0.5 * (lo + hi)
                if (_spiral_pt(mid) - pts[-1]).length > pitch:
                    lo = mid
                else:
                    hi = mid
            theta = 0.5 * (lo + hi)
            pts.append(_spiral_pt(theta))

        # Translate and rotate so P_0 is at origin and first body segment points along -X
        v0 = pts[0] - pts[1]
        rot0 = -math.degrees(math.atan2(v0.Y, v0.X))
        pivots = [(pt - pts[0]).rotate(Axis.Z, rot0) for pt in pts]
        for k in range(n_seg):
            dv = pivots[k] - pivots[k + 1]
            seg_headings.append(math.degrees(math.atan2(dv.Y, dv.X)))
        return pivots, seg_headings

    heading = 0.0
    for k, pitch in enumerate(pitches):
        if layout == "straight":
            delta = 0.0
        else:
            amp = min(curve_amplitude, max_yaw_deg)
            delta = amp * math.sin(2.0 * math.pi * (k + 0.5) / n_seg)
        heading += delta
        seg_headings.append(heading)
        rad = math.radians(heading)
        prev = pivots[-1]
        pivots.append(Vector(prev.X - pitch * math.cos(rad), prev.Y - pitch * math.sin(rad), 0.0))

    return pivots, seg_headings


def create_articulated_snake(params: ArticulatedSnakeParams) -> Compound:
    """Build the full print-in-place articulated snake Compound aligned to Z = 0."""
    w_max = params.body.width
    h_max = params.body.height
    joint_style = params.joints.style
    clearance = params.joints.clearance
    segment_gap = params.joints.segment_gap

    head_plan_est = _compute_head_planform(w_max, 0.85 * w_max, params.head)
    head_len = float(head_plan_est["x_tip"])  # type: ignore[arg-type]

    ts = params.scales.tail_scale
    w_tail_min, h_tail_min = _min_tail_dims_for_clearance(clearance, joint_style)
    if params.scales.tail_style == "rattle":
        n_tail_links = max(1, params.scales.rattle_beads - 1)
        tip_len = max(4.2, max(5.5, 0.62 * w_tail_min) * ts)
        tail_link_target = max(6.2, 0.42 * w_max) * ts
        tail_budget = n_tail_links * tail_link_target + tip_len
    else:
        n_tail_links = max(0, params.scales.tail_segments - 1)
        base_tip = max(7.5, 0.52 * w_max) if n_tail_links > 0 else max(16.0, 1.15 * w_max)
        tip_len = max(4.8, base_tip * ts)
        tail_link_target = max(6.4, 0.44 * w_max) * ts
        tail_budget = n_tail_links * tail_link_target + tip_len

    body_budget = max(44.0, params.body.total_length - head_len - tail_budget)
    if params.body.segment_count is None:
        target_pitch = max(8.8, 0.50 * w_max)
        n_body = max(6, round(body_budget / target_pitch))
    else:
        n_body = params.body.segment_count

    # Compute unified per-pivot dimensions and hinges (P_0..P_{n_body + n_tail_links})
    rear_blend = min(1.0, 0.72 + 0.28 * ts)
    pivot_dims: list[tuple[float, float]] = []
    hinges: list[_HingeSpec] = []
    for i in range(n_body + 1):
        u = i / n_body
        ws, hs = _taper_factors(u, w_max, h_max)
        tail_fade = 1.0 - (1.0 - rear_blend) * (u**3)
        wi = max(w_tail_min, w_max * ws * tail_fade)
        hi = max(h_tail_min, h_max * hs * tail_fade)
        pivot_dims.append((wi, hi))
        hinges.append(_make_hinge_spec(wi, hi, clearance, compact=(wi < 11.0 or hi < 8.2), style=joint_style))

    w_body_end, h_body_end = pivot_dims[-1]
    if params.scales.tail_style == "rattle":
        w_tail_end = max(w_tail_min, 0.36 * w_max * ts)
        h_tail_end = max(h_tail_min, 0.46 * h_max * ts)
    else:
        w_tail_end = max(w_tail_min, 0.32 * w_max * ts)
        h_tail_end = max(h_tail_min, 0.44 * h_max * ts)

    for j in range(1, n_tail_links + 1):
        t = j / max(1, n_tail_links)
        wi = w_body_end + t * (w_tail_end - w_body_end)
        hi = h_body_end + t * (h_tail_end - h_body_end)
        pivot_dims.append((wi, hi))
        hinges.append(_make_hinge_spec(wi, hi, clearance, compact=True, style=joint_style))

    # Minimum safe pitch per link so rear slot and front face leave >= 0.95 mm solid core
    raw_weights = [0.5 * (pivot_dims[k][0] + pivot_dims[k + 1][0]) for k in range(n_body)]
    weight_sum = sum(raw_weights)
    pitches: list[float] = []
    for k in range(n_body):
        h_rear = hinges[k + 1]
        h_front = hinges[k]
        l_min = h_rear.slot_front_x - (h_front.x_rear_0 - segment_gap) + 1.2
        p_k = body_budget * (raw_weights[k] / weight_sum)
        pitches.append(max(l_min, p_k))

    for j in range(n_tail_links):
        k = n_body + j
        h_rear = hinges[k + 1]
        h_front = hinges[k]
        l_min = h_rear.slot_front_x - (h_front.x_rear_0 - segment_gap) + 0.95
        t_mid = (j + 0.5) / max(1, n_tail_links)
        p_tail = tail_link_target * (1.0 - 0.18 * t_mid)
        pitches.append(max(l_min, p_tail))

    w_head_jowl = 2.0 * float(head_plan_est["hw_jowl"])  # type: ignore[arg-type]
    eff_mult = 1.85 if params.scales.style == "spiky" else (1.15 if params.scales.style == "overlapping" else 1.0)
    flank_extra = params.scales.scale_relief * eff_mult * 0.75 if params.scales.style != "smooth" else 0.0
    eff_w = w_max + 2.0 * flank_extra
    coil_w = max(eff_w, w_head_jowl)
    max_yaw = _max_safe_yaw_deg(eff_w, clearance, segment_gap)
    pivots, seg_headings = _compute_spine_chain(
        pitches=pitches,
        layout=params.body.layout,
        curve_amplitude=params.body.curve_amplitude,
        max_yaw_deg=max_yaw,
        w_max=coil_w,
    )

    solids: list[Solid] = []
    head_color = Color(0.33, 0.63, 0.89)
    seg_color_even = Color(0.39, 0.68, 0.91)
    seg_color_odd = Color(0.28, 0.56, 0.83)
    rattle_color_even = Color(0.88, 0.76, 0.33)
    rattle_color_odd = Color(0.82, 0.66, 0.29)

    # Head at P_0, heading 0 deg (snout along +X)
    head = _build_head(
        w_max=w_max,
        w_neck=pivot_dims[0][0],
        h_neck=pivot_dims[0][1],
        neck_hinge=hinges[0],
        head_params=params.head,
        style=params.scales.style,
        scale_relief=params.scales.scale_relief,
    )
    head.label = "Head"
    head.color = head_color
    solids.append(head)

    # Body segments k = 0..n_body-1: rear pivot at P_{k+1}, front pivot at P_k
    for k in range(n_body):
        seg = _build_body_segment(
            seg_index=k,
            pitch=pitches[k],
            w_rear=pivot_dims[k + 1][0],
            h_rear=pivot_dims[k + 1][1],
            w_front=pivot_dims[k][0],
            h_front=pivot_dims[k][1],
            rear_hinge=hinges[k + 1],
            front_hinge=hinges[k],
            segment_gap=segment_gap,
            style=params.scales.style,
            scale_relief=params.scales.scale_relief,
            scale_rows=params.scales.scale_rows,
        )
        seg = seg.rotate(Axis.Z, seg_headings[k]).translate(pivots[k + 1])
        seg.label = f"Segment {k + 1:02d}"
        seg.color = seg_color_even if k % 2 == 0 else seg_color_odd
        solids.append(seg)

    # Intermediate articulated tail links (rattle beads or tapered tail segments)
    for j in range(n_tail_links):
        k = n_body + j
        if params.scales.tail_style == "rattle":
            w_f_bead = pivot_dims[k][0]
            h_f_bead = pivot_dims[k][1]
            if j == 0:
                w_f_bead = max(
                    w_tail_min,
                    2.0 * hinges[k].slot_hw_0 + 1.2,
                    w_body_end * _clamp(0.90 * ts + 0.10, 0.72, 1.00),
                )
                h_f_bead = max(
                    h_tail_min,
                    hinges[k].z_slot_top + 0.85 if joint_style == "enclosed" else hinges[k].z_loop_top_1 + 0.65,
                    h_body_end * _clamp(0.90 * ts + 0.10, 0.76, 1.00),
                )
            link = _build_rattle_bead(
                pitch=pitches[k],
                w_rear=pivot_dims[k + 1][0],
                h_rear=pivot_dims[k + 1][1],
                w_front=w_f_bead,
                h_front=h_f_bead,
                rear_hinge=hinges[k + 1],
                front_hinge=hinges[k],
                segment_gap=segment_gap,
                front_dorsal_slant=_dorsal_slant_for_style(params.scales.style) if j == 0 else 0.0,
            )
            link = link.rotate(Axis.Z, seg_headings[k]).translate(pivots[k + 1])
            link.label = f"Rattle {j + 1:02d}"
            link.color = rattle_color_even if j % 2 == 0 else rattle_color_odd
        else:
            tail_rows = max(2, params.scales.scale_rows - 1) if pitches[k] < 7.8 else params.scales.scale_rows
            link = _build_body_segment(
                seg_index=k,
                pitch=pitches[k],
                w_rear=pivot_dims[k + 1][0],
                h_rear=pivot_dims[k + 1][1],
                w_front=pivot_dims[k][0],
                h_front=pivot_dims[k][1],
                rear_hinge=hinges[k + 1],
                front_hinge=hinges[k],
                segment_gap=segment_gap,
                style=params.scales.style,
                scale_relief=0.80 * params.scales.scale_relief,
                scale_rows=tail_rows,
            )
            link = link.rotate(Axis.Z, seg_headings[k]).translate(pivots[k + 1])
            link.label = f"Tail {j + 1:02d}"
            link.color = seg_color_even if k % 2 == 0 else seg_color_odd
        solids.append(link)

    # Terminal tail or rattle button at P_{n_body + n_tail_links}
    tail_heading = seg_headings[-1]
    if params.scales.tail_style == "rattle":
        tip = _build_rattle_tip(
            w_root=max(3.6, pivot_dims[-1][0] * _clamp(ts, 0.75, 1.15)),
            h_root=max(hinges[-1].z_slot_top + 0.65, pivot_dims[-1][1] * _clamp(ts, 0.80, 1.15)),
            tip_len=tip_len,
            front_hinge=hinges[-1],
            segment_gap=segment_gap,
        )
        tip = tip.rotate(Axis.Z, tail_heading).translate(pivots[-1])
        tip.label = f"Rattle {params.scales.rattle_beads:02d}"
        tip.color = rattle_color_even if n_tail_links % 2 == 0 else rattle_color_odd
    else:
        n_total = n_body + n_tail_links
        tail_phase = (n_total * params.scales.scale_rows) % 2 if params.scales.style == "overlapping" else n_total % 2
        tip = _build_tapered_tail_tip(
            tail_phase=tail_phase,
            w_root=pivot_dims[-1][0],
            h_root=pivot_dims[-1][1],
            tail_len=tip_len,
            front_hinge=hinges[-1],
            segment_gap=segment_gap,
            style=params.scales.style,
            scale_relief=0.75 * params.scales.scale_relief,
            scale_rows=params.scales.scale_rows,
        )
        tip = tip.rotate(Axis.Z, tail_heading).translate(pivots[-1])
        tip.label = "Tail Tip"
        tip.color = head_color
    solids.append(tip)

    assembly = Compound(children=solids, label="Articulated Snake")
    bb = assembly.bounding_box()
    cx = 0.5 * (bb.min.X + bb.max.X)
    cy = 0.5 * (bb.min.Y + bb.max.Y)
    assembly = assembly.translate(Vector(-cx, -cy, -bb.min.Z))
    return assembly


def export_filename(params: ArticulatedSnakeParams) -> str:
    """Return a clean lowercase snake_case filename stem for exports."""
    tail = "rattle" if params.scales.tail_style == "rattle" else "tapered"
    return f"articulated_snake_{tail}_{round(params.body.total_length)}mm_{params.body.layout}"


if __name__ == "__main__":
    from slidercad import main

    main()
