"""Stacking towers with a snap-on lid for 1/10 RC buggy and truck tires."""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass
from typing import Literal, Optional

from build123d import *

from slidercad import group, param, register_libraries

register_libraries(__file__)
from slidercad_models.components.gridfinity_base import (
    GRIDFINITY_CORNER_RADIUS,
    GRIDFINITY_FOOT_HEIGHT,
    GridfinityBaseParams,
    compute_gridfinity_footprint,
    create as create_gridfinity_base,
)


MODEL_NAME: str = "RC Tire Caddy"


# Nominal RC tire profiles: (rear_od, rear_width, front_od, front_width) in mm
TIRE_PROFILES: dict[str, tuple[float, float, float, float]] = {
    # 1/10 2WD Carpet (3DP, Fuzz Bite, Pin Swag Slim on 2.2" slim front / std rear)
    "buggy_2wd_carpet_slim": (84.0, 41.0, 76.0, 24.0),
    # 1/10 2WD Carpet with wide front wheels (Fuzz Bite Wide, Pin Swag Wide, Cactus Fusion)
    "buggy_2wd_carpet_wide": (84.0, 41.0, 78.0, 29.0),
    # 1/10 4WD Carpet Buggy (XRAY XB4, Schumacher L1R, B74)
    "buggy_4wd_carpet": (84.0, 41.0, 78.0, 31.0),
    # 1/10 2WD Dirt / Clay Buggy (slightly taller tread carcass)
    "buggy_2wd_dirt": (85.0, 42.0, 80.0, 28.0),
    # 1/10 Stadium Truck (2.2" truck wheels)
    "stadium_truck": (106.0, 52.0, 106.0, 52.0),
}

# Hardware threaded-rod / hex-nut specs: (rod_d, nut_across_flats, nut_depth) in mm
ROD_SPECS: dict[str, tuple[float, float, float]] = {
    "m4_rod": (4.0, 7.3, 3.6),  # ISO 4032 M4 nut (7.0 mm AF + 0.3 mm fit)
    "m5_rod": (5.0, 8.3, 4.4),  # ISO 4032 M5 nut (8.0 mm AF + 0.3 mm fit)
}


@dataclass(frozen=True)
class _StackSpec:
    """Computed placement and dimensions for a single vertical tire stack."""

    cx: float
    cy: float
    well_od: float
    stack_height: float
    is_front: bool = False


@dataclass
class TireParams:
    """Tire size and fit."""

    tire_profile: Literal[
        "buggy_2wd_carpet_slim",
        "buggy_2wd_carpet_wide",
        "buggy_4wd_carpet",
        "buggy_2wd_dirt",
        "stadium_truck",
        "custom",
    ] = param(
        "buggy_2wd_carpet_slim",
        label="Tire Profile",
        description="Common 1/10 tire sizes, or Custom to enter your own",
    )
    rear_od: float = param(
        84.0,
        label="Rear Outer Diameter",
        description="Measure across the tire, including the tread",
        unit="mm",
        min=40.0,
        max=160.0,
        step=0.1,
        when={"tire_profile": "custom"},
    )
    rear_width: float = param(
        41.0,
        label="Rear Tire Width",
        description="Measure the tire at its widest",
        unit="mm",
        min=15.0,
        max=80.0,
        step=0.1,
        when={"tire_profile": "custom"},
    )
    front_od: float = param(
        76.0,
        label="Front Outer Diameter",
        description="Measure across the tire, including the tread",
        unit="mm",
        min=40.0,
        max=160.0,
        step=0.1,
        when={"tire_profile": "custom"},
    )
    front_width: float = param(
        24.0,
        label="Front Tire Width",
        description="Measure the tire at its widest",
        unit="mm",
        min=12.0,
        max=80.0,
        step=0.1,
        when={"tire_profile": "custom"},
    )
    radial_clearance: float = param(
        2.5,
        label="Tire Fit Clearance",
        description="Extra diameter inside each sleeve; raise it if tires stick",
        unit="mm",
        min=0.0,
        max=10.0,
        step=0.1,
    )
    stack_clearance: float = param(
        4.0,
        label="Vertical Headroom",
        description="Extra height above the tires; inner plug lids add their own depth",
        unit="mm",
        min=0.0,
        max=30.0,
        step=0.1,
    )


@dataclass
class LayoutParams:
    """How tires are grouped into towers."""

    arrangement: Literal["per_set", "by_axle", "rears_only", "fronts_only"] = param(
        "per_set",
        description="Per set puts two rears and two fronts in each tower; by axle gives each size its own towers",
    )
    sets: int = param(
        1,
        label="Number of Tire Sets",
        description="Each set is two fronts and two rears",
        min=1,
        max=6,
        step=1,
        when={"arrangement": ["per_set", "by_axle"]},
    )
    stacks: int = param(
        2,
        label="Number of Towers",
        description="Number of vertical tire towers",
        min=1,
        max=8,
        step=1,
        when={"arrangement": ["rears_only", "fronts_only"]},
    )
    tires_per_stack: int = param(
        4,
        label="Tires per Tower",
        description="Number of tires stacked vertically in each tower",
        min=1,
        max=8,
        step=1,
        when={"arrangement": ["rears_only", "fronts_only"]},
    )
    columns: Optional[int] = param(
        None,
        label="Grid Columns",
        description="Towers side by side before starting a new row; Auto chooses",
        min=1,
        max=6,
        step=1,
    )
    shared_wall_thickness: float = param(
        4.6,
        label="Shared Inner Wall",
        description="Wall between neighboring tires; thin values merge the towers",
        unit="mm",
        min=3.0,
        max=25.0,
        step=0.1,
    )


@dataclass
class SupportParams:
    """Sleeve, threaded rod or post that holds the tires."""

    support_style: Literal["c_sleeve", "m4_rod", "m5_rod", "printed_post"] = param(
        "c_sleeve",
        description="Open-fronted sleeve, threaded rod, or printed center post",
    )
    # --- C-sleeve parameters ---
    opening_angle: float = param(
        90.0,
        label="Front Opening Angle",
        description="Wider is easier to reach into; narrower holds slim tires better",
        unit="°",
        min=60.0,
        max=160.0,
        step=5.0,
        when={"support_style": "c_sleeve"},
    )
    wall_thickness: float = param(
        3.2,
        label="Sleeve Wall Thickness",
        description="Radial thickness of the C-sleeve walls",
        unit="mm",
        min=2.2,
        max=8.0,
        step=0.1,
        when={"support_style": "c_sleeve"},
    )
    height_ratio: float = param(
        1.0,
        label="Sleeve Height Ratio",
        description="Sleeve height as a fraction of the tire stack; lids need the full height",
        min=0.35,
        max=1.05,
        step=0.05,
        when={"support_style": "c_sleeve"},
    )
    root_gusset: float = param(
        3.2,
        label="Base Root Chamfer",
        description="Sloped reinforcement where the sleeve meets the base; 0 removes it",
        unit="mm",
        min=0.0,
        max=8.0,
        step=0.1,
        when={"support_style": "c_sleeve"},
    )
    # --- Hardware threaded-rod parameters ---
    rod_clearance: float = param(
        0.4,
        description="Extra diameter in the threaded rod holes",
        unit="mm",
        min=0.1,
        max=1.0,
        step=0.05,
        when={"support_style": ["m4_rod", "m5_rod"]},
    )
    # --- Printed center post parameters ---
    post_diameter: float = param(
        4.0,
        description="Keep it smaller than the bore of your wheels",
        unit="mm",
        min=3.0,
        max=12.0,
        step=0.1,
        when={"support_style": "printed_post"},
    )
    clip_hole: bool = param(
        True,
        label="Body-Clip Retention Hole",
        description="Hole near the top of each post for an RC body clip",
        when={"support_style": "printed_post"},
    )
    clip_hole_diameter: float = param(
        1.8,
        label="Clip Hole Diameter",
        description="Match it to the wire of your body clips",
        unit="mm",
        min=1.2,
        max=3.5,
        step=0.1,
        when={"support_style": "printed_post", "clip_hole": True},
    )
    # --- Optional bottom wheel-hex centering boss ---
    hex_seat: bool = param(
        False,
        label="12 mm Hex Wheel Seat",
        description="Raised hex on the floor that centers the wheel; not needed with the sleeve",
    )
    hex_flat_size: float = param(
        11.6,
        label="Hex Across-Flats",
        description="Make it slightly smaller than the hex in your wheels",
        unit="mm",
        min=8.0,
        max=17.5,
        step=0.1,
        when={"hex_seat": True},
    )
    hex_seat_height: float = param(
        4.0,
        label="Hex Seat Height",
        description="Height of the hex above the floor",
        unit="mm",
        min=2.0,
        max=10.0,
        step=0.1,
        when={"hex_seat": True},
    )


