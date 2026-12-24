"""Storage rack and pit caddy for RC LiPo hardcase batteries.

Two halves can close into a carrying case held shut by magnets.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Optional

from build123d import *

from slidercad import group, param, register_libraries

register_libraries(__file__)
from slidercad_models.components.gridfinity_base import (
    GRIDFINITY_CLEARANCE,
    GRIDFINITY_CORNER_RADIUS,
    GRIDFINITY_FOOT_HEIGHT,
    GRIDFINITY_UNIT_XY,
    GridfinityBaseParams,
    compute_gridfinity_footprint,
    create_gridfinity_base,
)
from slidercad_models.specs.magnet_disc import MagnetDiscParams


MODEL_NAME: str = "RC LiPo Battery Caddy"


# Nominal ROAR/EFRA hardcase LiPo dimensions: (length, width, thickness) in mm
BATTERY_PROFILES: dict[str, tuple[float, float, float]] = {
    "shorty_standard": (96.0, 47.0, 25.1),  # Standard full-height 2S Shorty
    "shorty_lcg": (96.0, 47.0, 22.5),  # Low Center of Gravity (LCG) 2S Shorty
    "shorty_ulcg": (96.0, 47.0, 18.5),  # Ultra-LCG / Slim 2S Shorty
    "stick_standard": (139.0, 47.0, 25.1),  # Full-length 2S Stick hardcase
}


@dataclass(frozen=True)
class _Pocket:
    """Single battery pocket placement in XY (centered at origin)."""

    cx: float
    cy: float
    sx: float
    sy: float
    is_center_cubby: bool = False


@dataclass
class BatteryParams:
    """Battery pack type, orientation, and pocket fit clearance."""

    battery_type: Literal[
        "shorty_standard",
        "shorty_lcg",
        "shorty_ulcg",
        "stick_standard",
        "custom",
    ] = param(
        "shorty_standard",
        label="Battery Type",
        description="Common hardcase sizes, or Custom to enter your own",
    )
    custom_length: float = param(
        96.0,
        label="Custom Length",
        description="Measure the longest side of the pack",
        unit="mm",
        min=20.0,
        max=200.0,
        step=0.5,
        when={"battery_type": "custom"},
    )
    custom_width: float = param(
        47.0,
        label="Custom Width",
        description="Measure the wider side of the pack's end",
        unit="mm",
        min=15.0,
        max=120.0,
        step=0.5,
        when={"battery_type": "custom"},
    )
    custom_thickness: float = param(
        25.1,
        label="Custom Thickness",
        description="Measure the narrower side of the pack's end",
        unit="mm",
        min=10.0,
        max=80.0,
        step=0.1,
        when={"battery_type": "custom"},
    )
    orientation: Literal["upright", "on_edge", "flat"] = param(
        "upright",
        description="Upright takes the least space; on edge and flat sit lower",
    )
    clearance: float = param(
        1.0,
        label="XY Fit Clearance",
        description="Total gap added to the pocket length and width, not the gap on each side",
        unit="mm",
        min=0.0,
        max=4.0,
        step=0.1,
    )


@dataclass
class LayoutParams:
    """How the battery slots are arranged."""

    pattern: Literal["grid", "pinwheel", "auto_pack"] = param(
        "grid",
        description="Even grid, four packs around a center, or as many as fit a Gridfinity footprint",
    )
    columns: int = param(
        4,
        description="Number of battery slots per row (along X)",
        min=1,
        max=12,
        step=1,
        when={"pattern": "grid"},
    )
    rows: int = param(
        1,
        description="Number of rows (along Y)",
        min=1,
        max=6,
        step=1,
        when={"pattern": "grid"},
    )
    rotate_90: bool = param(
        False,
        label="Rotate Slots 90°",
        description="Turn every battery slot, which suits narrow strips",
        when={"pattern": "grid"},
    )
    pack_grid_x: int = param(
        3,
        label="Target Grid X",
        description="Gridfinity units the packs must fit within, along X",
        unit="U",
        min=1,
        max=8,
        step=1,
        when={"pattern": "auto_pack"},
    )
    pack_grid_y: int = param(
        2,
        label="Target Grid Y",
        description="Gridfinity units the packs must fit within, along Y",
        unit="U",
        min=1,
        max=8,
        step=1,
        when={"pattern": "auto_pack"},
    )
    pinwheel_center: Literal["cubby", "pull_loop", "none"] = param(
        "cubby",
        label="Pinwheel Center",
        description="Storage cubby, finger pull loop, or solid center",
        when=lambda p: p.layout.pattern != "grid" and not case_fills_center(p),
    )
    pinwheel_cubby_depth: Optional[float] = param(
        None,
        label="Center Cubby Depth",
        description="Measured down from the top rim; Auto uses the full wall height",
        unit="mm",
        min=5.0,
        max=120.0,
        step=1.0,
        when=lambda p: (
            p.layout.pattern != "grid" and p.layout.pinwheel_center == "cubby" and not case_fills_center(p)
        ),
    )
    pull_loop_height: float = param(
        55.0,
        label="Pull Loop Height",
        description="Height above the rim; raise it to clear taller packs",
        unit="mm",
        min=30.0,
        max=110.0,
        step=2.0,
        when=lambda p: (
            p.layout.pattern != "grid" and p.layout.pinwheel_center == "pull_loop" and _active_magnets(p) is None
        ),
    )


@dataclass
class StructureParams:
    """Walls, floor and corners."""

    wall_height: float = param(
        45.0,
        description="Interior pocket wall height above the floor; a magnetic case needs just over half the pack",
        unit="mm",
        min=lambda p: min_wall_height(p),
        max=120.0,
        step=1.0,
    )
    outer_wall_thickness: float = param(
        3.0,
        description="Minimum exterior perimeter wall thickness",
        unit="mm",
        min=1.6,
        max=8.0,
        step=0.2,
    )
    divider_thickness: float = param(
        2.4,
        description="Interior divider wall thickness between adjacent pockets",
        unit="mm",
        min=1.2,
        max=6.0,
        step=0.2,
    )
    floor_thickness: float = param(
        3.0,
        description="Solid floor thickness above the base",
        unit="mm",
        min=1.2,
        max=8.0,
        step=0.2,
    )
    outer_corner_radius: float = param(
        5.0,
        description="Rounding of the outside corners; a Gridfinity base sets its own",
        unit="mm",
        min=0.0,
        max=15.0,
        step=0.5,
        when={"gridfinity_base": None},
    )
    pocket_corner_radius: float = param(
        2.0,
        description="Match the rounded corners of the battery case",
        unit="mm",
        min=0.0,
        max=8.0,
        step=0.25,
    )
    top_lead_in_chamfer: float = param(
        1.2,
        label="Top Lead-In Chamfer",
        description="Bevel around each pocket that guides the battery in",
        unit="mm",
        min=0.0,
        max=3.0,
        step=0.1,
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
class CutoutsParams:
    """Finger notches and floor holes."""

    enabled: bool = param(
        True,
        description="Add finger notches and floor holes",
    )
    side_notches: bool = param(
        True,
        description="Notches in the outer walls for gripping packs and seeing their labels",
    )
    side_notch_width_ratio: float = param(
        0.55,
        label="Notch Width Ratio",
        description="Side notch width as a fraction of pocket width",
        min=0.25,
        max=0.80,
        step=0.05,
        when={"side_notches": True},
    )
    side_notch_depth_ratio: float = param(
        0.55,
        label="Notch Depth Ratio",
        description="Side notch depth as a fraction of wall height from the top rim",
        min=0.20,
        max=0.75,
        step=0.05,
        when={"side_notches": True},
    )
    floor_holes: bool = param(
        True,
        description="Holes for pushing packs out and letting dirt drain",
        when={"gridfinity_base": None},
    )
    floor_ledge_width: float = param(
        5.0,
        description="Width of solid floor left around each hole",
        unit="mm",
        min=3.0,
        max=12.0,
        step=0.5,
        when={"gridfinity_base": None, "floor_holes": True},
    )


@dataclass
class CaseMagnetParams:
    """Magnet pockets between the packs that let two halves close into a case."""

    magnet: MagnetDiscParams = group(
        MagnetDiscParams,
        preset="disc_6x2",
        description="The magnets you are using; in a grid, larger ones widen the dividers that hold them",
    )
    clearance: float = param(
        0.2,
        label="Diametral Clearance",
        description="Extra pocket diameter over the magnet (lower for a press fit, higher for glue)",
        unit="mm",
        min=-0.2,
        max=0.6,
        step=0.05,
    )
    recess: float = param(
        0.2,
        description="Extra pocket depth; 0 lets the magnets touch, but one that sticks out holds the case open",
        unit="mm",
        min=0.0,
        max=1.0,
        step=0.05,
    )
    reversible: bool = param(
        False,
        label="Fully Reversible",
        description="Second row of magnets, so the lid closes either way round; makes the case a little longer",
        when=lambda p: p.layout.pattern == "grid" and len(_magnet_dividers(p, reversible=False)[1]) == 1,
    )
    count: Optional[int] = param(
        None,
        label="Magnet Count",
        description="Magnets in each half: even, or a multiple of 4 if fully reversible; Auto uses about one per pack",
        min=lambda p: 4 if p.magnets is not None and p.magnets.reversible else 2,
        max=lambda p: max_magnet_count(p),
        step=2,
        when={"layout.pattern": "grid"},
    )
    thumb_notch: bool = param(
        False,
        description="Shallow notch at the seam; if the lid closes only one way round, lining up the notches shows which",
        when=lambda p: thumb_notch_depth(p) > 0.0,
    )
    halves: Literal["both", "base", "lid"] = param(
        "both",
        label="Halves to Print",
        description="A pinwheel lid mirrors its base; build them together, or one at a time for a small printer",
        when={"layout.pattern": "pinwheel"},
    )


@dataclass
class TestFitParams:
    """Single pocket for checking the battery fit."""

    enabled: bool = param(
        False,
        description="Print a single pocket to check the battery fit first",
    )
    height: float = param(
        15.0,
        label="Test Section Height",
        description="Reduced wall height for a fast fit-check print",
        unit="mm",
        min=6.0,
        max=60.0,
        step=1.0,
    )
    open_bottom: bool = param(
        True,
        description="Leave out the floor, so the collar slides along the whole pack",
    )


@dataclass
class RcBatteryCaddyParams:
    """Parameters for the RC LiPo battery caddy."""

    battery: BatteryParams = group(BatteryParams)
    layout: LayoutParams = group(LayoutParams)
    gridfinity_base: GridfinityBaseParams | None = group(
        GridfinityBaseParams,
        enabled=False,
        label="Gridfinity Base",
    )
    structure: StructureParams = group(StructureParams)
    cutouts: CutoutsParams = group(CutoutsParams)
    magnets: CaseMagnetParams | None = group(
        CaseMagnetParams,
        enabled=False,
        label="Case Magnets",
        description="Close two halves into a case: a pinwheel makes a base and a lid, and a grid is printed twice",
        when=lambda p: case_can_close(p),
    )
    test_fit: TestFitParams = group(TestFitParams)


def resolve_battery_dimensions(battery: BatteryParams) -> tuple[float, float, float]:
    """Return nominal (length, width, thickness) in mm for the selected battery type."""
    if battery.battery_type == "custom":
        return (battery.custom_length, battery.custom_width, battery.custom_thickness)
    return BATTERY_PROFILES[battery.battery_type]


def resolve_pocket_xy(battery: BatteryParams) -> tuple[float, float]:
    """Return interior pocket (size_x, size_y) in mm including XY fit clearance."""
    length, width, thickness = resolve_battery_dimensions(battery)
    if battery.orientation == "upright":
        base_x, base_y = thickness, width
    elif battery.orientation == "on_edge":
        base_x, base_y = thickness, length
    else:  # "flat"
        base_x, base_y = width, length
    return (base_x + battery.clearance, base_y + battery.clearance)


# Minimum plastic around a magnet pocket, measured at the rim where the lead-in thins the walls
_MAGNET_WALL = 0.8
_MAGNET_MARKER_DIAMETER = 1.6
_MAGNET_MARKER_DEPTH = 0.8
_MIN_CUBBY = 8.0
_HALVES_GAP = 6.0
_THUMB_NOTCH = (18.0, 6.0, 1.5)  # width, height, and depth where the wall allows it
_CASE_HEADROOM = 0.5  # per half, so the rounded floor edges never hold a case open


def case_can_close(params: RcBatteryCaddyParams) -> bool:
    """True if the layout has plastic between packs for magnets, and a second half can line up."""
    lay = params.layout
    return lay.pattern == "pinwheel" or (lay.pattern == "grid" and lay.columns * lay.rows > 1)


def _active_magnets(params: RcBatteryCaddyParams) -> CaseMagnetParams | None:
    """Return the case magnets, or None where they do not apply."""
    if params.test_fit.enabled or not case_can_close(params):
        return None
    return params.magnets


def min_wall_height(params: RcBatteryCaddyParams) -> float:
    """Return the lowest usable wall: just over half the standing pack when two halves have to meet."""
    if _active_magnets(params) is None:
        return 10.0
    length, width, thickness = resolve_battery_dimensions(params.battery)
    standing = {"upright": length, "on_edge": width, "flat": thickness}[params.battery.orientation]
    return max(10.0, standing / 2.0 + _CASE_HEADROOM)


def _magnet_wall(params: RcBatteryCaddyParams) -> float:
    """Return how thick a divider must be: at least the setting, and enough for any case magnets."""
    st = params.structure
    mag = _active_magnets(params)
    if mag is None:
        return st.divider_thickness
    lead_in = min(st.top_lead_in_chamfer, st.divider_thickness * 0.42)
    return max(st.divider_thickness, mag.magnet.diameter + mag.clearance + 2.0 * (_MAGNET_WALL + lead_in))


def case_fills_center(params: RcBatteryCaddyParams) -> bool:
    """True if the case magnets leave no room for a cubby in the pinwheel's center."""
    if _active_magnets(params) is None or params.layout.pattern != "pinwheel":
        return False
    return not any(pk.is_center_cubby for pk in _resolve_layout(params, include_cubby=True)[0])


