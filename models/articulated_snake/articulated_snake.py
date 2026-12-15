"""
Parametric print-in-place articulated snake with staggered diamond scales and optional rattle tail.

Designed for support-free FDM 3D printing on a flat build plate (Z = 0):
- Interlocking cross-bar and closed-loop hinges printed in place with tunable clearance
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
        description="Sleek tapered tail tip or segmented rattlesnake rattle",
    )
    rattle_beads: int = param(
        4,
        description="Number of stacked beads on the rattle tail",
        min=2,
        max=7,
        step=1,
        when={"tail_style": "rattle"},
    )


@dataclass
class JointParams:
    """Print-in-place hinge clearance and outer shell spacing."""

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
    """Derived dimensions for a print-in-place cross-bar and closed-loop joint."""

    clearance: float
    loop_w: float
    bar_d: float
    rail_h: float
    z_loop_bot_0: float
    z_loop_bot_1: float
    z_bar_0: float
    z_bar_1: float
    z_loop_top_0: float
    z_loop_top_1: float
    z_slot_top: float
    hole_rx: float
    loop_front_x: float
    slot_front_x: float
    slot_hw_0: float
    flare_tan: float
    x_rear_0: float


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _make_hinge_spec(width: float, height: float, clearance: float) -> _HingeSpec:
    """Compute a self-consistent, support-free hinge stack for a joint of given width/height."""
    loop_w = _clamp(0.145 * width, 2.0, 2.9)
    bar_d = _clamp(0.18 * height, 1.7, 2.3)
    rail_h = _clamp(0.16 * height, 1.4, 1.9)

    z_budget = height - 0.9 - 3.0 * clearance
    raw_stack = 2.0 * rail_h + bar_d
    if raw_stack > z_budget and raw_stack > 0.0:
        scale = max(1.25 / min(rail_h, bar_d), z_budget / raw_stack)
        rail_h = max(1.25, rail_h * scale)
        bar_d = max(1.30, bar_d * scale)

    z_loop_bot_0 = 0.0
    z_loop_bot_1 = rail_h
    z_bar_0 = z_loop_bot_1 + clearance
    z_bar_1 = z_bar_0 + bar_d
    z_loop_top_0 = z_bar_1 + clearance
    z_loop_top_1 = z_loop_top_0 + rail_h
    z_slot_top = z_loop_top_1 + clearance

    hole_rx = bar_d / 2.0 + clearance + 0.50 * loop_w * math.sin(math.radians(22.0)) + 0.18
    loop_front_x = hole_rx + rail_h
    slot_front_x = loop_front_x + clearance + 0.45
    slot_hw_0 = loop_w / 2.0 + clearance + 0.35
    flare_tan = math.tan(math.radians(26.0))
    x_rear_0 = -(bar_d / 2.0 + 1.35)

    return _HingeSpec(
        clearance=clearance,
        loop_w=loop_w,
        bar_d=bar_d,
        rail_h=rail_h,
        z_loop_bot_0=z_loop_bot_0,
        z_loop_bot_1=z_loop_bot_1,
        z_bar_0=z_bar_0,
        z_bar_1=z_bar_1,
        z_loop_top_0=z_loop_top_0,
        z_loop_top_1=z_loop_top_1,
        z_slot_top=z_slot_top,
        hole_rx=hole_rx,
        loop_front_x=loop_front_x,
        slot_front_x=slot_front_x,
        slot_hw_0=slot_hw_0,
        flare_tan=flare_tan,
        x_rear_0=x_rear_0,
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

    # Smooth 25-point arch interpolated across the 9 key profile angles for subtle crown/jowl scales
    # Map angle theta in [-90, 90] through the viper arch control profile
    key_t = [-90.0, -72.0, -52.0, -28.0, 0.0, 28.0, 52.0, 72.0, 90.0]
    key_y = [-0.74 * hw, -hw, -0.92 * hw, -brow_w * hw, 0.0, brow_w * hw, 0.92 * hw, hw, 0.74 * hw]
    key_z = [0.0, 0.32 * h, 0.62 * h, brow_h * h, h, brow_h * h, 0.62 * h, 0.32 * h, 0.0]

    half_p = 0.5 * scale_pitch_deg
    pts: list[Vector] = []
    for idx in range(25):
        theta = -90.0 + idx * 7.5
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
    """Build the forward-extending closed hinge loop around local X = 0, flat on Z = 0."""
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


def _build_rear_slot_cutter(hinge: _HingeSpec, max_hw: float, rear_extent: float) -> Solid:
    """Build the bow-tie flared slot cutter around local X = 0."""
    x0 = -rear_extent
    x1 = hinge.slot_front_x
    hw_back = min(max_hw, hinge.slot_hw_0 + abs(x0) * hinge.flare_tan)
    hw_front = min(max_hw, hinge.slot_hw_0 + abs(x1) * hinge.flare_tan)
    pts = [
        (x0, -hw_back),
        (0.0, -hinge.slot_hw_0),
        (x1, -hw_front),
        (x1, hw_front),
        (0.0, hinge.slot_hw_0),
        (x0, hw_back),
    ]
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(-0.1)):
            Polygon(*pts, align=Align.NONE)
        extrude(amount=hinge.z_slot_top + 0.1)
    return bp.part.solids()[0]


def _build_cross_bar(hinge: _HingeSpec, anchor_hw: float) -> Solid:
    """Build the horizontal hinge cross-bar spanning the rear slot at X = 0."""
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
    return bp.part.solids()[0]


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
) -> Solid:
    """Build a V-chevron prism mask, vertical in the hinge zone and shingled above it."""
    y_max = half_w + 4.0

    def _wire_at(z: float, dx: float) -> Wire:
        pts = [
            Vector(x_rear_0 + y_max * tan_rear + dx, -y_max, z),
            Vector(x_rear_0 + dx, 0.0, z),
            Vector(x_rear_0 + y_max * tan_rear + dx, y_max, z),
            Vector(x_front_0 + y_max * tan_front + dx, y_max, z),
            Vector(x_front_0 + dx, 0.0, z),
            Vector(x_front_0 + y_max * tan_front + dx, -y_max, z),
        ]
        return Wire.make_polygon(pts)

    z_top = max(z_hinge_top + 1.0, height + 4.0)
    if dorsal_slant <= 0.0:
        return Solid.loft([_wire_at(-1.0, 0.0), _wire_at(z_top, 0.0)], ruled=True)

    dx_top = -dorsal_slant * (z_top - z_hinge_top)
    return Solid.loft(
        [_wire_at(-1.0, 0.0), _wire_at(z_hinge_top, 0.0), _wire_at(z_top, dx_top)],
        ruled=True,
    )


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
        step_deg = 7.5
        n_arch = 25
        atten_start = 55.0
        atten_scale = 0.25
    else:
        eff_relief = relief
        power = 1.35
        pitch_deg = 36.0
        step_deg = 9.0
        n_arch = 21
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
                (1.01 * h_mid) + s * (0.87 * h_front - 1.01 * h_mid),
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
        wires.append(_make_scaled_section_wire(x_loft_2, 0.87 * hw_f, 0.87 * h_front, 0.0, last_ph, style))
        unslotted = Solid.loft(wires, ruled=True)
    else:
        phase = seg_index % 2
        ruled = style != "smooth"
        unslotted = Solid.loft(
            [
                _make_scaled_section_wire(x_loft_0, 0.98 * hw_r, 0.99 * h_rear, scale_relief, phase, style),
                _make_scaled_section_wire(x_loft_1, 1.01 * hw_mid, 1.01 * h_mid, 0.45 * scale_relief, phase, style),
                _make_scaled_section_wire(x_loft_2, 0.87 * hw_f, 0.87 * h_front, 0.0, phase, style),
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
        z_hinge_top=z_hinge_top,
        dorsal_slant=dorsal_slant,
    )

    shell = (unslotted & chevron_mask).solids()[0]

    slot_max_hw = max(rear_hinge.slot_hw_0 + 0.2, hw_r - 1.35)
    slot_cutter = _build_rear_slot_cutter(rear_hinge, slot_max_hw, abs(x_rear_0) + 1.0)
    slotted = shell - slot_cutter

    cross_bar = _build_cross_bar(rear_hinge, anchor_hw=1.3) & shell
    embed_rear = x_front_0 - pitch - 0.4
    front_loop = _build_loop(front_hinge, embed_rear_x=embed_rear).translate(Vector(pitch, 0.0, 0.0))

    combined = slotted + cross_bar + front_loop
    return combined.solids()[0]


def _build_head(
    w_neck: float,
    h_neck: float,
    head_len: float,
    neck_hinge: _HingeSpec,
    head_params: HeadParams,
    style: str,
    scale_relief: float,
) -> Solid:
    """Build a stout, organic venomous snake head with rear pivot at X = 0 and snout along +X."""
    hw_neck = 0.5 * w_neck
    x_rear_0 = neck_hinge.x_rear_0
    tan_rear = math.tan(math.radians(28.0))

    if head_params.shape == "arrowhead":
        brow_w, brow_h = 0.78, 0.88
        jowl_mult = 1.50
        eye_ratio = 0.72
        h_jowl_mult = 1.00
    elif head_params.shape == "viper":
        brow_w, brow_h = 0.70, 0.84
        jowl_mult = 1.32
        eye_ratio = 0.76
        h_jowl_mult = 1.04
    else:
        brow_w, brow_h = 0.62, 0.78
        jowl_mult = 1.14
        eye_ratio = 0.76
        h_jowl_mult = 1.04

    hw_jowl = max(1.02 * hw_neck, hw_neck * jowl_mult * head_params.width_scale)
    h_neck_safe = max(h_neck * head_params.height_scale, neck_hinge.z_slot_top + 1.0)
    h_head = max(5.8, h_neck * head_params.height_scale)

    snout_ratio = 0.60 - 0.18 * head_params.snout_taper
    hw_snout = max(2.8, snout_ratio * hw_jowl)
    hw_eye = eye_ratio * hw_jowl
    h_eye = 0.94 * h_head

    head_relief = (
        scale_relief * head_params.scale_blend * 0.65 if (style != "smooth" and head_params.scale_blend > 0.0) else 0.0
    )
    head_pitch = 30.0 if style == "overlapping" else 36.0

    if head_relief > 0.0:
        section_specs = [
            (x_rear_0 - 0.6, 0.98 * hw_neck, 0.98 * h_neck_safe, 1.0 * head_relief, 1),
            (max(1.5, 0.08 * head_len), 0.92 * hw_neck, 0.95 * h_neck_safe, 0.9 * head_relief, 1),
            (0.21 * head_len, 0.98 * hw_jowl, 1.00 * h_head, 0.0, 0),
            (0.26 * head_len, hw_jowl, h_jowl_mult * h_head, 0.85 * head_relief, 0),
            (0.38 * head_len, 0.96 * hw_jowl, 1.00 * h_head, 0.0, 1),
            (0.44 * head_len, 0.92 * hw_jowl, 0.99 * h_head, 0.45 * head_relief, 1),
            (0.56 * head_len, 0.78 * hw_jowl, 0.96 * h_head, 0.0, 0),
            (0.60 * head_len, hw_eye, h_eye, 0.0, 0),
            (0.80 * head_len, hw_snout, 0.80 * h_head, 0.0, 0),
            (0.93 * head_len, 0.72 * hw_snout, 0.60 * h_head, 0.0, 0),
            (head_len, 0.38 * hw_snout, max(2.8, 0.36 * h_head), 0.0, 0),
        ]
        sections = [
            _make_head_section_wire(x, hw, h, brow_w, brow_h, relief, phase, head_pitch, detailed=True)
            for x, hw, h, relief, phase in section_specs
        ]
        unslotted = Solid.loft(sections, ruled=True)
    else:
        sections = [
            _make_head_section_wire(x_rear_0 - 0.6, 0.98 * hw_neck, 0.98 * h_neck_safe, brow_w, brow_h),
            _make_head_section_wire(max(1.5, 0.08 * head_len), 0.92 * hw_neck, 0.95 * h_neck_safe, brow_w, brow_h),
            _make_head_section_wire(0.25 * head_len, hw_jowl, h_jowl_mult * h_head, brow_w, brow_h),
            _make_head_section_wire(0.42 * head_len, 0.94 * hw_jowl, 1.00 * h_head, brow_w, brow_h),
            _make_head_section_wire(0.60 * head_len, hw_eye, h_eye, brow_w, brow_h),
            _make_head_section_wire(0.80 * head_len, hw_snout, 0.80 * h_head, brow_w, brow_h),
            _make_head_section_wire(0.93 * head_len, 0.72 * hw_snout, 0.60 * h_head, brow_w, brow_h),
            _make_head_section_wire(head_len, 0.38 * hw_snout, max(2.8, 0.36 * h_head), brow_w, brow_h),
        ]
        unslotted = Solid.loft(sections, ruled=False)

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

    # Forward brow-tucked eye sockets + inset domed eyeballs
    r_socket = _clamp(0.155 * hw_jowl * head_params.eye_size, 1.4, min(3.4, 0.38 * h_eye))
    r_eye = max(1.0, r_socket - 0.32)
    eye_x = 0.59 * head_len
    eye_y = 0.82 * hw_eye
    eye_z = 0.66 * h_eye

    for sign in (-1.0, 1.0):
        socket = Sphere(r_socket).translate(Vector(eye_x, sign * eye_y, eye_z))
        eyeball = Sphere(r_eye).translate(Vector(eye_x + 0.10, sign * (eye_y - 0.15), eye_z + 0.04))
        head_shell = (head_shell - socket + eyeball).solids()[0]

    slot_max_hw = max(neck_hinge.slot_hw_0 + 0.2, hw_neck - 1.2)
    slot_cutter = _build_rear_slot_cutter(neck_hinge, slot_max_hw, abs(x_rear_0) + 1.0)
    slotted = head_shell - slot_cutter
    cross_bar = _build_cross_bar(neck_hinge, anchor_hw=1.4) & head_shell

    return (slotted + cross_bar).solids()[0]


def _build_tail(
    tail_phase: int,
    w_root: float,
    h_root: float,
    tail_len: float,
    front_hinge: _HingeSpec,
    segment_gap: float,
    tail_style: str,
    rattle_beads: int,
    style: str,
    scale_relief: float,
    scale_rows: int,
) -> Solid:
    """Build either a tapered tail tip or a segmented rattlesnake rattle with front pivot at X=0."""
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

    if tail_style == "rattle":
        neck_len = max(4.2, 0.45 * w_root)
        x_neck_end = x_front_0 - neck_len
        neck = Solid.loft(
            [
                _make_section_wire(x_neck_end - 0.4, 0.62 * hw, 0.68 * h_root),
                _make_section_wire(x_front_0 + hw * tan_front + 0.8, 0.90 * hw, 0.90 * h_root),
            ],
            ruled=style != "smooth",
        )
        front_mask = _build_chevron_mask(
            x_rear_0=x_neck_end - 2.0,
            x_front_0=x_front_0,
            half_w=hw + 1.0,
            height=h_root + 2.0,
            tan_rear=0.0,
            tan_front=tan_front,
            z_hinge_top=z_hinge_top,
            dorsal_slant=dorsal_slant,
        )
        tail_body = (neck & front_mask).solids()[0]

        bead_span = max(3.6, (tail_len - neck_len) / rattle_beads)
        x_cursor = x_neck_end + 0.4
        for idx in range(rattle_beads):
            t_b = idx / max(1, rattle_beads - 1)
            bead_hw = hw * (0.72 - 0.24 * t_b)
            bead_h = h_root * (0.78 - 0.26 * t_b)
            x0 = x_cursor
            x_mid = x0 - 0.48 * bead_span
            x1 = x0 - bead_span
            is_last = idx == rattle_beads - 1
            tip_hw = 0.34 * bead_hw if is_last else 0.58 * bead_hw
            tip_h = 0.42 * bead_h if is_last else 0.66 * bead_h
            bead = Solid.loft(
                [
                    _make_section_wire(x0 + 0.2, 0.62 * bead_hw, 0.70 * bead_h),
                    _make_section_wire(x_mid, 1.04 * bead_hw, 1.02 * bead_h),
                    _make_section_wire(x1, tip_hw, tip_h),
                ],
                ruled=False,
            )
            tail_body = (tail_body + bead).solids()[0]
            x_cursor = x1 + 0.45
    else:
        x_tip = x_front_0 - tail_len
        tip_hw = max(1.25, 0.22 * hw)
        tip_h = max(2.0, 0.32 * h_root)
        if style == "overlapping":
            n_tail_rows = scale_rows + 1
            x_start = x_front_0 + hw * tan_front + 0.8
            tail_wires: list[Wire] = [_make_scaled_section_wire(x_tip, tip_hw, tip_h, 0.0, tail_phase, style)]
            for r in range(1, n_tail_rows):
                u_r = r / n_tail_rows  # 0 at tip, 1 at root
                ph = (tail_phase + r) % 2
                x_b = x_tip + u_r * (x_front_0 - x_tip)
                hw_r = tip_hw + u_r * (0.88 * hw - tip_hw)
                h_r = tip_h + u_r * (0.88 * h_root - tip_h)
                rel_r = 0.90 * scale_relief * math.sin(math.pi * u_r)
                x_val = max(x_tip + 0.5, x_b - 0.14 * (x_front_0 - x_tip) / n_tail_rows)
                x_pk = min(x_front_0 - 0.2, x_b + 0.10 * (x_front_0 - x_tip) / n_tail_rows)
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
                        0.85 * scale_relief,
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

    front_loop = _build_loop(front_hinge, embed_rear_x=x_front_0 - 2.2)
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
    clearance = params.joints.clearance
    segment_gap = params.joints.segment_gap

    if params.head.shape == "arrowhead":
        base_head_len = max(17.0, 1.22 * w_max)
        jowl_mult = 1.50
    elif params.head.shape == "viper":
        base_head_len = max(17.0, 1.18 * w_max)
        jowl_mult = 1.32
    else:
        base_head_len = max(16.0, 1.12 * w_max)
        jowl_mult = 1.14
    head_len = base_head_len * params.head.length_scale

    if params.scales.tail_style == "rattle":
        tail_len = max(18.0, params.scales.rattle_beads * 4.4 + 6.0)
    else:
        tail_len = max(16.0, 1.15 * w_max)

    body_budget = max(48.0, params.body.total_length - head_len - tail_len)
    if params.body.segment_count is None:
        target_pitch = max(8.8, 0.50 * w_max)
        n_seg = max(6, round(body_budget / target_pitch))
    else:
        n_seg = params.body.segment_count

    # Compute per-pivot dimensions and hinges (P_0..P_N)
    pivot_dims: list[tuple[float, float]] = []
    hinges: list[_HingeSpec] = []
    for i in range(n_seg + 1):
        u = i / n_seg
        ws, hs = _taper_factors(u, w_max, h_max)
        wi = w_max * ws
        hi = h_max * hs
        pivot_dims.append((wi, hi))
        hinges.append(_make_hinge_spec(wi, hi, clearance))

    # Minimum safe pitch per segment so rear slot and front face leave >= 1.2 mm solid core
    raw_weights = [0.5 * (pivot_dims[k][0] + pivot_dims[k + 1][0]) for k in range(n_seg)]
    weight_sum = sum(raw_weights)
    pitches: list[float] = []
    for k in range(n_seg):
        h_rear = hinges[k + 1]
        h_front = hinges[k]
        l_min = h_rear.slot_front_x - (h_front.x_rear_0 - segment_gap) + 1.2
        p_k = body_budget * (raw_weights[k] / weight_sum)
        pitches.append(max(l_min, p_k))

    w_head_jowl = pivot_dims[0][0] * jowl_mult * params.head.width_scale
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

    # Head at P_0, heading 0 deg (snout along +X)
    head = _build_head(
        w_neck=pivot_dims[0][0],
        h_neck=pivot_dims[0][1],
        head_len=head_len,
        neck_hinge=hinges[0],
        head_params=params.head,
        style=params.scales.style,
        scale_relief=params.scales.scale_relief,
    )
    head.label = "Head"
    head.color = Color(0.24, 0.36, 0.22)
    solids.append(head)

    # Body segments k = 0..n_seg-1: rear pivot at P_{k+1}, front pivot at P_k
    for k in range(n_seg):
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
        seg.color = Color(0.28, 0.42, 0.25) if k % 2 == 0 else Color(0.20, 0.31, 0.19)
        solids.append(seg)

    # Tail at P_N
    tail_heading = seg_headings[-1]
    if params.body.layout == "s_curve":
        tail_heading += min(0.5 * params.body.curve_amplitude, 0.5 * max_yaw) * math.sin(2.0 * math.pi)
    tail = _build_tail(
        tail_phase=(n_seg * params.scales.scale_rows) % 2 if params.scales.style == "overlapping" else n_seg % 2,
        w_root=pivot_dims[-1][0],
        h_root=pivot_dims[-1][1],
        tail_len=tail_len,
        front_hinge=hinges[-1],
        segment_gap=segment_gap,
        tail_style=params.scales.tail_style,
        rattle_beads=params.scales.rattle_beads,
        style=params.scales.style,
        scale_relief=params.scales.scale_relief,
        scale_rows=params.scales.scale_rows,
    )
    tail = tail.rotate(Axis.Z, tail_heading).translate(pivots[-1])
    tail.label = "Rattle" if params.scales.tail_style == "rattle" else "Tail"
    tail.color = Color(0.64, 0.56, 0.38) if params.scales.tail_style == "rattle" else Color(0.24, 0.36, 0.22)
    solids.append(tail)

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