@dataclass
class CutoutsParams:
    """Openings in the sleeve walls."""

    enabled: bool = param(
        True,
        description="Openings in the sleeve walls that save filament",
    )
    count: int = param(
        16,
        label="Columns per Tower",
        description="Columns of cutouts spread around each tower",
        min=1,
        max=lambda p: min(24, max_cutout_columns(p)),
        step=1,
        when=lambda p: p.cutouts.shape != "honeycomb" and cutouts_fit(p),
    )
    rows: int = param(
        6,
        label="Vertical Tiers",
        description="Levels of cutouts, separated by solid rings",
        min=1,
        max=lambda p: min(16, max_cutout_rows(p)),
        step=1,
        when=lambda p: p.cutouts.shape != "honeycomb" and cutouts_fit(p),
    )
    width: float = param(
        8.5,
        label="Cutout Width",
        description="Narrowed when needed to keep solid ribs; for honeycomb it also sets how many fit",
        unit="mm",
        min=3.0,
        max=lambda p: min(28.0, max_cutout_width(p)),
        step=0.1,
        when=lambda p: cutouts_fit(p),
    )
    rib_height: float = param(
        3.2,
        label="Tier Rib Height",
        description="Solid ring between levels; for honeycomb, the web between hexes",
        unit="mm",
        min=1.2,
        max=20.0,
        step=0.1,
        when=lambda p: cutouts_fit(p),
    )
    top_margin: float = param(
        8.0,
        label="Top Margin",
        description="Solid band above the cutouts; keep it at least as deep as the lid",
        unit="mm",
        min=2.0,
        max=30.0,
        step=0.1,
    )
    bottom_margin: float = param(
        8.0,
        label="Bottom Margin",
        description="Solid band below the cutouts",
        unit="mm",
        min=2.0,
        max=30.0,
        step=0.1,
    )
    edge_margin: float = param(
        6.0,
        label="Opening Edge Margin",
        description="Solid edge beside the front opening",
        unit="mm",
        min=2.5,
        max=35.0,
        step=0.1,
        when=lambda p: cutouts_fit(p),
    )
    shape: Literal["crowned_arch", "teardrop", "stadium", "hex_truss", "honeycomb"] = param(
        "hex_truss",
        label="Cutout Shape",
        description="Shape of the openings; honeycomb offsets its rows of hexes",
        when=lambda p: cutouts_fit(p),
    )
    shared_wall: bool = param(
        False,
        label="Cutout Shared Center Wall",
        description="Also cut the wall between towers; off keeps tire pins from snagging",
        when=lambda p: cutouts_fit(p),
    )


@dataclass
class LidParams:
    """Lid style and fit, and which parts to export."""

    output: Literal["both", "caddy", "lid"] = param(
        "both",
        label="Output Parts",
        description="Export the caddy and lid on one plate, or one at a time",
        when={"support.support_style": ["c_sleeve", "m4_rod", "m5_rod"]},
    )
    style: Literal["outer_cap", "inner_plug"] = param(
        "outer_cap",
        label="Lid Style",
        description="Outer cap fits over towers of equal height; inner plug fits inside each tower",
        when={"support.support_style": "c_sleeve", "output": ["both", "lid"]},
    )
    lid_target: Literal["rear", "front"] = param(
        "rear",
        label="Single Lid Size",
        description="Which tower size a lid exported on its own should fit",
        when={"support.support_style": "c_sleeve", "output": "lid", "style": "inner_plug"},
    )
    clearance: float = param(
        0.25,
        label="Press-Fit Clearance",
        description="Gap between the lid and sleeve; smaller fits tighter",
        unit="mm",
        min=0.05,
        max=0.8,
        step=0.05,
        when={"support.support_style": "c_sleeve", "output": ["both", "lid"]},
    )
    skirt_depth: float = param(
        7.0,
        label="Engagement Depth",
        description="How far the lid overlaps the sleeve",
        unit="mm",
        min=5.0,
        max=16.0,
        step=0.1,
        when={"support.support_style": "c_sleeve", "output": ["both", "lid"]},
    )
    snap_bead: float = param(
        0.85,
        label="Snap Retention Bead",
        description="Higher snaps harder; 0 holds by friction only",
        unit="mm",
        min=0.0,
        max=1.4,
        step=0.05,
        when={"support.support_style": "c_sleeve", "output": ["both", "lid"]},
    )
    inner_align_lip: bool = param(
        True,
        label="Inner Anti-Warp Lip",
        description="Short ring inside the cap that keeps the sleeve pressed against the snap bead",
        when={"support.support_style": "c_sleeve", "output": ["both", "lid"], "style": "outer_cap"},
    )
    flexure_slots: bool = param(
        False,
        label="Skirt Flexure Slots",
        description="Slots that let a rigid plastic cap flex over the snap bead",
        when={"support.support_style": "c_sleeve", "output": ["both", "lid"], "style": "outer_cap"},
    )
    bed_gap: float = param(
        12.0,
        label="Build-Plate Gap",
        description="Space between the caddy and lid when they share a plate",
        unit="mm",
        min=4.0,
        max=40.0,
        step=0.1,
        when={"output": "both"},
    )


@dataclass
class BaseParams:
    """Base thickness and edges."""

    base_thickness: float = param(
        4.0,
        description="The nut underneath needs about 6 mm for an M4 rod or 6.5 mm for M5",
        unit="mm",
        min=3.0,
        max=15.0,
        step=0.1,
    )
    rim_height: float = param(
        0.0,
        label="Extra Base Rim Height",
        description="Depth of the recess each tire sits in; not used by the sleeve",
        unit="mm",
        min=0.0,
        max=16.0,
        step=0.1,
        when={"support.support_style": ["m4_rod", "m5_rod", "printed_post"]},
    )
    base_margin: float = param(
        0.5,
        label="Contoured Base Margin",
        description="Extra base around the towers; 0 ends flush with the root chamfer",
        unit="mm",
        min=0.0,
        max=10.0,
        step=0.1,
        when={"gridfinity_base": None},
    )
    bottom_chamfer: float = param(
        1.0,
        description="Outer bottom perimeter chamfer to reduce elephant's foot",
        unit="mm",
        min=0.0,
        max=3.0,
        step=0.1,
        when={"gridfinity_base": None},
    )


@dataclass
class TestFitParams:
    """Short tower for checking the tire and lid fit."""

    enabled: bool = param(
        False,
        description="Print one short tower, with its lid, to check the fit first",
    )
    height: float = param(
        22.0,
        label="Test Section Height",
        description="Shortened sleeve or spindle height for a fast fit-check print",
        unit="mm",
        min=12.0,
        max=60.0,
        step=0.1,
    )


@dataclass
class RcTireCaddyParams:
    """Parameters for the RC tire caddy."""

    tire: TireParams = group(TireParams)
    layout: LayoutParams = group(LayoutParams)
    support: SupportParams = group(SupportParams)
    cutouts: CutoutsParams = group(
        CutoutsParams,
        when={"support.support_style": "c_sleeve"},
    )
    lid: LidParams = group(LidParams)
    gridfinity_base: GridfinityBaseParams | None = group(
        GridfinityBaseParams,
        enabled=False,
        label="Gridfinity Base",
    )
    base: BaseParams = group(BaseParams)
    test_fit: TestFitParams = group(TestFitParams)


def resolve_tire_dimensions(tire: TireParams) -> tuple[float, float, float, float]:
    """Return nominal (rear_od, rear_width, front_od, front_width) in mm."""
    if tire.tire_profile == "custom":
        return (tire.rear_od, tire.rear_width, tire.front_od, tire.front_width)
    return TIRE_PROFILES[tire.tire_profile]


def _uses_inner_plug_lid(params: RcTireCaddyParams, stacks: list[_StackSpec]) -> bool:
    """Return True when the active configuration uses inner-plug lids."""
    if params.support.support_style != "c_sleeve":
        return False
    if params.lid.output == "caddy":
        return False
    if params.lid.style == "inner_plug":
        return True
    # Outer unified cap requires equal tower heights; fall back to inner plug if uneven
    heights = {round(s.stack_height, 1) for s in stacks}
    return len(heights) > 1


def _build_stack_specs(params: RcTireCaddyParams) -> list[tuple[float, float, bool]]:
    """Return list of (well_od, stack_height, is_front) for each tower before XY placement."""
    tire = params.tire
    lay = params.layout
    rear_od, rear_w, front_od, front_w = resolve_tire_dimensions(tire)
    rear_well = rear_od + tire.radial_clearance
    front_well = front_od + tire.radial_clearance

    if lay.arrangement == "per_set":
        h = 2.0 * rear_w + 2.0 * front_w + tire.stack_clearance
        od = max(rear_well, front_well)
        return [(od, h, False) for _ in range(lay.sets)]

    if lay.arrangement == "by_axle":
        num_front_stacks = max(1, math.ceil(lay.sets / 2))
        num_rear_stacks = max(1, math.ceil(lay.sets / 2))
        fronts_total = 2 * lay.sets
        rears_total = 2 * lay.sets
        specs: list[tuple[float, float, bool]] = []
        for i in range(num_front_stacks):
            n = fronts_total // num_front_stacks + (1 if i < fronts_total % num_front_stacks else 0)
            specs.append((front_well, n * front_w + tire.stack_clearance, True))
        for i in range(num_rear_stacks):
            n = rears_total // num_rear_stacks + (1 if i < rears_total % num_rear_stacks else 0)
            specs.append((rear_well, n * rear_w + tire.stack_clearance, False))
        return specs

    if lay.arrangement == "rears_only":
        h = lay.tires_per_stack * rear_w + tire.stack_clearance
        return [(rear_well, h, False) for _ in range(lay.stacks)]

    # fronts_only
    h = lay.tires_per_stack * front_w + tire.stack_clearance
    return [(front_well, h, True) for _ in range(lay.stacks)]