def _spread(size: float, gaps: list[float]) -> list[float]:
    """Return the centers of a row of equal pockets with the given gaps, centered on 0."""
    centers = [0.0]
    for gap in gaps:
        centers.append(centers[-1] + size + gap)
    return [c - centers[-1] / 2.0 for c in centers]


def _magnet_dividers(
    params: RcBatteryCaddyParams, reversible: bool | None = None
) -> tuple[Literal["X", "Y"], list[int]]:
    """Return which grid dividers hold the case magnets: the axis they sit along, and their indexes.

    That is the middle divider, or the middle two of an odd number of packs, in whichever
    direction adds the smaller footprint. A reversible case needs a row on each side of the
    center line, so it uses two dividers where a direction has them.
    """
    lay = params.layout
    st = params.structure
    if reversible is None:
        reversible = params.magnets is not None and params.magnets.reversible
    px, py = resolve_pocket_xy(params.battery)
    if lay.rotate_90:
        px, py = py, px

    def pick(packs: int) -> list[int]:
        if packs < 2:
            return []
        if reversible and packs >= 4 and packs % 2 == 0:
            outside = packs // 4  # packs beyond each thick divider
            return [outside - 1, packs - 1 - outside]
        return sorted({(packs - 2) // 2, (packs - 1) // 2})

    def outer(size: float, packs: int) -> float:
        return packs * size + (packs - 1) * st.divider_thickness + 2.0 * st.outer_wall_thickness

    in_x, in_y = pick(lay.columns), pick(lay.rows)
    cost_x = (reversible and len(in_x) == 1, len(in_x) * outer(py, lay.rows))
    cost_y = (reversible and len(in_y) == 1, len(in_y) * outer(px, lay.columns))
    if not in_y or (in_x and cost_x <= cost_y):
        return ("X", in_x)
    return ("Y", in_y)


def _double_row(params: RcBatteryCaddyParams) -> bool:
    """True if a reversible case has only a middle divider, which then holds both rows of magnets."""
    mag = _active_magnets(params)
    if mag is None or not mag.reversible or params.layout.pattern != "grid":
        return False
    return len(_magnet_dividers(params)[1]) == 1


def _magnet_spacing(mag: CaseMagnetParams) -> float:
    """Return the closest two magnet pockets can sit, center to center."""
    return mag.magnet.diameter + mag.clearance + _MAGNET_WALL


def _grid_gaps(params: RcBatteryCaddyParams) -> tuple[list[float], list[float]]:
    """Return the divider thicknesses along X and Y, with room for any case magnets."""
    lay = params.layout
    gaps_x = [params.structure.divider_thickness] * (lay.columns - 1)
    gaps_y = [params.structure.divider_thickness] * (lay.rows - 1)
    mag = _active_magnets(params)
    if mag is not None:
        axis, dividers = _magnet_dividers(params)
        thick = _magnet_wall(params) + (_magnet_spacing(mag) if _double_row(params) else 0.0)
        for i in dividers:
            (gaps_x if axis == "X" else gaps_y)[i] = thick
    return (gaps_x, gaps_y)


def _build_grid_pockets(px: float, py: float, gaps_x: list[float], gaps_y: list[float]) -> list[_Pocket]:
    """Return a centered grid of pockets, row by row."""
    return [_Pocket(cx=cx, cy=cy, sx=px, sy=py) for cy in _spread(py, gaps_y) for cx in _spread(px, gaps_x)]


def _build_pinwheel_pockets(
    px: float,
    py: float,
    span: float,
    center_wall: float,
    include_center: bool,
) -> list[_Pocket]:
    """Return 4 pinwheel pockets inside a centered square of side ``span``."""
    long_s = max(px, py)
    short_s = min(px, py)
    half = span / 2.0
    pockets = [
        # Top-left (horizontal)
        _Pocket(cx=-half + long_s / 2.0, cy=+half - short_s / 2.0, sx=long_s, sy=short_s),
        # Top-right (vertical)
        _Pocket(cx=+half - short_s / 2.0, cy=+half - long_s / 2.0, sx=short_s, sy=long_s),
        # Bottom-right (horizontal)
        _Pocket(cx=+half - long_s / 2.0, cy=-half + short_s / 2.0, sx=long_s, sy=short_s),
        # Bottom-left (vertical)
        _Pocket(cx=-half + short_s / 2.0, cy=-half + long_s / 2.0, sx=short_s, sy=long_s),
    ]
    if include_center:
        center_s = span - 2.0 * short_s - 2.0 * center_wall
        if center_s >= _MIN_CUBBY:
            pockets.append(_Pocket(cx=0.0, cy=0.0, sx=center_s, sy=center_s, is_center_cubby=True))
    return pockets


def _auto_pack_pockets(
    px: float,
    py: float,
    avail_x: float,
    avail_y: float,
    divider: float,
    include_center: bool,
) -> tuple[list[_Pocket], bool]:
    """Find the highest-capacity pocket layout fitting inside (avail_x, avail_y).

    Evaluates pinwheel, mixed horizontal strips (0° + 90° rows), and mixed
    vertical strips (0° + 90° columns). Returns ``(pockets, is_pinwheel)``.
    """
    eps = 1e-6
    long_s = max(px, py)
    short_s = min(px, py)

    # Candidate score tuple: (battery_count, uniform_bonus, symmetry_bonus)
    best_score: tuple[int, int, float] = (-1, -1, -1.0)
    best_pockets: list[_Pocket] = []
    best_is_pinwheel = False

    def _fit_count(avail: float, item: float) -> int:
        if avail + eps < item:
            return 0
        return int(math.floor((avail + divider + eps) / (item + divider)))

    # 1. Pinwheel (4 packs)
    min_pin_span = long_s + short_s + divider
    if min(avail_x, avail_y) + eps >= min_pin_span:
        span = min(avail_x, avail_y)
        cand = _build_pinwheel_pockets(px, py, span, divider, include_center)
        # Prefer pinwheel when it ties on 4 packs in a square-ish footprint
        score = (4, 1, -abs(avail_x - avail_y))
        if score > best_score:
            best_score = score
            best_pockets = cand
            best_is_pinwheel = True

    # 2. Horizontal strips (rows stacked along Y; each row is either A=(px,py) or B=(py,px))
    cols_a = _fit_count(avail_x, px)
    cols_b = _fit_count(avail_x, py)
    max_ra = _fit_count(avail_y, py) if cols_a > 0 else 0
    max_rb = _fit_count(avail_y, px) if cols_b > 0 else 0

    for ra in range(max_ra + 1):
        for rb in range(max_rb + 1):
            total_rows = ra + rb
            if total_rows == 0:
                continue
            used_y = ra * py + rb * px + (total_rows - 1) * divider
            if used_y > avail_y + eps:
                continue
            count = ra * cols_a + rb * cols_b
            uniform_bonus = 1 if (ra == 0 or rb == 0) else 0
            score = (count, uniform_bonus, 0.0)
            if score > best_score:
                best_score = score
                best_is_pinwheel = False
                pockets: list[_Pocket] = []
                # Stack A-rows then B-rows centered in Y
                y_cursor = -used_y / 2.0
                for _ in range(ra):
                    cy = y_cursor + py / 2.0
                    pitch_x = px + divider
                    for c in range(cols_a):
                        cx = -((cols_a - 1) * pitch_x) / 2.0 + c * pitch_x
                        pockets.append(_Pocket(cx=cx, cy=cy, sx=px, sy=py))
                    y_cursor += py + divider
                for _ in range(rb):
                    cy = y_cursor + px / 2.0
                    pitch_x = py + divider
                    for c in range(cols_b):
                        cx = -((cols_b - 1) * pitch_x) / 2.0 + c * pitch_x
                        pockets.append(_Pocket(cx=cx, cy=cy, sx=py, sy=px))
                    y_cursor += px + divider
                best_pockets = pockets

    # 3. Vertical strips (columns stacked along X; each col is either A=(px,py) or B=(py,px))
    rows_a = _fit_count(avail_y, py)
    rows_b = _fit_count(avail_y, px)
    max_ca = _fit_count(avail_x, px) if rows_a > 0 else 0
    max_cb = _fit_count(avail_x, py) if rows_b > 0 else 0

    for ca in range(max_ca + 1):
        for cb in range(max_cb + 1):
            total_cols = ca + cb
            if total_cols == 0:
                continue
            used_x = ca * px + cb * py + (total_cols - 1) * divider
            if used_x > avail_x + eps:
                continue
            count = ca * rows_a + cb * rows_b
            uniform_bonus = 1 if (ca == 0 or cb == 0) else 0
            score = (count, uniform_bonus, -0.1)
            if score > best_score:
                best_score = score
                best_is_pinwheel = False
                pockets = []
                x_cursor = -used_x / 2.0
                for _ in range(ca):
                    cx = x_cursor + px / 2.0
                    pitch_y = py + divider
                    for r in range(rows_a):
                        cy = -((rows_a - 1) * pitch_y) / 2.0 + r * pitch_y
                        pockets.append(_Pocket(cx=cx, cy=cy, sx=px, sy=py))
                    x_cursor += px + divider
                for _ in range(cb):
                    cx = x_cursor + py / 2.0
                    pitch_y = px + divider
                    for r in range(rows_b):
                        cy = -((rows_b - 1) * pitch_y) / 2.0 + r * pitch_y
                        pockets.append(_Pocket(cx=cx, cy=cy, sx=py, sy=px))
                    x_cursor += py + divider
                best_pockets = pockets

    # Fallback: if target grid is too small for even 1 battery, return 1 centered pocket
    if not best_pockets:
        best_pockets = [_Pocket(cx=0.0, cy=0.0, sx=px, sy=py)]
        best_is_pinwheel = False

    return (best_pockets, best_is_pinwheel)


def _build_pinwheel_pull_loop(
    center_clear: float,
    lead_in: float,
    total_h: float,
    loop_height: float,
) -> Optional[Part]:
    """Build a smoothly blended, ergonomic center finger pull loop for pinwheel layouts.

    Starts strictly inside the flat center square (clear of all 4 pocket top
    lead-in chamfers), lofts smoothly into a 45°-aligned rounded handle stem,
    and finishes with a smooth round finger hole and generous edge fillets.
    """
    # Keep the loft footprint strictly inside the flat center square between the 4 lead-in chamfers
    flat_s = center_clear - 2.0 * lead_in
    base_s = flat_s - 0.4
    safe_s = center_clear - 1.0
    loop_t = min(8.5, flat_s * 0.36)
    ring_wall = 4.0
    fillet_r = min(1.8, loop_t * 0.22, ring_wall * 0.42)
    # Rounded rectangle W×T (corner r) rotated 45° has max X/Y extent:
    # (W + T - 4r) / (2*sqrt(2)) + r <= safe_s / 2
    max_w = (safe_s / 2.0 - fillet_r) * (2.0 * math.sqrt(2.0)) - loop_t + 4.0 * fillet_r
    loop_w = min(28.0, max_w)
    hole_w = loop_w - 2.0 * ring_wall
    if base_s < 8.0 or hole_w < 14.0 or loop_t < 5.0:
        return None

    hole_r = hole_w / 2.0
    hole_h = min(hole_w + 3.0, max(hole_w, loop_height - 20.0))
    min_height = hole_h + ring_wall + 10.0
    eff_h = max(loop_height, min_height)

    top_z = total_h + eff_h
    hole_top_z = top_z - ring_wall
    hole_bot_z = hole_top_z - hole_h

    # Smooth sculpted transition from flat center square into handle cross-section
    trans_h = min(14.0, max(6.0, hole_bot_z - total_h - 2.0))
    trans_top_z = total_h + trans_h
    z_base = total_h - 0.2  # shallow overlap inside flat center square (never touches pocket chamfers)

    # 1. Sculpted base transition: square center pillar -> 45° handle cross-section
    with BuildPart(mode=Mode.PRIVATE) as stem_bp:
        with BuildSketch(Plane.XY.offset(z_base)):
            RectangleRounded(base_s, base_s, min(3.5, base_s * 0.2))
        with BuildSketch(Plane.XY.offset(trans_top_z).rotated((0, 0, 45))):
            RectangleRounded(loop_w, loop_t, fillet_r)
        loft()

    # 2. Upper ring body (tombstone arch in XZ from trans_top_z to top_z, rotated 45° around Z)
    arch_r = loop_w / 2.0
    arch_center_z = top_z - arch_r

    # Smoothly rounded flat-crowned finger hole: rounded shoulders transitioning
    # tangentially into a short straight horizontal bridge (comfortable & clean to print)
    flat_w = min(8.0, hole_w * 0.42)
    flat_half = flat_w / 2.0
    top_corner_r = hole_r - flat_half
    straight_h = max(2.0, hole_h - hole_r - top_corner_r)
    eff_hole_h = hole_r + straight_h + top_corner_r
    hole_bot_z = hole_top_z - eff_hole_h
    z_arc_center = hole_bot_z + hole_r
    z_top_arc_center = z_arc_center + straight_h
    diag = top_corner_r * math.sqrt(0.5)

    with BuildPart(mode=Mode.PRIVATE) as ring_bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Line((-arch_r, trans_top_z), (arch_r, trans_top_z))
                Line((arch_r, trans_top_z), (arch_r, arch_center_z))
                ThreePointArc((arch_r, arch_center_z), (0.0, top_z), (-arch_r, arch_center_z))
                Line((-arch_r, arch_center_z), (-arch_r, trans_top_z))
            make_face()
        extrude(amount=loop_t / 2.0, both=True)

        # Round outer arch & sides (flush with stem_bp's fillet_r) before cutting hole
        if fillet_r > 0.3:
            outer_edges = ring_bp.edges().filter_by(lambda e: e.center().Z > trans_top_z + 0.2)
            if outer_edges:
                fillet(outer_edges, radius=fillet_r)

        # Smooth rounded-shoulder flat-crowned finger hole
        with BuildSketch(Plane.XZ):
            with BuildLine():
                ThreePointArc((-hole_r, z_arc_center), (0.0, hole_bot_z), (hole_r, z_arc_center))
                Line((hole_r, z_arc_center), (hole_r, z_top_arc_center))
                ThreePointArc(
                    (hole_r, z_top_arc_center),
                    (flat_half + diag, z_top_arc_center + diag),
                    (flat_half, hole_top_z),
                )
                Line((flat_half, hole_top_z), (-flat_half, hole_top_z))
                ThreePointArc(
                    (-flat_half, hole_top_z),
                    (-flat_half - diag, z_top_arc_center + diag),
                    (-hole_r, z_top_arc_center),
                )
                Line((-hole_r, z_top_arc_center), (-hole_r, z_arc_center))
            make_face()
        extrude(amount=loop_t / 2.0 + 1.0, both=True, mode=Mode.SUBTRACT)

        # 45° comfort chamfer on inner hole rims (prints cleanly on overhangs, unlike a fillet)
        hole_chamfer = min(1.2, loop_t * 0.16, ring_wall * 0.30)
        if hole_chamfer > 0.2:
            hole_rim_edges = ring_bp.edges().filter_by(
                lambda e: (
                    abs(abs(e.center().Y) - loop_t / 2.0) < 0.15
                    and (hole_bot_z - 0.5) <= e.center().Z <= (hole_top_z + 0.5)
                    and abs(e.center().X) <= (hole_r + 0.5)
                )
            )
            if hole_rim_edges:
                chamfer(hole_rim_edges, length=hole_chamfer)

    with BuildPart(mode=Mode.PRIVATE) as combined_bp:
        insert(stem_bp.part)
        insert(ring_bp.part.rotate(Axis.Z, 45.0))

    return combined_bp.part


def _rounded_rect(width: float, height: float, radius: float) -> None:
    """Add a centered rectangle to the active sketch, limiting the radius to what fits."""
    r = min(radius, width / 2.0 - 0.1, height / 2.0 - 0.1)
    if r > 0.05:
        RectangleRounded(width, height, r)
    else:
        Rectangle(width, height)


def _make_lead_in_tool(
    sx: float,
    sy: float,
    pocket_r: float,
    lead_in: float,
    total_h: float,
) -> Part:
    """Build a single frustum subtraction solid for a pocket's top lead-in chamfer."""
    top_overshoot = 0.2
    top_expand = lead_in + top_overshoot
    r_bot = min(pocket_r, sx / 2.0 - 0.1, sy / 2.0 - 0.1)
    with BuildPart(mode=Mode.PRIVATE) as lead_bp:
        with BuildSketch(Plane.XY.offset(total_h - lead_in)):
            _rounded_rect(sx, sy, r_bot)
        with BuildSketch(Plane.XY.offset(total_h + top_overshoot)):
            _rounded_rect(
                sx + 2.0 * top_expand,
                sy + 2.0 * top_expand,
                r_bot + top_expand if r_bot > 0.05 else 0.0,
            )
        loft()
    return lead_bp.part


def _resolve_layout(
    params: RcBatteryCaddyParams,
    include_cubby: bool | None = None,
) -> tuple[list[_Pocket], float, float, int, int, bool]:
    """Compute (pockets, outer_x, outer_y, gx, gy, is_pinwheel) for the active config."""
    bat = params.battery
    lay = params.layout
    gf = params.gridfinity_base
    st = params.structure
    tf = params.test_fit

    px, py = resolve_pocket_xy(bat)
    use_gridfinity = (gf is not None) and not tf.enabled
    if include_cubby is None:
        include_cubby = lay.pinwheel_center == "cubby"

    if tf.enabled:
        pockets = [_Pocket(cx=0.0, cy=0.0, sx=px, sy=py)]
        return (
            pockets,
            px + 2.0 * st.outer_wall_thickness,
            py + 2.0 * st.outer_wall_thickness,
            0,
            0,
            False,
        )

    if lay.pattern == "pinwheel":
        long_s = max(px, py)
        short_s = min(px, py)
        min_span = long_s + short_s + st.divider_thickness
        min_outer = min_span + 2.0 * st.outer_wall_thickness
        if use_gridfinity and gf is not None:
            gx, gy, outer_x, outer_y = compute_gridfinity_footprint(
                min_outer,
                min_outer,
                grid_x=gf.grid_x,
                grid_y=gf.grid_y,
            )
            span = min(outer_x, outer_y) - 2.0 * st.outer_wall_thickness
        else:
            gx, gy = 0, 0
            outer_x = outer_y = min_outer
            span = min_span
        pockets = _build_pinwheel_pockets(
            px,
            py,
            span,
            _magnet_wall(params),
            include_cubby,
        )
        return (pockets, outer_x, outer_y, gx, gy, True)

    if lay.pattern == "auto_pack":
        target_gx = lay.pack_grid_x
        target_gy = lay.pack_grid_y
        if use_gridfinity and gf is not None:
            if gf.grid_x is not None:
                target_gx = max(target_gx, gf.grid_x)
            if gf.grid_y is not None:
                target_gy = max(target_gy, gf.grid_y)
        outer_x = target_gx * GRIDFINITY_UNIT_XY - GRIDFINITY_CLEARANCE
        outer_y = target_gy * GRIDFINITY_UNIT_XY - GRIDFINITY_CLEARANCE
        avail_x = outer_x - 2.0 * st.outer_wall_thickness
        avail_y = outer_y - 2.0 * st.outer_wall_thickness
        pockets, is_pinwheel = _auto_pack_pockets(
            px,
            py,
            avail_x,
            avail_y,
            st.divider_thickness,
            include_cubby,
        )
        # Ensure outer footprint encloses fallback pocket if target grid was tiny
        req_x = (
            max(p.cx + p.sx / 2.0 for p in pockets)
            - min(p.cx - p.sx / 2.0 for p in pockets)
            + 2.0 * st.outer_wall_thickness
        )
        req_y = (
            max(p.cy + p.sy / 2.0 for p in pockets)
            - min(p.cy - p.sy / 2.0 for p in pockets)
            + 2.0 * st.outer_wall_thickness
        )
        if use_gridfinity:
            gx, gy, outer_x, outer_y = compute_gridfinity_footprint(
                max(outer_x, req_x),
                max(outer_y, req_y),
                grid_x=target_gx,
                grid_y=target_gy,
            )
        else:
            gx, gy = 0, 0
            outer_x = max(outer_x, req_x)
            outer_y = max(outer_y, req_y)
        return (pockets, outer_x, outer_y, gx, gy, is_pinwheel)

    # Default: uniform grid
    slot_x, slot_y = (py, px) if lay.rotate_90 else (px, py)
    gaps_x, gaps_y = _grid_gaps(params)
    pockets = _build_grid_pockets(slot_x, slot_y, gaps_x, gaps_y)
    min_outer_x = lay.columns * slot_x + sum(gaps_x) + 2.0 * st.outer_wall_thickness
    min_outer_y = lay.rows * slot_y + sum(gaps_y) + 2.0 * st.outer_wall_thickness
    if use_gridfinity and gf is not None:
        gx, gy, outer_x, outer_y = compute_gridfinity_footprint(
            min_outer_x,
            min_outer_y,
            grid_x=gf.grid_x,
            grid_y=gf.grid_y,
        )
    else:
        gx, gy = 0, 0
        outer_x, outer_y = min_outer_x, min_outer_y
    return (pockets, outer_x, outer_y, gx, gy, False)


def _has_neighbor(pk: _Pocket, all_pockets: list[_Pocket], side: Literal["-Y", "+Y", "-X", "+X"]) -> bool:
    """Return True if another battery pocket lies between ``pk`` and the given outer wall."""
    eps = 0.5
    x0, x1 = pk.cx - pk.sx / 2.0, pk.cx + pk.sx / 2.0
    y0, y1 = pk.cy - pk.sy / 2.0, pk.cy + pk.sy / 2.0
    for other in all_pockets:
        if other is pk or other.is_center_cubby:
            continue
        ox0, ox1 = other.cx - other.sx / 2.0, other.cx + other.sx / 2.0
        oy0, oy1 = other.cy - other.sy / 2.0, other.cy + other.sy / 2.0
        if side == "-Y" and oy1 <= y0 + eps and min(x1, ox1) - max(x0, ox0) > eps:
            return True
        if side == "+Y" and oy0 >= y1 - eps and min(x1, ox1) - max(x0, ox0) > eps:
            return True
        if side == "-X" and ox1 <= x0 + eps and min(y1, oy1) - max(y0, oy0) > eps:
            return True
        if side == "+X" and ox0 >= x1 - eps and min(y1, oy1) - max(y0, oy0) > eps:
            return True
    return False


def _magnet_rows(
    params: RcBatteryCaddyParams, pockets: list[_Pocket]
) -> tuple[Literal["X", "Y"], list[float], float, int]:
    """Return the rows of magnets in a grid: the axis they sit along, positions, length, and room in each."""
    mag = _active_magnets(params)
    assert mag is not None
    axis, dividers = _magnet_dividers(params)
    columns = params.layout.columns
    if axis == "X":
        centers = [pk.cx for pk in pockets[:columns]]
        length = 2.0 * max(pk.cy + pk.sy / 2.0 for pk in pockets)
    else:
        centers = [pk.cy for pk in pockets[::columns]]
        length = 2.0 * max(pk.cx + pk.sx / 2.0 for pk in pockets)
    lines = [(centers[i] + centers[i + 1]) / 2.0 for i in dividers]
    room = int(length / _magnet_spacing(mag) + 1e-9)
    if len(dividers) == 1 or mag.reversible:
        room -= room % 2  # one in the middle of a row would meet and repel itself
    if _double_row(params):
        half = _magnet_spacing(mag) / 2.0
        lines = [lines[0] - half, lines[0] + half]
    return (axis, lines, length, room)


def max_magnet_count(params: RcBatteryCaddyParams) -> int:
    """Return the most case magnets that fit in each half of a grid."""
    if _active_magnets(params) is None or params.layout.pattern != "grid":
        return 2
    _, lines, _, room = _magnet_rows(params, _resolve_layout(params)[0])
    return max(2, len(lines) * room)


def _magnet_sites(params: RcBatteryCaddyParams, pockets: list[_Pocket]) -> list[tuple[float, float, bool]]:
    """Return the case magnet pockets as (x, y, flipped), all in the plastic between packs.

    The packs reach into both halves and keep them square, so the magnets only hold the case
    shut and need not sit at its edges. A flipped magnet goes in the other way up.

    A pinwheel holds one in each corner of its center, or a single larger one. A grid spaces them evenly
    along its thick dividers, with one of each mirror pair flipped so that identical halves
    attract.
    """
    mag = _active_magnets(params)
    if mag is None:
        return []
    min_spacing = _magnet_spacing(mag)
    packs = [pk for pk in pockets if not pk.is_center_cubby]
    if params.layout.pattern == "pinwheel":
        # Distance from the center to the nearest pack, less half the wall around a magnet
        clear = min(max(abs(pk.cx) - pk.sx / 2.0, abs(pk.cy) - pk.sy / 2.0) for pk in packs)
        at = clear - _magnet_wall(params) / 2.0
        if 0.0 <= 2.0 * at < min_spacing:
            return [(0.0, 0.0, False)]  # too big for four, but one fits
        sites = [(x, y, False) for x in (-at, at) for y in (-at, at)]
        spacing = 2.0 * at
    else:
        axis, lines, length, room = _magnet_rows(params, packs)
        if mag.count is None:
            each = min(2 * math.ceil(len(packs) / len(lines) / 2.0), room - room % 2)
        else:
            each = min(mag.count // len(lines), room)
            if mag.reversible or len(_magnet_dividers(params)[1]) == 1:
                each = max(2, each - each % 2)
        each = max(1, each)
        spacing = length / each if room else 0.0
        along = [(i - (each - 1) / 2.0) * spacing for i in range(each)]
        points = [(line, a) if axis == "X" else (a, line) for line in lines for a in along]
        sites = [(x, y, (x < -1e-6) != (y < -1e-6)) for x, y in points]
    if spacing < min_spacing - 1e-6:
        raise ValueError(f"No room between the packs for {mag.magnet.diameter:g} mm case magnets: use smaller ones.")
    return sites


def _thumb_notch_axes(params: RcBatteryCaddyParams) -> str:
    """Return the axes whose walls can take a thumb notch that lines up when the case closes."""
    if params.layout.pattern == "pinwheel":
        return "XY"  # its lid also closes a quarter turn round
    axis, dividers = _magnet_dividers(params)
    # One row of magnets only attracts with the lid turned over across that row
    return axis if len(dividers) == 1 else ("Y" if axis == "X" else "X")


def thumb_notch_depth(params: RcBatteryCaddyParams) -> float:
    """Return how deep the thumb notch can go, or 0 if the wall is too thin for one."""
    if _active_magnets(params) is None:
        return 0.0
    st = params.structure
    pockets, outer_x, outer_y, *_ = _resolve_layout(params)
    walls = {
        "X": outer_x / 2.0 - max(pk.cx + pk.sx / 2.0 for pk in pockets),
        "Y": outer_y / 2.0 - max(pk.cy + pk.sy / 2.0 for pk in pockets),
    }
    wall = min(walls[axis] for axis in _thumb_notch_axes(params))
    lead_in = min(st.top_lead_in_chamfer, st.divider_thickness * 0.42)
    depth = min(_THUMB_NOTCH[2], wall - lead_in - _MAGNET_WALL)
    return depth if depth >= 0.5 else 0.0


def _closes_either_way(sites: list[tuple[float, float, bool]]) -> bool:
    """True if every magnet meets one of the other polarity with the lid turned over either axis."""
    polarity = {(round(x, 3) + 0.0, round(y, 3) + 0.0): flipped for x, y, flipped in sites}
    return all(
        polarity.get((round(x * kx, 3) + 0.0, round(y * ky, 3) + 0.0)) == (not flipped)
        for x, y, flipped in sites
        for kx, ky in ((1.0, -1.0), (-1.0, 1.0))
    )


def _case_halves(params: RcBatteryCaddyParams) -> list[tuple[float, bool]]:
    """Return each half to build as (x offset, is lid). Only a pinwheel needs a lid of its own."""
    mag = _active_magnets(params)
    if mag is None or params.layout.pattern != "pinwheel":
        return [(0.0, False)]
    if mag.halves != "both":
        return [(0.0, mag.halves == "lid")]
    offset = (_resolve_layout(params)[1] + _HALVES_GAP) / 2.0
    return [(-offset, False), (offset, True)]


def create_rc_battery_caddy(params: RcBatteryCaddyParams) -> Part | Compound:
    """Build the RC LiPo battery caddy, or both halves of a pinwheel case side by side."""
    halves = [Pos(x) * _build_half(params, is_lid) for x, is_lid in _case_halves(params)]
    if len(halves) == 1:
        return halves[0]
    halves[0].label, halves[1].label = "Base", "Lid"
    return Compound(children=halves)


def _build_half(params: RcBatteryCaddyParams, is_lid: bool) -> Part:
    """Build one caddy. A lid is its mirror image, with every magnet the other way up."""
    gf = params.gridfinity_base
    st = params.structure
    cut = params.cutouts
    tf = params.test_fit

    pockets, outer_x, outer_y, gx, gy, is_pinwheel = _resolve_layout(params)
    use_gridfinity = (gf is not None) and not tf.enabled
    open_bottom = tf.enabled and tf.open_bottom

    base_z = GRIDFINITY_FOOT_HEIGHT if use_gridfinity else 0.0
    floor_h = 0.0 if open_bottom else st.floor_thickness
    wall_h = tf.height if tf.enabled else max(st.wall_height, min_wall_height(params))
    body_h = floor_h + wall_h
    floor_top_z = base_z + floor_h
    total_h = base_z + body_h

    outer_r = (
        GRIDFINITY_CORNER_RADIUS
        if use_gridfinity
        else min(st.outer_corner_radius, outer_x / 2.0 - 0.5, outer_y / 2.0 - 0.5)
    )

    min_edge_wall = min(
        min(outer_x / 2.0 - (pk.cx + pk.sx / 2.0) for pk in pockets),
        min(outer_x / 2.0 + (pk.cx - pk.sx / 2.0) for pk in pockets),
        min(outer_y / 2.0 - (pk.cy + pk.sy / 2.0) for pk in pockets),
        min(outer_y / 2.0 + (pk.cy - pk.sy / 2.0) for pk in pockets),
    )
    min_edge_wall = max(0.8, min_edge_wall)

    max_lead_in = min(
        min_edge_wall * 0.42,
        st.divider_thickness * 0.42 if len(pockets) > 1 else min_edge_wall * 0.42,
        wall_h * 0.35,
    )
    lead_in = min(st.top_lead_in_chamfer, max_lead_in)

    magnets = _active_magnets(params)
    magnet_sites = [(x, y, flipped or is_lid) for x, y, flipped in _magnet_sites(params, pockets)]

    # Cache lead-in frustum tools by rounded pocket size
    lead_in_tools: dict[tuple[float, float], Part] = {}
    if lead_in > 0.05:
        for pk in pockets:
            key = (round(pk.sx, 4), round(pk.sy, 4))
            if key not in lead_in_tools:
                lead_in_tools[key] = _make_lead_in_tool(
                    pk.sx,
                    pk.sy,
                    st.pocket_corner_radius,
                    lead_in,
                    total_h,
                )

    with BuildPart() as caddy:
        # 1. Outer solid shell (starting above Gridfinity feet when enabled)
        with BuildSketch(Plane.XY.offset(base_z)):
            _rounded_rect(outer_x, outer_y, outer_r)
        extrude(amount=body_h)

        # 2. Outer bottom chamfer (flat base only) and subtle top rim bevel
        if not use_gridfinity and st.bottom_chamfer > 0.05:
            max_bot_ch = min(
                st.bottom_chamfer,
                (floor_h * 0.65 if not open_bottom else wall_h * 0.2),
                min_edge_wall * 0.42,
            )
            if max_bot_ch > 0.05:
                bottom_edges = caddy.faces().sort_by(Axis.Z)[0].outer_wire().edges()
                chamfer(bottom_edges, length=max_bot_ch)

        top_outer_bevel = min(0.5, min_edge_wall * 0.25, wall_h * 0.1)
        if top_outer_bevel > 0.05:
            top_edges = caddy.faces().sort_by(Axis.Z)[-1].outer_wire().edges()
            chamfer(top_edges, length=top_outer_bevel)

        # 3. Standard Gridfinity 3-stage feet fused underneath
        if use_gridfinity and gf is not None:
            feet = create_gridfinity_base(gf, grid_x=gx, grid_y=gy)
            insert(feet)

        # 4. Battery pockets (and optional pinwheel center cubby)
        battery_pockets = [pk for pk in pockets if not pk.is_center_cubby]
        cubby_pockets = [pk for pk in pockets if pk.is_center_cubby]

        with BuildSketch(Plane.XY.offset(floor_top_z)):
            for pk in battery_pockets:
                with Locations((pk.cx, pk.cy)):
                    _rounded_rect(pk.sx, pk.sy, st.pocket_corner_radius)
        extrude(amount=wall_h + 1.0, mode=Mode.SUBTRACT)

        # Subtle internal pocket floor fillet to strengthen wall roots & soften the floor-to-wall hull line
        if not open_bottom and wall_h >= 12.0:
            floor_fillet_r = min(1.0, wall_h * 0.15)
            inner_floor_edges = caddy.edges().filter_by(
                lambda e: (
                    abs(e.center().Z - floor_top_z) < 0.05
                    and abs(e.center().X) < (outer_x / 2.0 - 0.5)
                    and abs(e.center().Y) < (outer_y / 2.0 - 0.5)
                )
            )
            if inner_floor_edges:
                fillet(inner_floor_edges, radius=floor_fillet_r)

        cubby_depth = (
            wall_h if params.layout.pinwheel_cubby_depth is None else min(params.layout.pinwheel_cubby_depth, wall_h)
        )
        if cubby_pockets and cubby_depth > 0.1:
            cubby_floor_z = total_h - cubby_depth
            with BuildSketch(Plane.XY.offset(cubby_floor_z)):
                for pk in cubby_pockets:
                    with Locations((pk.cx, pk.cy)):
                        _rounded_rect(pk.sx, pk.sy, st.pocket_corner_radius)
            extrude(amount=cubby_depth + 1.0, mode=Mode.SUBTRACT)

        # 5. Internal top lead-in chamfers around each pocket opening
        if lead_in_tools:
            for pk in pockets:
                key = (round(pk.sx, 4), round(pk.sy, 4))
                with Locations((pk.cx, pk.cy)):
                    insert(lead_in_tools[key], mode=Mode.SUBTRACT)

        # 6. Floor push-out / drainage / cooling cutouts (flat base only; keep center cubby floor solid)
        if cut.enabled and cut.floor_holes and not open_bottom and not use_gridfinity:
            hole_specs: list[tuple[float, float, float, float, float]] = []
            for pk in pockets:
                if pk.is_center_cubby:
                    continue
                hole_x = pk.sx - 2.0 * cut.floor_ledge_width
                hole_y = pk.sy - 2.0 * cut.floor_ledge_width
                if hole_x >= 8.0 and hole_y >= 8.0:
                    hole_r = min(st.pocket_corner_radius + 1.0, hole_x / 2.0 - 0.5, hole_y / 2.0 - 0.5)
                    hole_specs.append((pk.cx, pk.cy, hole_x, hole_y, hole_r))
            if hole_specs:
                with BuildSketch(Plane.XY.offset(-0.5)):
                    for cx, cy, hx, hy, hr in hole_specs:
                        with Locations((cx, cy)):
                            _rounded_rect(hx, hy, hr)
                extrude(amount=floor_h + 1.0, mode=Mode.SUBTRACT)

        # 7. Support-free U-shaped outer wall finger-grip / label viewing notches
        if cut.enabled and cut.side_notches and not tf.enabled and wall_h >= 20.0:
            notch_d = min(wall_h * cut.side_notch_depth_ratio, wall_h - 8.0)
            if notch_d >= 5.0:
                top_clearance = 4.0
                sketch_h = notch_d + top_clearance
                center_z = total_h - notch_d + sketch_h / 2.0

                for pk in pockets:
                    if pk.is_center_cubby:
                        continue

                    if is_pinwheel:
                        # Each pinwheel pack gets a notch on its long outer wall
                        if pk.sx >= pk.sy:
                            sides_y = ["+Y"] if pk.cy > 0 else ["-Y"]
                            sides_x: list[str] = []
                        else:
                            sides_y = []
                            sides_x = ["+X"] if pk.cx > 0 else ["-X"]
                    else:
                        sides_y = [s for s in ("-Y", "+Y") if not _has_neighbor(pk, pockets, s)]
                        sides_x = []

                    # Front (-Y) and Back (+Y) wall notches (Plane.XZ normal = -Y)
                    for side in sides_y:
                        nw = pk.sx * cut.side_notch_width_ratio
                        if nw < 6.0:
                            continue
                        nr = min(nw * 0.45, notch_d * 0.45, 5.0)
                        if side == "+Y":
                            y_inner = pk.cy + pk.sy / 2.0
                            y_outer = outer_y / 2.0
                        else:
                            y_inner = -outer_y / 2.0
                            y_outer = pk.cy - pk.sy / 2.0
                        y_mid = (y_inner + y_outer) / 2.0
                        half_t = abs(y_outer - y_inner) / 2.0 + 1.0
                        with BuildSketch(Plane.XZ.offset(-y_mid)):
                            with Locations((pk.cx, center_z)):
                                _rounded_rect(nw, sketch_h, nr)
                        extrude(amount=half_t, both=True, mode=Mode.SUBTRACT)

                    # Left (-X) and Right (+X) wall notches (Plane.YZ normal = +X; local X = +Y, local Y = +Z)
                    for side in sides_x:
                        nw = pk.sy * cut.side_notch_width_ratio
                        if nw < 6.0:
                            continue
                        nr = min(nw * 0.45, notch_d * 0.45, 5.0)
                        if side == "+X":
                            x_inner = pk.cx + pk.sx / 2.0
                            x_outer = outer_x / 2.0
                        else:
                            x_inner = -outer_x / 2.0
                            x_outer = pk.cx - pk.sx / 2.0
                        x_mid = (x_inner + x_outer) / 2.0
                        half_t = abs(x_outer - x_inner) / 2.0 + 1.0
                        with BuildSketch(Plane.YZ.offset(x_mid)):
                            with Locations((pk.cy, center_z)):
                                _rounded_rect(nw, sketch_h, nr)
                        extrude(amount=half_t, both=True, mode=Mode.SUBTRACT)

        # 8. Optional center finger pull loop for pinwheel layouts (it would hold a case open)
        if magnets is None and is_pinwheel and not tf.enabled and params.layout.pinwheel_center == "pull_loop":
            px, py = resolve_pocket_xy(params.battery)
            short_s = min(px, py)
            span = min(outer_x, outer_y) - 2.0 * st.outer_wall_thickness
            center_clear = span - 2.0 * short_s
            pull_loop = _build_pinwheel_pull_loop(
                center_clear=center_clear,
                lead_in=lead_in,
                total_h=total_h,
                loop_height=params.layout.pull_loop_height,
            )
            if pull_loop is not None:
                insert(pull_loop)

        # 9. Case magnet pockets in the rim, with a dot in the floor of the flipped ones
        if magnets is not None:
            pocket_depth = magnets.magnet.thickness + magnets.recess
            with Locations([(x, y, total_h - pocket_depth) for x, y, _ in magnet_sites]):
                Cylinder(
                    radius=(magnets.magnet.diameter + magnets.clearance) / 2.0,
                    height=pocket_depth + 0.1,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )
            marked = [(x, y, total_h - pocket_depth) for x, y, flipped in magnet_sites if flipped]
            if marked:
                with Locations(marked):
                    Cylinder(
                        radius=_MAGNET_MARKER_DIAMETER / 2.0,
                        height=_MAGNET_MARKER_DEPTH,
                        align=(Align.CENTER, Align.CENTER, Align.MAX),
                        mode=Mode.SUBTRACT,
                    )

        # 10. Optional thumb notches: a shallow scallop out of the top of the wall. A case that
        # closes one way round gets one, to mark it; otherwise every wall it could meet gets one.
        notch_depth = thumb_notch_depth(params) if magnets is not None and magnets.thumb_notch else 0.0
        if notch_depth > 0.0:
            scallop_h = min(_THUMB_NOTCH[1], wall_h * 0.3)
            signs = (1.0, -1.0) if is_pinwheel or _closes_either_way(magnet_sites) else (1.0,)
            for axis in _thumb_notch_axes(params):
                across, along = (outer_x, outer_y) if axis == "X" else (outer_y, outer_x)
                half_w = min(_THUMB_NOTCH[0], along * 0.5) / 2.0
                scallop_r = (half_w**2 + notch_depth**2) / (2.0 * notch_depth)
                center = across / 2.0 - notch_depth + scallop_r
                spots = [(sign * center, 0.0) if axis == "X" else (0.0, sign * center) for sign in signs]
                with Locations([(x, y, total_h - scallop_h) for x, y in spots]):
                    Cylinder(
                        radius=scallop_r,
                        height=scallop_h + 0.1,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )

    return mirror(caddy.part, about=Plane.YZ) if is_lid else caddy.part


def preview_rc_battery_caddy(params: RcBatteryCaddyParams) -> Compound | None:
    """Show the case magnets in their pockets, with the flipped ones in a second color."""
    mag = _active_magnets(params)
    if mag is None:
        return None
    base_z = GRIDFINITY_FOOT_HEIGHT if params.gridfinity_base is not None else 0.0
    wall_h = max(params.structure.wall_height, min_wall_height(params))
    pocket_z = base_z + params.structure.floor_thickness + wall_h - mag.magnet.thickness - mag.recess
    magnets = []
    for offset, is_lid in _case_halves(params):
        for x, y, flipped in _magnet_sites(params, _resolve_layout(params)[0]):
            magnet = Pos(x + offset, y, pocket_z) * Solid.make_cylinder(mag.magnet.diameter / 2.0, mag.magnet.thickness)
            flipped = flipped or is_lid
            magnet.label = "Reference Magnet (flipped)" if flipped else "Reference Magnet"
            magnet.color = Color(0.72, 0.45, 0.38) if flipped else Color(0.55, 0.58, 0.64)
            magnets.append(magnet)
    return Compound(children=magnets)


def export_filename(params: RcBatteryCaddyParams) -> str:
    """Return standardized lowercase snake_case export filename stem."""
    bat = params.battery
    if bat.battery_type == "custom":
        length, width, thickness = resolve_battery_dimensions(bat)
        bat_tag = f"custom_{length:g}x{width:g}x{thickness:g}mm"
    else:
        bat_tag = bat.battery_type

    if params.test_fit.enabled:
        return f"rc_battery_caddy_{bat_tag}_{bat.orientation}_test_fit"

    lay = params.layout
    if lay.pattern == "pinwheel":
        layout_tag = "pinwheel_4x"
    elif lay.pattern == "auto_pack":
        layout_tag = f"pack_{lay.pack_grid_x}x{lay.pack_grid_y}u"
    else:
        rot_tag = "_rot90" if lay.rotate_90 else ""
        layout_tag = f"{lay.columns}x{lay.rows}{rot_tag}"

    base_tag = "_gridfinity" if params.gridfinity_base is not None else ""
    mag = _active_magnets(params)
    case_tag = "" if mag is None else "_case"
    if mag is not None and lay.pattern == "pinwheel" and mag.halves != "both":
        case_tag += f"_{mag.halves}"
    return f"rc_battery_caddy_{bat_tag}_{layout_tag}_{bat.orientation}{base_tag}{case_tag}"


if __name__ == "__main__":
    from slidercad import main

    main()
