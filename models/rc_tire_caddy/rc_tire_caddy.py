"""Stacking towers with a locking lid for 1/10 RC buggy and truck tires."""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass
from typing import Literal, Optional

from build123d import *

from slidercad import export_layout, group, param, register_libraries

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
        description="Extra height above the tires; a lid reaches 3.5 mm into it",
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
        when=lambda p: _lid_style(p) != "twist_lock",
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
        description="Sleeve height as a fraction of the tire stack",
        min=0.35,
        max=1.05,
        step=0.05,
        when={"support_style": "c_sleeve", "lid.style": "none"},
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
    edge_thickening: float = param(
        2.5,
        label="Opening Edge Thickening",
        description="How much the wall swells toward the front edges, which keeps a tall sleeve steady while it prints",
        unit="mm",
        min=0.0,
        max=4.0,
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
        8,
        label="Columns per Tower",
        description="Columns of cutouts spread around each tower",
        min=1,
        max=lambda p: min(24, max_cutout_columns(p)),
        step=1,
        when=lambda p: p.cutouts.shape != "honeycomb" and cutouts_fit(p),
    )
    rows: Optional[int] = param(
        None,
        label="Vertical Tiers",
        description="Levels of cutouts, separated by solid rings; too few leave tall ribs that wobble while printing",
        min=lambda p: min_cutout_rows(p),
        max=lambda p: min(16, max_cutout_rows(p)),
        step=1,
        when=lambda p: p.cutouts.shape != "honeycomb" and cutouts_fit(p),
    )
    width: float = param(
        12.0,
        label="Cutout Width",
        description="Narrowed when needed to keep solid ribs; for honeycomb it also sets how many fit",
        unit="mm",
        min=3.0,
        max=lambda p: min(28.0, max_cutout_width(p)),
        step=0.1,
        when=lambda p: cutouts_fit(p),
    )
    rib_height: float = param(
        4.0,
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
        description="Solid band above the cutouts",
        unit="mm",
        min=lambda p: max(2.0, _lid_band(p)),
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
        when=lambda p: cutouts_fit(p) and towers_share_wall(p),
    )