def _resolve_layout(
    params: RcTireCaddyParams,
) -> tuple[list[_StackSpec], float, float, int, int, float]:
    """Compute (stacks, outer_x, outer_y, gx, gy, pad_extra_r) for the active config."""
    lay = params.layout
    sup = params.support
    gf = params.gridfinity_base
    bp = params.base
    tf = params.test_fit

    is_sleeve = sup.support_style == "c_sleeve"
    wall_add = sup.wall_thickness if is_sleeve else 3.0
    gusset_add = sup.root_gusset if is_sleeve else 0.0
    pad_extra_r = wall_add + gusset_add + (0.0 if gf is not None else bp.base_margin)

    if tf.enabled:
        if is_sleeve:
            rear_od, _, front_od, _ = resolve_tire_dimensions(params.tire)
            is_front = lay.arrangement == "fronts_only"
            ref_od = front_od if is_front else rear_od
            well_od = ref_od + params.tire.radial_clearance
            puck_d = well_od + 2.0 * pad_extra_r
            return (
                [_StackSpec(cx=0.0, cy=0.0, well_od=well_od, stack_height=tf.height, is_front=is_front)],
                puck_d,
                puck_d,
                0,
                0,
                pad_extra_r,
            )
        puck_d = max(36.0, sup.hex_flat_size + 22.0)
        return ([_StackSpec(cx=0.0, cy=0.0, well_od=puck_d - 6.0, stack_height=tf.height)], puck_d, puck_d, 0, 0, 3.0)

    raw_specs = _build_stack_specs(params)
    n_stacks = len(raw_specs)

    if lay.columns is not None:
        cols = min(n_stacks, max(1, lay.columns))
    else:
        cols = n_stacks if n_stacks <= 3 else math.ceil(n_stacks / 2)
    rows = math.ceil(n_stacks / cols)

    col_ods = [0.0] * cols
    row_ods = [0.0] * rows
    for idx, (well_od, _, _) in enumerate(raw_specs):
        r = idx // cols
        c = idx % cols
        col_ods[c] = max(col_ods[c], well_od)
        row_ods[r] = max(row_ods[r], well_od)

    bore_gap = max(lay.shared_wall_thickness, sup.wall_thickness if is_sleeve else 3.0)
    total_bores_x = sum(col_ods) + (cols - 1) * bore_gap
    total_bores_y = sum(row_ods) + (rows - 1) * bore_gap

    col_centers: list[float] = []
    x_cursor = -total_bores_x / 2.0
    for w in col_ods:
        col_centers.append(x_cursor + w / 2.0)
        x_cursor += w + bore_gap

    row_centers: list[float] = []
    y_cursor = -total_bores_y / 2.0
    for d in row_ods:
        row_centers.append(y_cursor + d / 2.0)
        y_cursor += d + bore_gap

    stacks: list[_StackSpec] = []
    for idx, (well_od, stack_h, is_front) in enumerate(raw_specs):
        r = idx // cols
        c = idx % cols
        stacks.append(
            _StackSpec(
                cx=col_centers[c],
                cy=row_centers[r],
                well_od=well_od,
                stack_height=stack_h,
                is_front=is_front,
            )
        )

    min_outer_x = total_bores_x + 2.0 * pad_extra_r
    min_outer_y = total_bores_y + 2.0 * pad_extra_r

    if gf is not None:
        gx, gy, outer_x, outer_y = compute_gridfinity_footprint(
            min_outer_x,
            min_outer_y,
            grid_x=gf.grid_x,
            grid_y=gf.grid_y,
        )
    else:
        gx, gy = 0, 0
        outer_x, outer_y = min_outer_x, min_outer_y

    return (stacks, outer_x, outer_y, gx, gy, pad_extra_r)


def _sketch_c_annulus(
    r_in: float,
    r_out: float,
    opening_angle: float,
    tip_fillet: float,
) -> None:
    """Draw a C-shaped annular cross-section open toward -Y with rounded jaw tips."""
    a0 = math.radians(-90.0 - opening_angle / 2.0)
    a1 = math.radians(-90.0 + opening_angle / 2.0)
    r_cut = r_out * 2.5
    wedge_pts = [
        (0.0, 0.0),
        (r_cut * math.cos(a0), r_cut * math.sin(a0)),
        (0.0, -r_cut * 1.5),
        (r_cut * math.cos(a1), r_cut * math.sin(a1)),
    ]
    Circle(r_out)
    Circle(r_in, mode=Mode.SUBTRACT)
    Polygon(*wedge_pts, align=None, mode=Mode.SUBTRACT)
    # Two tip fillets share the ring's width, which callers narrow to sink the ring into the sleeve.
    tip_fillet = min(tip_fillet, 0.45 * (r_out - r_in))
    if tip_fillet > 0.1:
        fillet(vertices(), radius=tip_fillet)


def _sketch_contoured_footprint(
    stacks: list[_StackSpec],
    extra_r: float,
    waist_fillet: float = 5.0,
) -> None:
    """Sketch the smoothly blended circular/figure-8 union of all towers."""
    for s in stacks:
        with Locations((s.cx, s.cy)):
            Circle(s.well_od / 2.0 + extra_r)
    for i in range(len(stacks)):
        for j in range(i + 1, len(stacks)):
            s1, s2 = stacks[i], stacks[j]
            dist = math.hypot(s2.cx - s1.cx, s2.cy - s1.cy)
            r1 = s1.well_od / 2.0 + extra_r
            r2 = s2.well_od / 2.0 + extra_r
            if dist > (r1 + r2 - 1.0) and dist < (r1 + r2 + 25.0):
                ang = math.degrees(math.atan2(s2.cy - s1.cy, s2.cx - s1.cx))
                mx, my = (s1.cx + s2.cx) / 2.0, (s1.cy + s2.cy) / 2.0
                bridge_w = min(r1, r2) * 0.5
                with Locations((mx, my)):
                    Rectangle(dist, bridge_w, rotation=ang)
    if len(stacks) > 1 and waist_fillet > 0.3:
        all_edges = list(edges())
        corner_verts = []
        min_edge_len = 1e9
        for v in vertices():
            inc = [e for e in all_edges if any(math.hypot(ev.X - v.X, ev.Y - v.Y) < 1e-4 for ev in e.vertices())]
            if len(inc) == 2:
                corner_verts.append(v)
                min_edge_len = min(min_edge_len, inc[0].length, inc[1].length)
        eff_r = min(waist_fillet, min_edge_len * 0.4)
        if corner_verts and eff_r > 0.3:
            fillet(corner_verts, radius=eff_r)


def _compute_clear_cutout_angles(
    stack: _StackSpec,
    all_stacks: list[_StackSpec],
    r_in: float,
    wall_t: float,
    opening_deg: float,
    count: int,
    jaw_margin_deg: float = 22.0,
    allow_shared_wall: bool = False,
) -> tuple[list[float], float]:
    """Compute ``count`` evenly distributed cutout angles on this tower's clear arc.

    Returns ``(angles_deg, max_slot_width_mm)`` so ``cutouts.count`` is honored
    even when adjacent towers share an inner wall.
    """
    r_out = r_in + wall_t
    jaw_half = opening_deg / 2.0
    min_ang = -90.0 + jaw_half + jaw_margin_deg
    max_ang = 270.0 - jaw_half - jaw_margin_deg
    if max_ang <= min_ang:
        return ([], 0.0)

    if allow_shared_wall:
        valid_spans = [(min_ang, max_ang)]
    else:
        # Sample the C-arc at 1° resolution to find contiguous unobstructed spans
        n_samples = max(2, int(round(max_ang - min_ang)) + 1)
        clear_spans: list[tuple[float, float]] = []
        span_start: Optional[float] = None

        for i in range(n_samples):
            theta = min_ang + (max_ang - min_ang) * (i / (n_samples - 1))
            rad = math.radians(theta)
            probe_x = stack.cx + (r_out + 1.0) * math.cos(rad)
            probe_y = stack.cy + (r_out + 1.0) * math.sin(rad)
            blocked = False
            for other in all_stacks:
                if other is stack:
                    continue
                other_r_out = other.well_od / 2.0 + wall_t + 1.5
                if math.hypot(probe_x - other.cx, probe_y - other.cy) < other_r_out:
                    blocked = True
                    break
            if not blocked:
                if span_start is None:
                    span_start = theta
            else:
                if span_start is not None:
                    clear_spans.append((span_start, theta - 1.0))
                    span_start = None
        if span_start is not None:
            clear_spans.append((span_start, max_ang))

        # Keep spans wide enough for at least one slot (>= 14°)
        valid_spans = [(a, b) for a, b in clear_spans if (b - a) >= 14.0]
        if not valid_spans:
            return ([], 0.0)

    # Allocate the requested `count` proportionally across all clear spans
    total_clear_deg = sum(b - a for a, b in valid_spans)
    alloc = [max(1, int(round(count * (b - a) / total_clear_deg))) for a, b in valid_spans]
    while sum(alloc) > count:
        idx = max(range(len(alloc)), key=lambda k: alloc[k])
        if alloc[idx] <= 1:
            break
        alloc[idx] -= 1
    while sum(alloc) < count:
        idx = max(range(len(alloc)), key=lambda k: (valid_spans[k][1] - valid_spans[k][0]) / (alloc[k] + 1))
        alloc[idx] += 1

    angles: list[float] = []
    min_spacing_deg = 360.0
    for (a, b), k in zip(valid_spans, alloc):
        if k == 1:
            angles.append((a + b) / 2.0)
            min_spacing_deg = min(min_spacing_deg, (b - a))
        else:
            # Small margin from span edges so slots stay clear of jaw tips & shared waist
            inset = min(3.0, (b - a) * 0.04)
            sa, sb = a + inset, b - inset
            step = (sb - sa) / (k - 1)
            min_spacing_deg = min(min_spacing_deg, step)
            for j in range(k):
                angles.append(sa + j * step)

    # Preserve at least 3.0 mm of solid vertical rib between neighboring slots
    min_rib = 3.0
    arc_pitch = math.radians(min_spacing_deg) * r_in
    max_slot_w = max(3.0, arc_pitch - min_rib)
    return (angles, max_slot_w)


def _sketch_vertical_slot(
    slot_w: float,
    slot_h: float,
    zc: float,
    shape: Literal["crowned_arch", "teardrop", "stadium"],
) -> None:
    """Draw a print-friendly vertical lightening slot centered at (0, zc)."""
    hw = slot_w / 2.0
    hh = slot_h / 2.0

    if shape == "stadium":
        with Locations((0.0, zc)):
            SlotOverall(slot_h, slot_w, rotation=90.0)
        return

    if shape == "teardrop":
        # Smooth teardrop: rounded bottom semicircle, vertical walls, 45° tangent flanks,
        # and a smoothly rounded top crest (no harsh needle point, <= 45° overhang)
        z_bot_arc = zc - hh + hw
        z_top_shoulder = zc + hh - hw
        straight_side = max(0.0, z_top_shoulder - z_bot_arc)
        with Locations((0.0, z_bot_arc)):
            Circle(hw)
        Polygon(
            (-hw, z_bot_arc),
            (hw, z_bot_arc),
            (hw, z_top_shoulder),
            (0.0, zc + hh),
            (-hw, z_top_shoulder),
            align=None,
        )
        # Round the top apex + both 45° shoulder transitions into a true smooth teardrop
        apex_r = min(2.6, hw * 0.34)
        shoulder_r = min(apex_r, straight_side * 0.45)
        apex_verts = [v for v in vertices() if v.Y >= zc + hh - 0.2]
        shoulder_verts = [v for v in vertices() if abs(v.Y - z_top_shoulder) < 0.2 and abs(v.X) > 0.2]
        if apex_verts and apex_r > 0.2:
            fillet(apex_verts, radius=apex_r)
        if shoulder_verts and shoulder_r > 0.25:
            fillet(shoulder_verts, radius=shoulder_r)
        return

    # crowned_arch: symmetric 45° chamfered shoulders transitioning to a short flat bridge
    crown_half = hw * 0.35
    chamfer_h = hw - crown_half
    pts = [
        (-crown_half, zc - hh),
        (crown_half, zc - hh),
        (hw, zc - hh + chamfer_h),
        (hw, zc + hh - chamfer_h),
        (crown_half, zc + hh),
        (-crown_half, zc + hh),
        (-hw, zc + hh - chamfer_h),
        (-hw, zc - hh + chamfer_h),
    ]
    Polygon(*pts, align=None)


def _create_c_sleeve(
    stack: _StackSpec,
    sleeve_h: float,
    base_z: float,
    sup: SupportParams,
    lid: LidParams,
    use_inner_plug: bool,
) -> Part:
    """Build a C-sleeve tower with 45° root gusset, top lead-in bevel, and snap-retention rim."""
    r_in = stack.well_od / 2.0
    wall_t = sup.wall_thickness
    r_out = r_in + wall_t
    opening_deg = sup.opening_angle
    tip_r = min(wall_t * 0.45, 1.8)
    top_z = base_z + sleeve_h

    with BuildPart(mode=Mode.PRIVATE) as sleeve_bp:
        # 1. Main C-sleeve vertical wall (starts 0.5 mm into base for clean boolean fusion)
        with BuildSketch(Plane.XY.offset(base_z - 0.5)):
            _sketch_c_annulus(r_in, r_out, opening_deg, tip_r)
        extrude(amount=sleeve_h + 0.5)

        # 2. 45° external base root gusset collar for high cantilever rigidity
        gusset = min(sup.root_gusset, sleeve_h * 0.35)
        if gusset > 0.2:
            with BuildPart(mode=Mode.PRIVATE) as gusset_bp:
                with BuildSketch(Plane.XY.offset(base_z - 0.5)):
                    _sketch_c_annulus(r_in + 0.2, r_out + gusset, opening_deg, min(tip_r, 1.2))
                with BuildSketch(Plane.XY.offset(base_z)):
                    _sketch_c_annulus(r_in + 0.2, r_out + gusset, opening_deg, min(tip_r, 1.2))
                with BuildSketch(Plane.XY.offset(base_z + gusset)):
                    _sketch_c_annulus(r_in + 0.2, r_out, opening_deg, min(tip_r, 1.2))
                loft(ruled=True)
            insert(gusset_bp.part)

        # 3. 45° internal top lead-in chamfer for smooth tire drops and lid entry
        lead_in = min(1.5, wall_t * 0.42, sleeve_h * 0.15)
        if lead_in > 0.15:
            overshoot = 0.2
            with BuildPart(mode=Mode.PRIVATE) as bevel_bp:
                with BuildSketch(Plane.XY.offset(top_z - lead_in)):
                    Circle(r_in)
                with BuildSketch(Plane.XY.offset(top_z + overshoot)):
                    Circle(r_in + lead_in + overshoot)
                loft()
            insert(bevel_bp.part, mode=Mode.SUBTRACT)

        # 4. 45° snap-retention bead (external ridge for outer_cap, internal groove for inner_plug)
        bead = lid.snap_bead if lid.output != "caddy" else 0.0
        if bead > 0.05 and sleeve_h >= 12.0:
            z_peak = top_z - min(3.5, lid.skirt_depth * 0.45)
            if not use_inner_plug:
                # External 45° triangular snap ridge (100% support-free)
                with BuildPart(mode=Mode.PRIVATE) as bead_bp:
                    with BuildSketch(Plane.XY.offset(z_peak - bead)):
                        _sketch_c_annulus(r_in + 0.3, r_out, opening_deg, min(tip_r, 1.2))
                    with BuildSketch(Plane.XY.offset(z_peak)):
                        _sketch_c_annulus(r_in + 0.3, r_out + bead, opening_deg, min(tip_r, 1.2))
                    with BuildSketch(Plane.XY.offset(z_peak + bead)):
                        _sketch_c_annulus(r_in + 0.3, r_out, opening_deg, min(tip_r, 1.2))
                    loft(ruled=True)
                insert(bead_bp.part)
            else:
                # Internal 45° snap groove for inner-plug lid fingers
                g_depth = min(bead * 0.75, wall_t * 0.28)
                with BuildPart(mode=Mode.PRIVATE) as groove_bp:
                    with BuildSketch(Plane.XY.offset(z_peak - g_depth)):
                        Circle(r_in - 0.2)
                    with BuildSketch(Plane.XY.offset(z_peak)):
                        Circle(r_in + g_depth)
                    with BuildSketch(Plane.XY.offset(z_peak + g_depth)):
                        Circle(r_in - 0.2)
                    loft(ruled=True)
                insert(groove_bp.part, mode=Mode.SUBTRACT)

    assert sleeve_bp.part is not None, "Failed to generate C-sleeve"
    return sleeve_bp.part


# Shortest band of sleeve wall, between the margins, that takes cutouts (mm)
_MIN_CUTOUT_BAND = 10.0
# Smallest cutout cell height and the slot width and rib the cutout layout keeps (mm)
_MIN_CELL_H = 4.2
_MIN_SLOT_W = 3.0
_MIN_RIB_W = 3.0
# Thinnest wall left between neighbouring slots before a further column no longer reads as a column
_THIN_RIB_W = 1.2


def _sleeve_heights(stacks: list[_StackSpec], params: RcTireCaddyParams) -> list[float]:
    """Return each tower's C-sleeve height, as built."""
    tf = params.test_fit
    if tf.enabled:
        return [tf.height for _ in stacks]
    headroom = params.lid.skirt_depth if _uses_inner_plug_lid(params, stacks) else 0.0
    return [max(24.0, s.stack_height * params.support.height_ratio + headroom) for s in stacks]