@dataclass
class LidParams:
    """How the lid locks on and how tightly it fits."""

    style: Literal["twist_lock", "slide_lock", "none"] = param(
        "twist_lock",
        label="Lid Style",
        description="Twist lock is a round lid per tower; slide lock is one lid over all towers, if they are equally tall",
    )
    clearance: float = param(
        0.25,
        label="Lid Fit Clearance",
        description="Gap on each side between lid and sleeve; smaller fits tighter",
        unit="mm",
        min=0.1,
        max=0.6,
        step=0.05,
        when={"style": ["twist_lock", "slide_lock"]},
    )
    lock_depth: float = param(
        1.8,
        description="How far the rim sticks out for the lid to hook under",
        unit="mm",
        min=1.4,
        max=2.6,
        step=0.1,
        when={"style": ["twist_lock", "slide_lock"]},
    )
    click: float = param(
        0.2,
        label="Click Strength",
        description="Overlap of the bumps that click as the lid locks; 0 holds by the lugs' wedge alone",
        unit="mm",
        min=0.0,
        max=0.5,
        step=0.05,
        when=lambda p: _lid_style(p) == "twist_lock",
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
    lid: LidParams = group(LidParams, when={"support.support_style": "c_sleeve"})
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


def _lid_style(params: RcTireCaddyParams) -> str:
    """Return the lid style as built: one slide-lock lid cannot cover towers of different heights."""
    if params.support.support_style != "c_sleeve":
        return "none"
    if params.lid.style == "slide_lock" and not params.test_fit.enabled:
        if len({round(height, 1) for _, height, _ in _build_stack_specs(params)}) > 1:
            return "twist_lock"
    return params.lid.style


# Lid plate, the ring under it that backs up the sleeve, and the skirt around the rim (mm)
_LID_PLATE = 3.0
_LID_RING_H = 3.5
_LID_RING_W = 2.0
_SKIRT_WALL = 1.6
# Height of the rim's upright edge; its underside slopes back to the sleeve at 45 degrees below that (mm)
_RIM_EDGE = 1.6
# Height of the upright inner face of a lid lug (mm)
_LUG_FACE = 2.2
# How far back from each edge of the opening the wall starts to thicken (degrees)
_EDGE_BLEND = 40.0
# Twist lock: lugs sit on a 60 degree pitch, each this far either side of its center (degrees)
_LUG_PITCH = 60.0
_LUG_HALF = 11.0
# Where a lid lug stops, and the width of the stop (degrees past the lug's end)
_STOP_GAP = 0.3
_STOP_WIDTH = 2.4
# How far a stop ends above the bottom of the skirt (mm)
_STOP_RECESS = 0.4
# How much each lid lug tightens from its leading to its trailing end (mm)
_CAM_RISE = 0.6
# Click bumps: radius, clearance to the facing wall (mm), and angle on the sleeve and lid lugs (degrees)
_BUMP_R = 1.4
_BUMP_GAP = 0.1
_BUMP_SLEEVE_ANGLE = 8.0
_BUMP_LID_ANGLE = 6.0
# Slide lock: latch tongue width, length and slot, the tooth under it, and the pull tab past the lid's edge (mm)
_TONGUE_W = 18.0
_TONGUE_L = 38.0
_TONGUE_SLOT = 1.2
_TOOTH_H = 3.0
_TAB = 4.0


@dataclass(frozen=True)
class _LidFit:
    """Dimensions the sleeve rim and the lid share, measured out from the sleeve or down from its rim."""

    lock: float
    gap: float
    lug_gap: float
    wedge_gap: float
    bump: float

    @property
    def pocket(self) -> float:
        """Inside of the skirt, out from the sleeve."""
        return self.lock + self.gap

    @property
    def depth(self) -> float:
        """How far the skirt reaches below the rim."""
        return _RIM_EDGE + self.lock + self.wedge_gap - self.lug_gap + _LUG_FACE


def _lid_fit(params: RcTireCaddyParams) -> _LidFit:
    """Return the fit between the sleeve rim and the lid."""
    lid = params.lid
    if _lid_style(params) == "slide_lock":
        return _LidFit(lid.lock_depth, lid.clearance, lid.clearance + 0.1, lid.clearance - 0.1, 0.0)
    # The bumps only meet each other, so the lugs stand clear of the bump on the sleeve
    bump = _BUMP_GAP + lid.click if lid.click > 0.0 else 0.0
    lug_gap = max(lid.clearance + 0.2, bump + 0.05)
    # Leaves the tight end of the cam just clear of the sleeve's lug
    wedge_gap = max(lid.clearance + 0.1, _CAM_RISE / 2.0 + 0.02)
    return _LidFit(lid.lock_depth, lid.clearance, lug_gap, wedge_gap, bump)


def _lid_band(params: RcTireCaddyParams) -> float:
    """Return the height of solid sleeve the lid needs below the rim."""
    if _lid_style(params) == "none":
        return 0.0
    fit = _lid_fit(params)
    return math.ceil(fit.depth - _STOP_RECESS + fit.lock)  # down to where the slope under a stop meets the wall


def _base_overhang(params: RcTireCaddyParams) -> float:
    """Return how far the base reaches beyond the sleeve bores."""
    if params.support.support_style != "c_sleeve":
        return 3.0 + (0.0 if params.gridfinity_base is not None else params.base.base_margin)
    foot = max(params.support.root_gusset, params.support.edge_thickening)
    margin = 0.0 if params.gridfinity_base is not None else params.base.base_margin
    return params.support.wall_thickness + foot + margin


def _lid_overhang(params: RcTireCaddyParams) -> float:
    """Return how far the lid reaches beyond the sleeve bores: flush with the base where that is wide enough."""
    return max(_base_overhang(params), params.support.wall_thickness + _lid_fit(params).pocket + _SKIRT_WALL)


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
    tf = params.test_fit

    is_sleeve = sup.support_style == "c_sleeve"
    pad_extra_r = _base_overhang(params)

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
    if _lid_style(params) == "twist_lock":
        bore_gap = 2.0 * _lid_overhang(params) + 0.6  # room to turn each lid beside its neighbor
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


def _ring_sector(profile: list[tuple[float, float]], start: float, end: float) -> Part:
    """Revolve an (r, z) profile about Z from ``start`` to ``end`` degrees."""
    with BuildPart(mode=Mode.PRIVATE) as sector:
        with BuildSketch(Plane.XZ):
            Polygon(*profile, align=None)
        revolve(axis=Axis.Z, revolution_arc=end - start)
    return Rot(0.0, 0.0, start) * sector.part


def _twist_lug_angles(opening_deg: float) -> list[float]:
    """Return the centers of the sleeve's lugs: the 60 degree pattern that fits the most of them on the C."""
    lo = -90.0 + opening_deg / 2.0 + 1.0
    hi = 270.0 - opening_deg / 2.0 - 1.0
    patterns = [[phase + _LUG_PITCH * k for k in range(-4, 5)] for phase in (90.0, 60.0)]
    fits = [[a for a in p if a - _LUG_HALF - _STOP_WIDTH >= lo and a + _LUG_HALF <= hi] for p in patterns]
    return max(fits, key=len)


def _create_rim_features(r_out: float, params: RcTireCaddyParams, latch: bool) -> list[Part]:
    """Build what the lid hooks onto, around a rim at Z=0: twist lugs, or a flange with a gap for the latch."""
    style = _lid_style(params)
    if style == "none":
        return []
    fit = _lid_fit(params)
    r_root = r_out - 0.4
    r_tip = r_out + fit.lock
    opening = params.support.opening_angle
    # Upright edge at the rim, then a 45 degree underside that prints without support
    rim = [
        (r_root, 0.0),
        (r_tip - 0.5, 0.0),
        (r_tip, -0.5),
        (r_tip, -_RIM_EDGE),
        (r_root, -_RIM_EDGE - fit.lock - 0.4),
    ]
    if style == "slide_lock":
        jaw = opening / 2.0 + 2.5
        spans = [(-90.0 + jaw, 270.0 - jaw)]
        if latch:
            half = math.degrees(math.asin((_TONGUE_W / 2.0 + _TONGUE_SLOT + 1.0) / r_out))
            spans = [(-90.0 + jaw, 90.0 - half), (90.0 + half, 270.0 - jaw)]
        return [_ring_sector(rim, a, b) for a, b in spans]

    parts: list[Part] = []
    z_stop = _STOP_RECESS - fit.depth
    stop = [
        (r_root, -_RIM_EDGE),
        (r_tip, -_RIM_EDGE),
        (r_tip, z_stop),
        (r_root, z_stop - fit.lock - 0.4),
    ]
    for center in _twist_lug_angles(opening):
        stop_end = center - _LUG_HALF - _STOP_GAP
        parts.append(_ring_sector(rim, stop_end - _STOP_WIDTH, center + _LUG_HALF))
        parts.append(_ring_sector(stop, stop_end - _STOP_WIDTH, stop_end))
        # The wall beside the opening is too soft to click against, so only the back lugs get a bump
        if fit.bump > 0.0 and abs(center - 90.0) < 70.0:
            height = fit.depth - _RIM_EDGE
            bump = Cylinder(_BUMP_R, height, align=(Align.CENTER, Align.CENTER, Align.MAX), mode=Mode.PRIVATE)
            at = Pos(r_out + fit.bump - _BUMP_R, 0.0, -_RIM_EDGE)
            parts.append(Rot(0.0, 0.0, center + _BUMP_SLEEVE_ANGLE) * at * bump)
    return parts


def _edge_blend_offset(r_out: float, thickening: float) -> float:
    """Return how far off center to put the arc that leaves the sleeve smoothly and thickens it at the edge."""
    r_edge = r_out + thickening
    return (r_edge**2 - r_out**2) / (2.0 * (r_out - r_edge * math.cos(math.radians(_EDGE_BLEND))))


def _create_thick_edges(r_in: float, sleeve_h: float, params: RcTireCaddyParams) -> Part | None:
    """Build the wall that thickens toward the opening, from the floor at Z=0 to a shoulder just under the lid."""
    sup = params.support
    grow = sup.edge_thickening
    r_out = r_in + sup.wall_thickness
    top = sleeve_h - _lid_band(params)
    if grow < 0.2 or top < grow + 2.0:
        return None
    offset = _edge_blend_offset(r_out, grow)
    reach = 2.0 * r_out
    tip = 0.45 * sup.wall_thickness

    with BuildPart(mode=Mode.PRIVATE) as edges_bp:
        with BuildSketch(Plane.XY.offset(-0.5)):
            for side in (-1.0, 1.0):
                edge = math.radians(-90.0 + side * sup.opening_angle / 2.0)
                start = edge + side * math.radians(_EDGE_BLEND)
                sector = [(reach * math.cos(a), reach * math.sin(a)) for a in (edge, (edge + start) / 2.0, start)]
                with BuildSketch(mode=Mode.PRIVATE) as half:
                    with Locations((-offset * math.cos(start), -offset * math.sin(start))):
                        Circle(r_out + offset)
                    Circle(r_in, mode=Mode.SUBTRACT)
                    Polygon((0.0, 0.0), *sector, align=None, mode=Mode.INTERSECT)
                    ends = half.vertices().sort_by(lambda v: abs(math.atan2(v.Y, v.X) - edge) % math.tau)[:2]
                    inner, outer = sorted(ends, key=lambda v: math.hypot(v.X, v.Y))
                    fillet(inner, radius=tip)
                    outer = half.vertices().sort_by_distance((outer.X, outer.Y))[0]
                    fillet(outer, radius=tip + grow / 2.0)
                insert(half.sketch)
        extrude(amount=top + 0.5)
        # Sloped shoulder that leaves the band below the rim to the lid
        r_far = r_out + grow + 1.0
        insert(
            _ring_sector([(0.0, -0.5), (r_far, -0.5), (r_far, top - grow - 1.0), (r_out, top), (0.0, top)], 0.0, 360.0),
            mode=Mode.INTERSECT,
        )
    return edges_bp.part


def _create_c_sleeve(
    well_od: float,
    sleeve_h: float,
    base_z: float,
    params: RcTireCaddyParams,
    latch: bool,
) -> Part:
    """Build a C-sleeve tower with a root gusset, thicker edges beside the opening and a rim for the lid."""
    sup = params.support
    r_in = well_od / 2.0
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

        # 3. Thicker wall beside the opening, and the rim the lid locks onto
        edges = _create_thick_edges(r_in, sleeve_h, params)
        if edges is not None:
            insert(Pos(0.0, 0.0, base_z) * edges)
        for feature in _create_rim_features(r_out, params, latch):
            insert(Pos(0.0, 0.0, top_z) * feature)

        # 4. 45° internal lead-in at the top; small, so the slide lock's tooth has an upright wall to catch
        lead_in = min(0.8, wall_t * 0.3)
        overshoot = 0.2
        with BuildPart(mode=Mode.PRIVATE) as bevel_bp:
            with BuildSketch(Plane.XY.offset(top_z - lead_in)):
                Circle(r_in)
            with BuildSketch(Plane.XY.offset(top_z + overshoot)):
                Circle(r_in + lead_in + overshoot)
            loft()
        insert(bevel_bp.part, mode=Mode.SUBTRACT)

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
    ratio = params.support.height_ratio if _lid_style(params) == "none" else 1.0  # a lid needs the full height
    return [max(24.0, s.stack_height * ratio) for s in stacks]


def _cutouts_below_lid(params: RcTireCaddyParams) -> CutoutsParams:
    """Return the cutout settings with the top margin raised to leave the lid solid wall to lock onto."""
    cut = params.cutouts
    return dataclasses.replace(cut, top_margin=max(cut.top_margin, _lid_band(params)))


def _tier_row_limits(sleeve_h: float, cut: CutoutsParams) -> tuple[int, int]:
    """Return the fewest and most cutout tiers for a sleeve of this height (non-honeycomb).

    The fewest keeps every opening within twice its width: the ribs between taller ones wobble as they print.
    """
    pitch_h = sleeve_h - cut.bottom_margin - cut.top_margin + cut.rib_height
    most = max(1, int(pitch_h // (_MIN_CELL_H + cut.rib_height)))
    return min(most, max(1, math.ceil(pitch_h / (2.0 * cut.width + cut.rib_height)))), most


def _tier_rows(sleeve_h: float, cut: CutoutsParams) -> int:
    """Return the number of cutout tiers as built (non-honeycomb)."""
    fewest, most = _tier_row_limits(sleeve_h, cut)
    rows = cut.rows
    if rows is None:
        # Openings about a third taller than they are wide
        pitch_h = sleeve_h - cut.bottom_margin - cut.top_margin + cut.rib_height
        rows = round(pitch_h / (1.35 * cut.width + cut.rib_height))
    return max(fewest, min(rows, most))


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
            n = _tier_rows(sleeve_h, cut)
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
        n_est = _tier_rows(sleeve_h, cut)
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


def _cutout_layout(p: RcTireCaddyParams) -> tuple[list[_StackSpec], list[float], CutoutsParams]:
    """Return the towers, sleeve heights and settings the cutouts are planned with."""
    stacks = _resolve_layout(p)[0]
    return stacks, _sleeve_heights(stacks, p), _cutouts_below_lid(p)


def cutouts_fit(p: RcTireCaddyParams) -> bool:
    """Return whether the tallest sleeve leaves room for cutouts between the top and bottom margins.

    The margins stay shown either way, so lowering them is always possible (arithmetic only).
    """
    _, heights, cut = _cutout_layout(p)
    return max(heights) - cut.top_margin - cut.bottom_margin >= _MIN_CUTOUT_BAND


def towers_share_wall(p: RcTireCaddyParams) -> bool:
    """Return whether any two towers stand close enough to share a wall (arithmetic only)."""
    return bool(_shared_wall_pairs(_resolve_layout(p)[0], p.support.wall_thickness)[0])


def max_cutout_width(p: RcTireCaddyParams) -> float:
    """Return the setting that builds the widest cutout; wider settings only narrow it (arithmetic only)."""
    stacks, heights, cut = _cutout_layout(p)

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
    stacks, heights, cut = _cutout_layout(p)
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


def min_cutout_rows(p: RcTireCaddyParams) -> int:
    """Return the fewest tiers any sleeve takes; fewer are raised to this (arithmetic only)."""
    _, heights, cut = _cutout_layout(p)
    return min(_tier_row_limits(h, cut)[0] for h in heights)


def max_cutout_rows(p: RcTireCaddyParams) -> int:
    """Return the most tiers the tallest sleeve holds; more are ignored (arithmetic only)."""
    _, heights, cut = _cutout_layout(p)
    return max(_tier_row_limits(h, cut)[1] for h in heights)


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
    cut = _cutouts_below_lid(params)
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
                from_edge = 180.0 - sup.opening_angle / 2.0 - abs(theta - 90.0)
                extra = sup.edge_thickening if from_edge < _EDGE_BLEND else 0.0
                tool = _get_tool(wall_t + extra + 3.0, eff_w, tier_h, r_in - 1.5)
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


def _create_twist_lid(well_od: float, params: RcTireCaddyParams) -> Part:
    """Build a round lid, locked on a rim at Z=0, whose lugs wedge it down as it turns clockwise."""
    fit = _lid_fit(params)
    r_in = well_od / 2.0
    r_out = r_in + params.support.wall_thickness
    r_lid = r_in + _lid_overhang(params)
    r_pocket = r_out + fit.pocket
    # The ring keeps the sleeve from bending in off the lugs, but gives it room to click past the bumps
    r_ring = r_in - max(fit.gap, params.lid.click) - 0.05
    depth = fit.depth
    r_lug = r_out + fit.lug_gap

    lug_profile = [
        (r_lug, 0.0),
        (r_pocket + 0.4, 0.0),
        (r_pocket + 0.4, -depth),
        (r_lug + 0.5, -depth),
        (r_lug, -depth + 0.5),
    ]
    with BuildPart(mode=Mode.PRIVATE) as lug_bp:
        insert(_ring_sector(lug_profile, -_LUG_HALF, _LUG_HALF))
        if fit.bump > 0.0:
            bump = Cylinder(_BUMP_R, depth, align=(Align.CENTER, Align.CENTER, Align.MAX), mode=Mode.PRIVATE)
            insert(Rot(0.0, 0.0, _BUMP_LID_ANGLE) * Pos(r_out + _BUMP_GAP + _BUMP_R, 0.0, 0.0) * bump)
        # A cone set off to the side leaves a wedge gap that closes toward the lug's trailing end
        r_cone = r_out + _RIM_EDGE + fit.lock + fit.wedge_gap
        shift = _CAM_RISE / 2.0 / math.sin(math.radians(_LUG_HALF))
        top_center = (Align.CENTER, Align.CENTER, Align.MAX)
        cone = Cone(r_cone - depth - 1.0, r_cone, depth + 1.0, align=top_center, mode=Mode.PRIVATE)
        insert(Pos(0.0, -shift, 0.0) * cone, mode=Mode.SUBTRACT)

    body = [
        (0.0, 0.0),
        (r_ring - _LID_RING_W, 0.0),
        (r_ring - _LID_RING_W, -_LID_RING_H),
        (r_ring - 0.8, -_LID_RING_H),
        (r_ring, -_LID_RING_H + 0.8),
        (r_ring, 0.0),
        (r_pocket, 0.0),
        (r_pocket, -depth),
        (r_lid, -depth),
        (r_lid, _LID_PLATE - 0.8),
        (r_lid - 0.8, _LID_PLATE),
        (0.0, _LID_PLATE),
    ]
    first = _twist_lug_angles(params.support.opening_angle)[0]
    with BuildPart(mode=Mode.PRIVATE) as lid_bp:
        insert(_ring_sector(body, 0.0, 360.0))
        for k in range(round(360.0 / _LUG_PITCH)):
            insert(Rot(0.0, 0.0, first + k * _LUG_PITCH) * lug_bp.part)
        # Shallow flutes to grip while turning it
        with BuildSketch(Plane.XY.offset(-depth)):
            with PolarLocations(r_lid + 2.5 - 0.6, 24, start_angle=first + 7.5):
                Circle(2.5)
        extrude(amount=depth + _LID_PLATE, mode=Mode.SUBTRACT)

    assert lid_bp.part is not None, "Failed to generate twist-lock lid"
    return lid_bp.part


def _latch_towers(stacks: list[_StackSpec]) -> list[_StackSpec]:
    """Return the towers that carry a slide-lock latch: the two ends of the back row."""
    back = max(s.cy for s in stacks)
    row = sorted((s for s in stacks if s.cy > back - 1.0), key=lambda s: s.cx)
    return row if len(row) == 1 else [row[0], row[-1]]


def _slide_travel(r_out: float, fit: _LidFit) -> float:
    """Return how far back a slide-lock lid drops on, so its lips miss the flange."""
    return math.sqrt((r_out + fit.pocket) ** 2 - (r_out + fit.lug_gap) ** 2) + 1.0


def _create_slide_lid(stacks: list[_StackSpec], params: RcTireCaddyParams) -> Part:
    """Build one lid over all towers, locked on rims at Z=0.

    It drops on behind the caddy and slides forward: lips around the back hook under the flange, and a
    tooth on each latch tongue drops inside the back wall.
    """
    fit = _lid_fit(params)
    wall_t = params.support.wall_thickness
    overhang = _lid_overhang(params)
    depth = fit.depth
    travel = max(_slide_travel(s.well_od / 2.0 + wall_t, fit) for s in stacks)
    snug = fit.gap - 0.1  # the back wall of the pocket sits closer, so the latched lid does not rattle
    latches = _latch_towers(stacks)

    def _slot(r: float) -> None:
        """Draw a tower's outline swept over the slide, in the lid's frame."""
        for s in stacks:
            with Locations((s.cx, s.cy - snug - travel / 2.0)):
                SlotCenterToCenter(travel, 2.0 * (s.well_od / 2.0 + wall_t + r), rotation=90.0)

    with BuildPart(mode=Mode.PRIVATE) as lid_bp:
        # 1. Plate and skirt, with a pull tab behind each latch
        with BuildSketch(Plane.XY.offset(-depth)):
            _sketch_contoured_footprint(stacks, overhang, waist_fillet=5.0)
        extrude(amount=depth + _LID_PLATE)
        with BuildSketch():
            for s in latches:
                back = s.cy + s.well_od / 2.0 + overhang
                with Locations((s.cx, back + _TAB - 10.0)):
                    RectangleRounded(_TONGUE_W, 20.0, 3.0)
        extrude(amount=_LID_PLATE)
        chamfer(lid_bp.faces().sort_by(Axis.Z)[-1].edges(), length=0.8)

        # 2. Pocket for the flange, narrowing at 45 degrees to the lips that hook under it
        lip_top = _RIM_EDGE + fit.wedge_gap - fit.gap
        lip_in = fit.pocket - fit.lug_gap
        with BuildSketch(Plane.XY.offset(-lip_top)):
            _slot(fit.pocket)
        extrude(amount=lip_top, mode=Mode.SUBTRACT)
        for s in stacks:
            center = Pos(s.cx, s.cy - snug - travel / 2.0)
            r = s.well_od / 2.0 + wall_t
            with BuildPart(mode=Mode.PRIVATE) as taper:
                for z, reach in ((-lip_top, fit.pocket), (-lip_top - lip_in, fit.lug_gap)):
                    with BuildSketch(Plane.XY.offset(z)):
                        SlotCenterToCenter(travel, 2.0 * (r + reach), rotation=90.0)
                loft(ruled=True)
            insert(center * taper.part, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(-depth)):
            _slot(fit.lug_gap)
            # Where the flange passes as the lid drops on
            for s in stacks:
                with Locations((s.cx, s.cy - snug - travel)):
                    Circle(s.well_od / 2.0 + wall_t + fit.pocket)
        extrude(amount=depth, mode=Mode.SUBTRACT)

        # 3. No skirt in front of the towers' widest point, where it would taper to nothing
        front = min(s.cy for s in stacks) - 4.0
        with BuildSketch(Plane.XY.offset(-depth)):
            with Locations((0.0, front)):
                Rectangle(2000.0, 1000.0, align=(Align.CENTER, Align.MAX))
        extrude(amount=depth, mode=Mode.SUBTRACT)

        # 4. Ribs that back up the front of each sleeve, shaped to clear it during the slide
        for s in stacks:
            r_rib = s.well_od / 2.0 - fit.gap - 0.05
            with BuildSketch(Plane.XY.offset(-_LID_RING_H)):
                for r, mode in ((r_rib, Mode.ADD), (r_rib - _LID_RING_W, Mode.SUBTRACT)):
                    with BuildSketch(mode=Mode.PRIVATE) as lens:
                        with Locations((s.cx, s.cy)):
                            Circle(r)
                        with Locations((s.cx, s.cy - travel)):
                            Circle(r, mode=Mode.INTERSECT)
                    insert(lens.sketch, mode=mode)
                with Locations((s.cx, s.cy - travel / 2.0)):
                    Rectangle(400.0, 400.0, align=(Align.CENTER, Align.MAX), mode=Mode.INTERSECT)
            extrude(amount=_LID_RING_H)

        # 5. Latch: a tongue cut free on three sides, with a ramped tooth under it
        for s in latches:
            r_in = s.well_od / 2.0
            back = s.cy + r_in + overhang
            length = min(_TONGUE_L, r_in + overhang - 6.0)
            half = _TONGUE_W / 2.0 + _TONGUE_SLOT
            with BuildSketch(Plane.XY.offset(-depth)):
                with Locations((s.cx, s.cy + r_in * 0.6)):
                    Rectangle(2.0 * half, 100.0, align=(Align.CENTER, Align.MIN))
            extrude(amount=depth, mode=Mode.SUBTRACT)
            with BuildSketch():
                for side in (-1.0, 1.0):
                    x = s.cx + side * (half - _TONGUE_SLOT / 2.0)
                    with Locations((x, back - length)):
                        Circle(_TONGUE_SLOT)
                        Rectangle(_TONGUE_SLOT, length + 10.0, align=(Align.CENTER, Align.MIN))
            extrude(amount=_LID_PLATE, mode=Mode.SUBTRACT)

            tooth_back = r_in - 0.1
            tooth = [
                (tooth_back, 0.0),
                (tooth_back, -_TOOTH_H),
                (tooth_back - 1.2, -_TOOTH_H),
                (tooth_back - 1.2 - 1.3 * _TOOTH_H, 0.0),
            ]
            reach = math.degrees(math.asin((_TONGUE_W / 2.0 - 1.0) / r_in))
            insert(Pos(s.cx, s.cy, 0.0) * _ring_sector(tooth, 90.0 - reach, 90.0 + reach))

    assert lid_bp.part is not None, "Failed to generate slide-lock lid"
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
    gf = params.gridfinity_base
    bp = params.base
    tf = params.test_fit

    use_gridfinity = (gf is not None) and not tf.enabled
    is_sleeve = sup.support_style == "c_sleeve"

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
                if is_sleeve:
                    # The floor plays no part in the fit, so leave most of it out
                    Circle(stacks[0].well_od / 2.0 - 8.0, mode=Mode.SUBTRACT)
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
            sleeve_heights = _sleeve_heights(stacks, params)
            latches = _latch_towers(stacks) if _lid_style(params) == "slide_lock" else []
            sleeves: dict[tuple[float, float, bool], Part] = {}
            placed: list[Part] = []
            for s, sh in zip(stacks, sleeve_heights):
                key = (s.well_od, sh, s in latches)
                if key not in sleeves:
                    sleeves[key] = _create_c_sleeve(s.well_od, sh, floor_top_z, params, latch=s in latches)
                placed.append(Pos(s.cx, s.cy, 0.0) * sleeves[key])
            insert(placed)

            if len(stacks) > 1:
                with BuildSketch(Plane.XY.offset(floor_top_z)):
                    for s in stacks:
                        with Locations((s.cx, s.cy)):
                            Circle(s.well_od / 2.0)
                extrude(amount=max(sleeve_heights) + 1.0, mode=Mode.SUBTRACT)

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


def create(params: RcTireCaddyParams) -> dict[str, Part]:
    """Build the caddy with its lids locked on, or its knobs on top of the tires."""
    sup = params.support
    stacks, outer_x, outer_y, gx, gy, pad_extra_r = _resolve_layout(params)
    parts: dict[str, Part] = {"Caddy": _build_caddy_body(params, stacks, outer_x, outer_y, gx, gy, pad_extra_r)}

    floor_z = params.base.base_thickness
    if params.gridfinity_base is not None and not params.test_fit.enabled:
        floor_z += GRIDFINITY_FOOT_HEIGHT

    style = _lid_style(params)
    tops: list[Part] = []
    if style == "slide_lock":
        tops = [Pos(0.0, 0.0, floor_z + _sleeve_heights(stacks, params)[0]) * _create_slide_lid(stacks, params)]
    elif style == "twist_lock":
        lids = {od: _create_twist_lid(od, params) for od in {s.well_od for s in stacks}}
        heights = _sleeve_heights(stacks, params)
        tops = [Pos(s.cx, s.cy, floor_z + h) * lids[s.well_od] for s, h in zip(stacks, heights)]
    elif sup.support_style in ROD_SPECS:
        knob = _create_top_retention_cap(params)
        tops = [Pos(s.cx, s.cy, floor_z + s.stack_height) * knob for s in stacks]

    name = "Knob" if sup.support_style in ROD_SPECS else "Lid"
    for i, top in enumerate(tops, start=1):
        parts[name if len(tops) == 1 else f"{name} {i}"] = top
    for label, part in parts.items():
        part.label = label
    return parts


@export_layout("3D print")
def print_flat(parts: dict[str, Part]) -> dict[str, Part]:
    """Caddy upright and lids top down, side by side."""
    size = parts["Caddy"].bounding_box().size
    # The pieces are laid out along X, so turn a wide caddy to keep the plate compact
    turn = Rot(0.0, 0.0, 90.0 if size.X > size.Y + 1.0 else 0.0)
    return {
        name: turn * (Rot(180.0, 0.0, 0.0) * part if name.startswith("Lid") else part) for name, part in parts.items()
    }


def export_filename(params: RcTireCaddyParams) -> str:
    """Return standardized lowercase filename stem (without extension) for exports."""
    tire = params.tire
    lay = params.layout
    sup = params.support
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

    style = _lid_style(params)
    lid_tag = "" if style == "none" else f"_{style}"
    if tf.enabled:
        return f"rc_tire_caddy_{profile_tag}_{sup.support_style}_test_fit{lid_tag}"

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

    return f"rc_tire_caddy_{profile_tag}_{cap_tag}_{style_tag}_{base_tag}{lid_tag}"


if __name__ == "__main__":
    from slidercad import main

    main()