def _max_tier_rows(sleeve_h: float, cut: CutoutsParams) -> int:
    """Return how many cutout tiers fit a sleeve of this height (non-honeycomb)."""
    avail_h = sleeve_h - cut.bottom_margin - cut.top_margin
    return max(1, int((avail_h + cut.rib_height) // (_MIN_CELL_H + cut.rib_height)))


def _shared_wall_pairs(stacks: list[_StackSpec], wall_t: float) -> tuple[list[tuple[int, int]], list[list[float]]]:
    """Return the tower pairs that share an inner wall and, per tower, the angles facing those walls."""
    pairs: list[tuple[int, int]] = []
    angles: list[list[float]] = [[] for _ in stacks]
    for i in range(len(stacks)):
        for j in range(i + 1, len(stacks)):
            s1, s2 = stacks[i], stacks[j]
            dist = math.hypot(s2.cx - s1.cx, s2.cy - s1.cy)
            if dist < (s1.well_od / 2.0 + s2.well_od / 2.0 + 2.0 * wall_t + 1.0):
                pairs.append((i, j))
                ang_12 = math.degrees(math.atan2(s2.cy - s1.cy, s2.cx - s1.cx))
                ang_21 = math.degrees(math.atan2(s1.cy - s2.cy, s1.cx - s2.cx))
                if ang_12 < -90.0:
                    ang_12 += 360.0
                if ang_21 < -90.0:
                    ang_21 += 360.0
                angles[i].append(ang_12)
                angles[j].append(ang_21)
    return pairs, angles


_TowerPlan = tuple[list[float], float, tuple[int, float, float, float]]


def _plan_tower(
    stack: _StackSpec,
    stacks: list[_StackSpec],
    sleeve_h: float,
    shared_angles: list[float],
    sup: SupportParams,
    cut: CutoutsParams,
    columns: Optional[int] = None,
) -> Optional[_TowerPlan]:
    """Plan one tower's cutouts: (column angles, slot width, tier grid), or None for no cutouts.

    ``columns`` replaces ``cut.count`` so the limits can probe other counts.
    """
    wall_t = sup.wall_thickness
    rib_h = cut.rib_height
    honeycomb = cut.shape == "honeycomb"
    jaw_half = sup.opening_angle / 2.0
    r_in = stack.well_od / 2.0
    avail_h = sleeve_h - cut.bottom_margin - cut.top_margin

    def _tiers(pitch: float) -> Optional[tuple[int, float, float, float]]:
        """Return (n_tiers, tier_h, z_step, max_w) for one wall, or None if too short."""
        if avail_h < _MIN_CUTOUT_BAND:
            return None
        if not honeycomb:
            n = max(1, min(cut.rows, _max_tier_rows(sleeve_h, cut)))
            tier_h = (avail_h - (n - 1) * rib_h) / n
            return (n, tier_h, tier_h + rib_h, tier_h - 1.0)
        # Offset rows nest: the 45° faces of neighbouring hexes stay rib_h apart
        max_w = min(cut.width, pitch - rib_h)
        nest = rib_h * math.sqrt(2.0) - pitch / 2.0
        # As many tiers as keep each hex about 1.4x as tall as it is wide
        n = max(1, round((avail_h + nest) / max(1.0, 1.4 * max_w + nest)))
        while n > 1 and (avail_h - (n - 1) * nest) / n < max_w + 1.0:
            n -= 1
        tier_h = (avail_h - (n - 1) * nest) / n
        return (n, tier_h, tier_h + nest, min(max_w, tier_h - 1.0))

    if honeycomb:
        est_w = cut.width
    else:
        n_est = max(1, min(cut.rows, _max_tier_rows(sleeve_h, cut)))
        est_w = min(cut.width, max(_MIN_SLOT_W, (avail_h - (n_est - 1) * rib_h) / n_est - 1.0))
    jaw_margin_deg = math.degrees((cut.edge_margin + est_w / 2.0) / r_in)
    min_ang = -90.0 + jaw_half + jaw_margin_deg
    max_ang = 270.0 - jaw_half - jaw_margin_deg
    shared_angs = sorted(a for a in shared_angles if min_ang < a < max_ang)

    def _columns(count: int) -> tuple[list[float], float]:
        """Return (column angles, max slot width) for ``count`` columns on this tower."""
        if not (cut.shared_wall and shared_angs):
            return _compute_clear_cutout_angles(
                stack,
                stacks,
                r_in,
                wall_t,
                sup.opening_angle,
                count,
                jaw_margin_deg=jaw_margin_deg,
                allow_shared_wall=False,
            )
        # Equal jaw margins on both sides, with a column dead-center on each shared wall
        stops = [min_ang, *shared_angs, max_ang]
        spans = [b - a for a, b in zip(stops, stops[1:])]
        gaps = [1] * len(spans)
        if honeycomb:
            # Fit the short jaw-to-shared-wall arc first, then match that pitch elsewhere
            short = min(spans)
            step = short / max(1, round(short / math.degrees((cut.width + rib_h) / r_in)))
            gaps = [max(1, round(span / step)) for span in spans]
        else:
            while sum(gaps) < count - 1:
                k = max(range(len(spans)), key=lambda i: spans[i] / gaps[i])
                gaps[k] += 1
        angles = [min_ang]
        for a, span, g in zip(stops, spans, gaps):
            angles += [a + span * (j + 1) / g for j in range(g)]
        step = min(span / g for span, g in zip(spans, gaps))
        return (angles, max(_MIN_SLOT_W, math.radians(step) * r_in - _MIN_RIB_W))

    if honeycomb and cut.shared_wall and shared_angs:
        angles, max_slot_w = _columns(0)  # pitch comes from the hex size, not a count
    elif honeycomb:
        # The most columns that still fit full-width hexes plus a web between them
        min_step = math.degrees((cut.width + rib_h) / r_in)
        count = int(360.0 / min_step) + 1
        angles, max_slot_w = _columns(count)
        while count > 2 and any(b - a < min_step - 1e-6 for a, b in zip(angles, angles[1:])):
            count -= 1
            angles, max_slot_w = _columns(count)
    else:
        angles, max_slot_w = _columns(cut.count if columns is None else columns)

    if not angles:
        return None

    steps = [b - a for a, b in zip(angles, angles[1:])]
    pitch = math.radians(min(steps)) * r_in if steps else cut.width + rib_h
    tiers = _tiers(pitch)
    if tiers is None:
        return None
    eff_w = min(cut.width, tiers[3] if honeycomb else min(max_slot_w, tiers[3]))
    return (angles, eff_w, tiers) if eff_w >= _MIN_SLOT_W else None


def _plan_cutouts(
    stacks: list[_StackSpec],
    sleeve_heights: list[float],
    sup: SupportParams,
    cut: CutoutsParams,
) -> tuple[list[Optional[_TowerPlan]], list[tuple[int, int]], list[list[float]]]:
    """Plan every tower's cutouts: (plans, shared tower pairs, shared-wall angles per tower)."""
    pairs, shared_angles = _shared_wall_pairs(stacks, sup.wall_thickness)
    plans = [
        _plan_tower(stack, stacks, sleeve_h, shared_angles[idx], sup, cut)
        for idx, (stack, sleeve_h) in enumerate(zip(stacks, sleeve_heights))
    ]
    return plans, pairs, shared_angles


def _cutout_layout(p: RcTireCaddyParams) -> tuple[list[_StackSpec], list[float]]:
    """Return the towers and sleeve heights the cutouts are planned on."""
    stacks = _resolve_layout(p)[0]
    return stacks, _sleeve_heights(stacks, p)


def cutouts_fit(p: RcTireCaddyParams) -> bool:
    """Return whether the tallest sleeve leaves room for cutouts between the top and bottom margins.

    The margins stay shown either way, so lowering them is always possible (arithmetic only).
    """
    _, heights = _cutout_layout(p)
    return max(heights) - p.cutouts.top_margin - p.cutouts.bottom_margin >= _MIN_CUTOUT_BAND


def max_cutout_width(p: RcTireCaddyParams) -> float:
    """Return the setting that builds the widest cutout; wider settings only narrow it (arithmetic only)."""
    stacks, heights = _cutout_layout(p)
    cut = p.cutouts

    def widest_built(width: float) -> float:
        plans, _, _ = _plan_cutouts(stacks, heights, p.support, dataclasses.replace(cut, width=width))
        return max((plan[1] for plan in plans if plan is not None), default=0.0)

    # The built width follows the setting up to a peak, then slips slightly as the edge margin grows with it
    step = 0.25
    settings = [_MIN_SLOT_W + i * step for i in range(int((28.0 - _MIN_SLOT_W) / step) + 1)]
    built = [widest_built(width) for width in settings]
    peak = max(built)
    first = next(width for width, b in zip(settings, built) if b >= peak - 0.02)
    return math.floor(first * 10.0) / 10.0


def max_cutout_columns(p: RcTireCaddyParams) -> int:
    """Return the most columns that still leave a rib between slots on at least one tower."""
    stacks, heights = _cutout_layout(p)
    cut = p.cutouts
    _, shared_angles = _shared_wall_pairs(stacks, p.support.wall_thickness)

    def keeps_rib(columns: int) -> bool:
        for idx, (stack, sleeve_h) in enumerate(zip(stacks, heights)):
            plan = _plan_tower(stack, stacks, sleeve_h, shared_angles[idx], p.support, cut, columns)
            if plan is None:
                continue
            steps = [b - a for a, b in zip(plan[0], plan[0][1:])]
            pitch = math.radians(min(steps)) * stack.well_od / 2.0 if steps else math.inf
            if pitch - plan[1] >= _THIN_RIB_W:
                return True
        return False

    columns = 24
    while columns > 1 and not keeps_rib(columns):
        columns -= 1
    return columns


def max_cutout_rows(p: RcTireCaddyParams) -> int:
    """Return the most tiers the tallest sleeve holds; more are ignored (arithmetic only)."""
    _, heights = _cutout_layout(p)
    return max(_max_tier_rows(h, p.cutouts) for h in heights)


def _make_single_cutout_tool(
    cut_depth: float,
    eff_w: float,
    tier_h: float,
    r_start: float,
    shape: Literal["crowned_arch", "teardrop", "stadium", "hex_truss", "honeycomb"],
) -> Part:
    """Build a single cutout cutter solid along +X centered at Z=0, starting at X=r_start."""
    cut_plane = Plane(origin=(r_start, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    with BuildPart(mode=Mode.PRIVATE) as tool_bp:
        with BuildSketch(cut_plane) as sk:
            if shape in ("hex_truss", "honeycomb"):
                hw = eff_w / 2.0
                hh = tier_h / 2.0
                peak_h = min(hw, hh - 0.4)
                pts = [
                    (0.0, -hh),
                    (hw, -hh + peak_h),
                    (hw, hh - peak_h),
                    (0.0, hh),
                    (-hw, hh - peak_h),
                    (-hw, -hh + peak_h),
                ]
                Polygon(*pts, align=None)
            else:
                _sketch_vertical_slot(eff_w, tier_h, 0.0, shape)
        extrude(sk.sketch, amount=cut_depth)
    assert tool_bp.part is not None, "Failed to build cutout tool"
    return tool_bp.part


def _subtract_sleeve_cutouts(
    stacks: list[_StackSpec],
    sleeve_heights: list[float],
    base_z: float,
    params: RcTireCaddyParams,
) -> None:
    """Subtract all wall lightening cutouts in a single batched boolean operation."""
    sup = params.support
    cut = params.cutouts
    if not cut.enabled:
        return

    wall_t = sup.wall_thickness
    honeycomb = cut.shape == "honeycomb"
    plans, shared_pairs, shared_angles_per_stack = _plan_cutouts(stacks, sleeve_heights, sup, cut)

    all_cutters: list[Shape] = []
    tool_cache: dict[tuple[float, float, float, float], Part] = {}

    def _get_tool(cut_depth: float, eff_w: float, tier_h: float, r_start: float) -> Part:
        key = (round(cut_depth, 3), round(eff_w, 3), round(tier_h, 3), round(r_start, 3))
        if key not in tool_cache:
            tool_cache[key] = _make_single_cutout_tool(cut_depth, eff_w, tier_h, r_start, cut.shape)
        return tool_cache[key]

    def _row_angles(angles: list[float], offset_row: bool) -> list[float]:
        """Column angles for one tier; honeycomb odd tiers sit between neighbouring columns."""
        if not offset_row:
            return angles
        steps = [b - a for a, b in zip(angles, angles[1:])]
        if not steps:
            return []
        # A much wider gap is a blocked span (neighbouring tower), not a column pitch
        limit = 1.5 * min(steps)
        return [a + d / 2.0 for a, d in zip(angles, steps) if d <= limit]

    # Shared-wall angles handled by the pierce pass, keyed by tower index
    pierced: list[list[float]] = [shared_angles_per_stack[i] if cut.shared_wall else [] for i in range(len(stacks))]

    # 2. Radial cutouts along each tower's outer/back C-arc
    for idx, (stack, plan) in enumerate(zip(stacks, plans)):
        if plan is None:
            continue
        angles, eff_w, (n_tiers, tier_h, z_step, _) = plan
        r_in = stack.well_od / 2.0
        tool = _get_tool(wall_t + 3.0, eff_w, tier_h, r_in - 1.5)
        z_first = base_z + cut.bottom_margin + tier_h / 2.0
        for t_idx in range(n_tiers):
            offset_row = honeycomb and t_idx % 2 == 1
            for theta in _row_angles(angles, offset_row):
                # Skip columns that go through a shared wall (cut once, below)
                reach = 1.0
                if offset_row:
                    reach += max(b - a for a, b in zip(angles, angles[1:])) / 2.0
                if any(abs(theta - sa) < reach for sa in pierced[idx]):
                    continue
                all_cutters.append(Pos(stack.cx, stack.cy, z_first + t_idx * z_step) * Rot(0.0, 0.0, theta) * tool)

    # 3. Straight-through cutouts in each shared wall, on the same grid as the outer arc
    if cut.shared_wall:
        for i, j in shared_pairs:
            s1, s2 = stacks[i], stacks[j]
            plan = plans[i] if sleeve_heights[i] <= sleeve_heights[j] else plans[j]
            if plan is None:
                continue
            _, _, (n_tiers, tier_h, z_step, _) = plan
            eff_w = min(p[1] for p in (plans[i], plans[j]) if p is not None)
            dx = s2.cx - s1.cx
            dy = s2.cy - s1.cy
            ang_deg = math.degrees(math.atan2(dy, dx))
            r1_in = s1.well_od / 2.0
            shared_t = max(wall_t, math.hypot(dx, dy) - r1_in - s2.well_od / 2.0)
            tool = _get_tool(shared_t + 6.0, eff_w, tier_h, r1_in - 3.0)
            z_first = base_z + cut.bottom_margin + tier_h / 2.0

            # Honeycomb odd tiers: a mirrored pair half a pitch either side of center
            half_pitch = 0.0
            angs = plans[i][0] if plans[i] is not None else []
            near = [b - a for a, b in zip(angs, angs[1:]) if a - 1.0 < (ang_deg + 90.0) % 360.0 - 90.0 < b + 1.0]
            if near:
                half_pitch = r1_in * math.sin(math.radians(min(near) / 2.0))

            for t_idx in range(n_tiers):
                offsets = (-half_pitch, half_pitch) if honeycomb and t_idx % 2 == 1 else (0.0,)
                for off in offsets:
                    all_cutters.append(
                        Pos(s1.cx, s1.cy, z_first + t_idx * z_step) * Rot(0.0, 0.0, ang_deg) * Pos(0.0, off, 0.0) * tool
                    )

    if all_cutters:
        insert(Compound(children=all_cutters), mode=Mode.SUBTRACT)


def _create_outer_cap_lid(
    stacks: list[_StackSpec],
    params: RcTireCaddyParams,
) -> Part:
    """Build a dual-wall snap-on outer cap contoured to equal-height tower(s)."""
    sup = params.support
    lid = params.lid

    bead = lid.snap_bead
    skirt_wall = 2.6 + (0.6 if bead > 0.05 else 0.0)
    cap_top_h = 3.0
    skirt_h = lid.skirt_depth
    inner_extra = sup.wall_thickness + lid.clearance
    outer_extra = inner_extra + skirt_wall
    top_z = cap_top_h + skirt_h

    # Printed upside-down (flat top face on Z=0, outer skirt rising to Z=cap_top_h+skirt_h)
    with BuildPart(mode=Mode.PRIVATE) as cap_bp:
        # 1. Outer solid shell contoured to all towers
        with BuildSketch(Plane.XY):
            _sketch_contoured_footprint(stacks, outer_extra, waist_fillet=5.0)
        extrude(amount=cap_top_h + skirt_h)

        # Bottom perimeter bevel (becomes top edge chamfer when installed)
        bot_edges = cap_bp.faces().sort_by(Axis.Z)[0].edges()
        if bot_edges:
            chamfer(bot_edges, length=0.8)

        # 2. Inner slip-over pocket matching the outer contour of the C-sleeves
        with BuildSketch(Plane.XY.offset(cap_top_h)):
            _sketch_contoured_footprint(stacks, inner_extra, waist_fillet=4.0)
        extrude(amount=skirt_h + 0.5, mode=Mode.SUBTRACT)

        # 3. Matching 45° internal snap-bead pocket groove (100% support-free)
        if bead > 0.05 and skirt_h >= 6.0:
            z_groove = cap_top_h + min(3.5, skirt_h * 0.45)
            g_extra = inner_extra + bead + 0.1
            with BuildPart(mode=Mode.PRIVATE) as groove_bp:
                with BuildSketch(Plane.XY.offset(z_groove - bead - 0.1)):
                    _sketch_contoured_footprint(stacks, inner_extra - 0.2, waist_fillet=4.0)
                with BuildSketch(Plane.XY.offset(z_groove)):
                    _sketch_contoured_footprint(stacks, g_extra, waist_fillet=4.0)
                with BuildSketch(Plane.XY.offset(z_groove + bead + 0.1)):
                    _sketch_contoured_footprint(stacks, inner_extra - 0.2, waist_fillet=4.0)
                loft(ruled=True)
            insert(groove_bp.part, mode=Mode.SUBTRACT)

        # 4. 45° internal lead-in chamfer around the skirt mouth for effortless snap-on entry
        lead_in = min(1.5, skirt_wall * 0.45, skirt_h * 0.3)
        if lead_in > 0.15:
            overshoot = 0.2
            with BuildPart(mode=Mode.PRIVATE) as lead_bp:
                with BuildSketch(Plane.XY.offset(top_z - lead_in)):
                    _sketch_contoured_footprint(stacks, inner_extra, waist_fillet=4.0)
                with BuildSketch(Plane.XY.offset(top_z + overshoot)):
                    _sketch_contoured_footprint(stacks, inner_extra + lead_in + overshoot, waist_fillet=4.0)
                loft()
            insert(lead_bp.part, mode=Mode.SUBTRACT)

        # 5. Short 4 mm inner anti-warp alignment ring per tower (sandwiches C-sleeve into snap bead)
        if lid.inner_align_lip:
            align_h = min(4.0, skirt_h - 1.5)
            align_wall = 2.0
            for s in stacks:
                r_align_out = s.well_od / 2.0 - max(0.35, lid.clearance + 0.1)
                r_align_in = max(4.0, r_align_out - align_wall)
                with BuildSketch(Plane.XY.offset(cap_top_h - 0.2)):
                    with Locations((s.cx, s.cy)):
                        Circle(r_align_out)
                        Circle(r_align_in, mode=Mode.SUBTRACT)
                extrude(amount=align_h + 0.2)

                # 45° lead-in chamfer on top of inner alignment ring
                a_lead = min(1.0, align_wall * 0.45)
                az_top = cap_top_h + align_h
                with BuildPart(mode=Mode.PRIVATE) as a_bevel:
                    with BuildSketch(Plane.XY.offset(az_top - a_lead)):
                        with Locations((s.cx, s.cy)):
                            Circle(r_align_out + 2.0)
                            Circle(r_align_out, mode=Mode.SUBTRACT)
                    with BuildSketch(Plane.XY.offset(az_top + 0.2)):
                        with Locations((s.cx, s.cy)):
                            Circle(r_align_out + 2.0)
                            Circle(r_align_out - a_lead - 0.2, mode=Mode.SUBTRACT)
                    loft()
                insert(a_bevel.part, mode=Mode.SUBTRACT)

        # 6. Optional vertical flexure slots around outer skirt for rigid-filament snap compliance
        if bead > 0.05 and lid.flexure_slots:
            slot_w = 1.6
            slot_z0 = cap_top_h + 1.2
            slot_h = top_z - slot_z0 + 0.5
            for s in stacks:
                r_mid = s.well_od / 2.0 + inner_extra + skirt_wall / 2.0
                for deg in (30.0, 90.0, 150.0, 210.0, 330.0):
                    rad = math.radians(deg)
                    px = s.cx + r_mid * math.cos(rad)
                    py = s.cy + r_mid * math.sin(rad)
                    # Skip slots that would cut into an adjacent tower's waist
                    near_other = any(
                        other is not s
                        and math.hypot(px - other.cx, py - other.cy) < (other.well_od / 2.0 + outer_extra + 3.0)
                        for other in stacks
                    )
                    if near_other:
                        continue
                    with BuildSketch(Plane.XY.offset(slot_z0)):
                        with Locations((px, py)):
                            Rectangle(skirt_wall * 2.5, slot_w, rotation=deg)
                    extrude(amount=slot_h, mode=Mode.SUBTRACT)

    assert cap_bp.part is not None, "Failed to generate outer cap lid"
    return cap_bp.part


def _create_inner_plug_lid_for_well(
    well_od: float,
    params: RcTireCaddyParams,
) -> Part:
    """Build an individual inner-plug press-fit lid with compliant snap fingers."""
    lay = params.layout
    sup = params.support
    lid = params.lid

    well_r = well_od / 2.0
    max_flange = min(sup.wall_thickness - 0.25, lay.shared_wall_thickness / 2.0 - 0.25)
    cap_r = well_r + max(1.2, max_flange)
    cap_h = 3.2
    plug_r_out = well_r - lid.clearance
    plug_wall = 2.4
    plug_r_in = max(4.0, plug_r_out - plug_wall)
    plug_h = lid.skirt_depth
    top_z = cap_h + plug_h

    # Printed upside-down (flat top face on Z=0, plug skirt rising to Z=cap_h+plug_h)
    with BuildPart(mode=Mode.PRIVATE) as lid_bp:
        tab_w = 20.0
        tab_len = 7.0
        with BuildSketch(Plane.XY):
            Circle(cap_r)
            with Locations((0.0, -(cap_r + tab_len * 0.35))):
                RectangleRounded(tab_w, tab_len + 8.0, 3.0)
        extrude(amount=cap_h)

        bot_edges = lid_bp.faces().sort_by(Axis.Z)[0].edges()
        if bot_edges:
            chamfer(bot_edges, length=0.8)

        with BuildSketch(Plane.XY.offset(cap_h - 0.2)):
            Circle(plug_r_out)
            Circle(plug_r_in, mode=Mode.SUBTRACT)
        extrude(amount=plug_h + 0.2)

        # Matching 45° external snap bump on the compliant plug fingers
        if lid.snap_bead > 0.05 and plug_h >= 5.5:
            b_h = min(lid.snap_bead * 0.65, 0.6)
            z_bump = cap_h + min(3.5, plug_h * 0.45)
            with BuildPart(mode=Mode.PRIVATE) as bump_bp:
                with BuildSketch(Plane.XY.offset(z_bump - b_h)):
                    Circle(plug_r_out)
                    Circle(plug_r_in, mode=Mode.SUBTRACT)
                with BuildSketch(Plane.XY.offset(z_bump)):
                    Circle(plug_r_out + b_h)
                    Circle(plug_r_in, mode=Mode.SUBTRACT)
                with BuildSketch(Plane.XY.offset(z_bump + b_h)):
                    Circle(plug_r_out)
                    Circle(plug_r_in, mode=Mode.SUBTRACT)
                loft(ruled=True)
            insert(bump_bp.part)

        lead_in = min(1.4, plug_wall * 0.55, plug_h * 0.3)
        if lead_in > 0.15:
            overshoot = 0.2
            with BuildPart(mode=Mode.PRIVATE) as plug_bevel:
                with BuildSketch(Plane.XY.offset(top_z - lead_in)):
                    Circle(plug_r_out + 2.0)
                    Circle(plug_r_out, mode=Mode.SUBTRACT)
                with BuildSketch(Plane.XY.offset(top_z + overshoot)):
                    Circle(plug_r_out + 2.0)
                    Circle(plug_r_out - lead_in - overshoot, mode=Mode.SUBTRACT)
                loft()
            insert(plug_bevel.part, mode=Mode.SUBTRACT)

        slot_w = 1.8
        slot_h = max(3.0, plug_h - 1.2)
        for deg in (0.0, 90.0, 180.0, 270.0):
            with BuildSketch(Plane.XY.offset(top_z - slot_h)):
                with Locations((0.0, 0.0)):
                    Rectangle(2.0 * (plug_r_out + 3.0), slot_w, rotation=deg)
            extrude(amount=slot_h + 1.0, mode=Mode.SUBTRACT)

    assert lid_bp.part is not None, "Failed to generate inner-plug lid"
    return lid_bp.part


def _create_top_retention_cap(params: RcTireCaddyParams) -> Part:
    """Build a 3-lobe scalloped M4/M5 retention knob that fits inside a 2.2\" wheel dish."""
    sup = params.support
    rod_d, nut_af, nut_depth = ROD_SPECS[sup.support_style]
    hole_r = (rod_d + sup.rod_clearance) / 2.0

    cap_h = max(12.0, nut_depth + 8.0)
    core_r = 12.0
    lobe_offset = 6.5
    lobe_r = 7.2
    chamfer_len = 1.0

    with BuildPart(mode=Mode.PRIVATE) as cap_bp:
        with BuildSketch(Plane.XY):
            Circle(core_r)
            with PolarLocations(radius=lobe_offset, count=3):
                Circle(lobe_r)
            fillet(vertices(), radius=2.5)
        extrude(amount=cap_h)

        outer_top = cap_bp.faces().sort_by(Axis.Z)[-1].edges()
        outer_bot = cap_bp.faces().sort_by(Axis.Z)[0].edges()
        chamfer(outer_top, length=chamfer_len)
        chamfer(outer_bot, length=chamfer_len)

        with BuildSketch(Plane.XY):
            Circle(hole_r)
        extrude(amount=cap_h + 1.0, mode=Mode.SUBTRACT)

        with BuildSketch(Plane.XY.offset(cap_h)):
            RegularPolygon(radius=nut_af / math.sqrt(3.0), side_count=6)
        extrude(amount=-nut_depth, mode=Mode.SUBTRACT)

    assert cap_bp.part is not None, "Failed to generate top retention cap"
    return cap_bp.part


def _create_spindle_post(
    post_d: float,
    stack_h: float,
    base_z: float,
    clip_hole: bool,
    clip_hole_d: float,
) -> Part:
    """Build a single integral vertical center spindle post with tapered tip and optional R-clip hole."""
    post_r = post_d / 2.0
    tip_h = min(5.0, max(2.0, post_d * 0.8))
    tip_top_r = min(post_r * 0.45, 1.0)
    clip_margin_above_stack = 2.5
    clip_min_below_tip = max(4.5, clip_hole_d * 2.2)

    if clip_hole:
        clip_z = base_z + stack_h + clip_margin_above_stack
        cyl_top_z = clip_z + clip_min_below_tip
    else:
        clip_z = 0.0
        cyl_top_z = base_z + stack_h

    tip_top_z = cyl_top_z + tip_h
    cyl_h = cyl_top_z - base_z

    with BuildPart(mode=Mode.PRIVATE) as post_bp:
        with BuildSketch(Plane.XY.offset(base_z - 0.5)):
            Circle(post_r)
        extrude(amount=cyl_h + 0.5)

        with BuildSketch(Plane.XY.offset(cyl_top_z)):
            Circle(post_r)
        with BuildSketch(Plane.XY.offset(tip_top_z)):
            Circle(tip_top_r)
        loft()

        if clip_hole and clip_hole_d > 0.0:
            hole_r = min(clip_hole_d / 2.0, post_r * 0.72)
            with BuildSketch(Plane.XZ.offset(-post_r - 1.0)):
                with Locations((0.0, clip_z)):
                    Circle(hole_r)
            extrude(amount=2.0 * (post_r + 1.0), mode=Mode.SUBTRACT)

    assert post_bp.part is not None, "Failed to generate spindle post"
    return post_bp.part


def _build_caddy_body(
    params: RcTireCaddyParams,
    stacks: list[_StackSpec],
    outer_x: float,
    outer_y: float,
    gx: int,
    gy: int,
    pad_extra_r: float,
) -> Part:
    """Build the main caddy body solid."""
    sup = params.support
    lid = params.lid
    gf = params.gridfinity_base
    bp = params.base
    tf = params.test_fit

    use_gridfinity = (gf is not None) and not tf.enabled
    is_sleeve = sup.support_style == "c_sleeve"
    use_inner_plug = _uses_inner_plug_lid(params, stacks)

    base_z = GRIDFINITY_FOOT_HEIGHT if use_gridfinity else 0.0
    rim_h = 0.0 if (tf.enabled or is_sleeve) else bp.rim_height
    floor_top_z = base_z + bp.base_thickness
    rim_top_z = floor_top_z + rim_h

    with BuildPart() as caddy:
        # 1. Optional Gridfinity modular base feet (z = 0 -> 4.75 mm)
        if use_gridfinity and gf is not None:
            insert(create_gridfinity_base(gf, grid_x=gx, grid_y=gy))

        # 2. Main base slab: Gridfinity rectangle OR form-fitting contoured circles
        with BuildSketch(Plane.XY.offset(base_z)):
            if use_gridfinity:
                RectangleRounded(outer_x, outer_y, GRIDFINITY_CORNER_RADIUS)
            elif tf.enabled:
                Circle(outer_x / 2.0)
            else:
                _sketch_contoured_footprint(stacks, pad_extra_r, waist_fillet=5.0)
        extrude(amount=bp.base_thickness + rim_h)

        # 3. Anti-elephant's-foot bottom perimeter chamfer (flat/contoured base only)
        if not use_gridfinity and bp.bottom_chamfer > 0.0:
            bot_chamfer = min(bp.bottom_chamfer, bp.base_thickness * 0.4)
            if bot_chamfer > 0.05:
                bot_edges = caddy.faces().sort_by(Axis.Z)[0].edges()
                if bot_edges:
                    chamfer(bot_edges, length=bot_chamfer)

        # 4. Recessed circular tire wells (center-rod modes with rim_height > 0)
        if rim_h > 0.05:
            lead_in = min(1.2, rim_h * 0.4)
            for s in stacks:
                well_r = s.well_od / 2.0
                with BuildSketch(Plane.XY.offset(floor_top_z)):
                    with Locations((s.cx, s.cy)):
                        Circle(well_r)
                extrude(amount=rim_h + 0.5, mode=Mode.SUBTRACT)

                if lead_in > 0.05:
                    overshoot = 0.2
                    with BuildPart(mode=Mode.PRIVATE) as well_bevel:
                        with BuildSketch(Plane.XY.offset(rim_top_z - lead_in)):
                            with Locations((s.cx, s.cy)):
                                Circle(well_r)
                        with BuildSketch(Plane.XY.offset(rim_top_z + overshoot)):
                            with Locations((s.cx, s.cy)):
                                Circle(well_r + lead_in + overshoot)
                        loft()
                    insert(well_bevel.part, mode=Mode.SUBTRACT)

        # 5. Optional 12 mm wheel-hex centering bosses at each stack floor
        hex_top_z = floor_top_z
        if sup.hex_seat and sup.hex_seat_height > 0.0:
            hex_circum_r = sup.hex_flat_size / math.sqrt(3.0)
            hex_chamfer = min(0.6, sup.hex_seat_height * 0.25)
            hex_top_z = floor_top_z + sup.hex_seat_height
            for s in stacks:
                with BuildPart(mode=Mode.PRIVATE) as hex_bp:
                    with BuildSketch(Plane.XY.offset(floor_top_z - 0.5)):
                        with Locations((s.cx, s.cy)):
                            RegularPolygon(radius=hex_circum_r, side_count=6)
                    extrude(amount=sup.hex_seat_height + 0.5)
                    if hex_chamfer > 0.05:
                        top_e = hex_bp.faces().sort_by(Axis.Z)[-1].edges()
                        if top_e:
                            chamfer(top_e, length=hex_chamfer)
                insert(hex_bp.part)

        # 6. Tire support structure: C-sleeve, printed post, or M4/M5 threaded rod
        if is_sleeve:
            sleeve_heights: list[float] = []
            max_sleeve_h = 0.0
            for s, sh in zip(stacks, _sleeve_heights(stacks, params)):
                sleeve_heights.append(sh)
                max_sleeve_h = max(max_sleeve_h, sh)
                sleeve_solid = _create_c_sleeve(
                    stack=s,
                    sleeve_h=sh,
                    base_z=floor_top_z,
                    sup=sup,
                    lid=lid,
                    use_inner_plug=use_inner_plug,
                )
                insert(Pos(s.cx, s.cy, 0.0) * sleeve_solid)

            if len(stacks) > 1:
                for s in stacks:
                    with BuildSketch(Plane.XY.offset(floor_top_z)):
                        with Locations((s.cx, s.cy)):
                            Circle(s.well_od / 2.0)
                    extrude(amount=max_sleeve_h + 1.0, mode=Mode.SUBTRACT)

            # Subtract lightening cutouts after unioning sleeves so shared-wall cutouts punch cleanly through
            _subtract_sleeve_cutouts(stacks, sleeve_heights, floor_top_z, params)
        elif sup.support_style == "printed_post":
            for s in stacks:
                post_solid = _create_spindle_post(
                    post_d=sup.post_diameter,
                    stack_h=s.stack_height,
                    base_z=floor_top_z,
                    clip_hole=sup.clip_hole,
                    clip_hole_d=sup.clip_hole_diameter,
                )
                insert(Pos(s.cx, s.cy, 0.0) * post_solid)
        else:
            rod_d, nut_af, nut_depth = ROD_SPECS[sup.support_style]
            hole_r = (rod_d + sup.rod_clearance) / 2.0
            eff_nut_depth = min(nut_depth, max(2.0, bp.base_thickness - 2.0))
            nut_top_z = base_z + eff_nut_depth
            nut_circum_r = nut_af / math.sqrt(3.0)

            for s in stacks:
                with BuildSketch(Plane.XY.offset(-0.5)):
                    with Locations((s.cx, s.cy)):
                        Circle(hole_r)
                extrude(amount=hex_top_z + 1.5, mode=Mode.SUBTRACT)

                with BuildSketch(Plane.XY.offset(-0.5)):
                    with Locations((s.cx, s.cy)):
                        RegularPolygon(radius=nut_circum_r, side_count=6)
                extrude(amount=nut_top_z + 0.5, mode=Mode.SUBTRACT)

    assert caddy.part is not None, "Failed to generate RC tire caddy"
    return caddy.part


def create(params: RcTireCaddyParams) -> Part | dict[str, Part]:
    """Build the RC Tire Storage Caddy, lid/knob only, or the caddy with its lids or knobs beside it."""
    sup = params.support
    lid = params.lid
    tf = params.test_fit

    stacks, outer_x, outer_y, gx, gy, pad_extra_r = _resolve_layout(params)
    use_inner_plug = _uses_inner_plug_lid(params, stacks)

    # Lid / retention knob only
    if not tf.enabled and lid.output == "lid":
        if sup.support_style == "c_sleeve":
            if not use_inner_plug:
                return _create_outer_cap_lid(stacks, params)
            rear_od, _, front_od, _ = resolve_tire_dimensions(params.tire)
            if params.layout.arrangement == "fronts_only" or (
                params.layout.arrangement == "by_axle" and lid.lid_target == "front"
            ):
                well_od = front_od + params.tire.radial_clearance
            else:
                well_od = rear_od + params.tire.radial_clearance
            return _create_inner_plug_lid_for_well(well_od, params)
        if sup.support_style in ROD_SPECS:
            return _create_top_retention_cap(params)

    caddy_body = _build_caddy_body(params, stacks, outer_x, outer_y, gx, gy, pad_extra_r)

    wants_both = (lid.output == "both") and (sup.support_style in ("c_sleeve", "m4_rod", "m5_rod"))
    if not wants_both:
        return caddy_body

    caddy_bb = caddy_body.bounding_box()
    parts: dict[str, Part] = {"Caddy": caddy_body}

    if sup.support_style == "c_sleeve":
        if not use_inner_plug:
            # Single unified outer-skirt cap laid out cleanly in front of the caddy (-Y)
            outer_cap = _create_outer_cap_lid(stacks, params)
            cbb = outer_cap.bounding_box()
            ly = caddy_bb.min.Y - lid.bed_gap - cbb.max.Y
            parts["Lid"] = Pos(0.0, ly, 0.0) * outer_cap
        else:
            # Individual inner-plug lids laid out in front of the caddy (-Y)
            lids = [_create_inner_plug_lid_for_well(s.well_od, params) for s in stacks]
            lid_widths = [p.bounding_box().size.X for p in lids]
            gap = max(6.0, lid.bed_gap * 0.75)
            total_w = sum(lid_widths) + (len(lids) - 1) * gap
            x_cur = -total_w / 2.0
            for i, (lid_part, lw) in enumerate(zip(lids, lid_widths), start=1):
                lbb = lid_part.bounding_box()
                lx = x_cur + lw / 2.0
                ly = caddy_bb.min.Y - lid.bed_gap - lbb.max.Y
                parts["Lid" if len(lids) == 1 else f"Lid {i}"] = Pos(lx, ly, 0.0) * lid_part
                x_cur += lw + gap
    else:
        knob_proto = _create_top_retention_cap(params)
        kbb = knob_proto.bounding_box()
        kw = kbb.size.X
        gap = max(8.0, lid.bed_gap * 0.75)
        total_w = len(stacks) * kw + (len(stacks) - 1) * gap
        x_cur = -total_w / 2.0
        for i in range(1, len(stacks) + 1):
            kx = x_cur + kw / 2.0
            ky = caddy_bb.min.Y - lid.bed_gap - kbb.max.Y
            parts["Knob" if len(stacks) == 1 else f"Knob {i}"] = Pos(kx, ky, 0.0) * knob_proto
            x_cur += kw + gap

    for name, part in parts.items():
        part.label = name
    return parts


def export_filename(params: RcTireCaddyParams) -> str:
    """Return standardized lowercase filename stem (without extension) for exports."""
    tire = params.tire
    lay = params.layout
    sup = params.support
    lid = params.lid
    gf = params.gridfinity_base
    tf = params.test_fit

    profile_tag = {
        "buggy_2wd_carpet_slim": "2wd_carpet",
        "buggy_2wd_carpet_wide": "2wd_wide",
        "buggy_4wd_carpet": "4wd_carpet",
        "buggy_2wd_dirt": "2wd_dirt",
        "stadium_truck": "st_truck",
        "custom": f"custom_{tire.rear_od:g}x{tire.rear_width:g}mm",
    }[tire.tire_profile]

    if tf.enabled:
        suffix = f"_with_{lid.style}" if (lid.output == "both" and sup.support_style == "c_sleeve") else ""
        return f"rc_tire_caddy_{profile_tag}_{sup.support_style}_test_fit{suffix}"

    if lid.output == "lid":
        if sup.support_style == "c_sleeve":
            if lid.style == "outer_cap":
                return f"rc_tire_caddy_{profile_tag}_outer_cap_lid"
            size_tag = (
                "front"
                if (lay.arrangement == "fronts_only" or (lay.arrangement == "by_axle" and lid.lid_target == "front"))
                else "rear"
            )
            return f"rc_tire_caddy_{profile_tag}_{size_tag}_inner_plug_lid"
        if sup.support_style in ROD_SPECS:
            return f"rc_tire_caddy_{sup.support_style}_top_knob"

    if lay.arrangement == "per_set":
        cap_tag = f"{lay.sets}sets"
    elif lay.arrangement == "by_axle":
        cap_tag = f"{lay.sets}sets_axle"
    elif lay.arrangement == "rears_only":
        cap_tag = f"{lay.stacks}x{lay.tires_per_stack}rears"
    else:
        cap_tag = f"{lay.stacks}x{lay.tires_per_stack}fronts"

    style_tag = sup.support_style
    if gf is not None:
        _, _, _, gx, gy, _ = _resolve_layout(params)
        base_tag = f"gf{gx}x{gy}"
    else:
        base_tag = "contoured"

    both_tag = "_with_lid" if (lid.output == "both" and sup.support_style in ("c_sleeve", "m4_rod", "m5_rod")) else ""
    return f"rc_tire_caddy_{profile_tag}_{cap_tag}_{style_tag}_{base_tag}{both_tag}"


if __name__ == "__main__":
    from slidercad import main

    main()
