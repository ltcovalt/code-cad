"""Parametric T-slot aluminum extrusion profile specification.

Provides shared extrusion mating dimensions and presets for common imperial and
metric T-slot series (defaulting to official TNUTZ EX-1515 15-Series dimensions).
Also builds an accurate reference/calibration extrusion bar.
"""

from __future__ import annotations

__role__ = "spec"

from dataclasses import dataclass
import math
from typing import Literal

from build123d import (
    Align,
    BuildPart,
    BuildSketch,
    Circle,
    Mode,
    Part,
    Plane,
    PolarLocations,
    Polygon,
    RectangleRounded,
    extrude,
    fillet,
    insert,
)
from slidercad import default_preset, param, run_model

# ==============================================================================
# Standardized Export Configuration
# ==============================================================================
EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)


@default_preset(
    "15 Series (1.5\" / TNUTZ EX-1515)",
    desc="Official TNUTZ EX-1515 1.5\" (38.10 mm) profile with 8.13 mm slot, 4.06 mm lip, and 45° cavity webs",
)
@dataclass
class TSlotProfileParams:
    """T-slot extrusion mating dimensions and default hardware size."""

    profile_width: float = param(
        38.1,
        label="Profile Width",
        desc="Outer square width of a single extrusion slot pitch (EX-1515 = 38.10, 40 Series = 40.0)",
        unit="mm", min=15.0, max=60.0, step=0.1,
    )
    slot_opening: float = param(
        8.13,
        label="Slot Opening",
        desc="Clear outer slot opening width (EX-1515 = 8.13, 40 Series = 8.0/8.2 or 10.0)",
        unit="mm", min=4.0, max=14.0, step=0.05,
    )
    slot_inner_width: float = param(
        20.57,
        label="Slot Cavity Width",
        desc="Maximum internal T-slot cavity width behind the retention lips (EX-1515 = 20.57)",
        unit="mm", min=8.0, max=26.0, step=0.1,
    )
    lip_thickness: float = param(
        4.06,
        label="Lip Thickness",
        desc="Depth of the inward-facing T-slot lip hook (EX-1515 = 4.06)",
        unit="mm", min=1.2, max=8.0, step=0.05,
    )
    slot_depth: float = param(
        12.31,
        label="Slot Total Depth",
        desc="Total depth from outer face datum to the flat slot floor (EX-1515 = 12.31, i.e., 19.05 - 13.49/2)",
        unit="mm", min=4.0, max=18.0, step=0.05,
    )
    slot_floor_width: float = param(
        9.18,
        label="Slot Floor Width",
        desc="Theoretical P.I. width of the T-slot floor between 45° diagonal webs (EX-1515 = 9.18 P.I., 5.24 flat between R4.76 fillets)",
        unit="mm", min=4.0, max=18.0, step=0.1,
    )
    drop_lock_angle: float = param(
        1.4,
        label="Drop-Lock Face Angle",
        desc="Inward outer-face slope from corners toward slot opening (EX-1515 = 1.4°, flat metric = 0°)",
        unit="°", min=0.0, max=3.0, step=0.1,
    )
    default_bolt: Literal["5/16", "1/4", "M8", "M6", "M5"] = param(
        "5/16",
        label="Default Bolt Size",
        desc="Default bolt size used when a model's fastener is set to 'auto'",
    )

    @property
    def effective_lip_depth(self) -> float:
        """Distance from the outer corner datum to the inner lip tip face."""
        width = max(12.0, self.profile_width)
        half = width / 2.0
        scale = width / 38.1
        slot_open = min(self.slot_opening, width * 0.45)
        inner_w = max(slot_open + 1.0, min(self.slot_inner_width, width - 3.2 * scale))
        corner_r = min(3.18 * scale, max(0.5, (width - inner_w) / 3.0))
        lip_bead_half = min(
            slot_open / 2.0 + 2.795 * scale,
            slot_open / 2.0 + (inner_w - slot_open) * 0.42,
        )
        y_lip_ref = (slot_open / 2.0 + lip_bead_half) / 2.0 + 0.39 * scale
        drop_at_lip = max(
            0.0,
            (half - corner_r - y_lip_ref) * math.tan(math.radians(max(0.0, self.drop_lock_angle))),
        )
        return self.lip_thickness + drop_at_lip


def create_tslot_profile(
    params: TSlotProfileParams,
    *,
    length: float = 80.0,
    centered: bool = False,
) -> Part:
    """Build an accurate 4-sided T-slot extrusion bar standing along +Z (Z=0..length by default)."""
    width = max(12.0, params.profile_width)
    half = width / 2.0
    scale = width / 38.1

    slot_open = min(params.slot_opening, width * 0.45)
    lip_t = max(1.0, min(params.lip_thickness, params.slot_depth - 1.5))
    depth = max(lip_t + 1.5, min(params.slot_depth, width * 0.42))
    inner_w = max(slot_open + 1.0, min(params.slot_inner_width, width - 3.2 * scale))
    floor_w = max(2.0, min(params.slot_floor_width, inner_w - 0.5))

    corner_r = min(3.18 * scale, max(0.5, (width - inner_w) / 3.0))
    y_corner_tan = half - corner_r
    tan_drop = math.tan(math.radians(max(0.0, params.drop_lock_angle)))

    # Bulbous retention bead at the slot mouth, stepping thinner behind the bead (EX-1515 ratios).
    lip_bead_half = min(
        slot_open / 2.0 + 2.795 * scale,
        slot_open / 2.0 + (inner_w - slot_open) * 0.42,
    )
    has_bead_step = (inner_w / 2.0 - lip_bead_half) >= 1.6 * scale and lip_t >= 2.2

    y_lip_ref = (slot_open / 2.0 + lip_bead_half) / 2.0 + 0.39 * scale
    drop_at_lip = max(0.0, (y_corner_tan - y_lip_ref) * tan_drop)
    x_lip_tip = (half - drop_at_lip) - lip_t

    if has_bead_step:
        lip_back_t = lip_t * (3.21 / 4.06)
        y_back_ref = (lip_bead_half + inner_w / 2.0) / 2.0
        drop_at_back = max(0.0, (y_corner_tan - y_back_ref) * tan_drop)
        x_lip_back = (half - drop_at_back) - lip_back_t
        if x_lip_back <= x_lip_tip + 0.25:
            has_bead_step = False
            x_lip_back = x_lip_tip
    else:
        x_lip_back = x_lip_tip

    x_floor = half - depth
    web_off = x_floor - floor_w / 2.0
    x_web_end = min(inner_w / 2.0 + web_off, x_lip_back - 0.9 * scale)
    has_side_wall = x_web_end > x_floor + 0.8 * scale and x_lip_back - x_web_end >= 0.8 * scale

    with BuildSketch(Plane.XY) as slot_sk:
        if has_bead_step:
            pts = [
                (half + 1.0, slot_open / 2.0),
                (x_lip_tip, slot_open / 2.0),
                (x_lip_tip, lip_bead_half),
                (x_lip_back, lip_bead_half),
                (x_lip_back, inner_w / 2.0),
            ]
        else:
            pts = [
                (half + 1.0, slot_open / 2.0),
                (x_lip_tip, slot_open / 2.0),
                (x_lip_tip, inner_w / 2.0),
            ]
        if has_side_wall:
            pts.append((x_web_end, inner_w / 2.0))
        pts.append((x_floor, floor_w / 2.0))
        pts.extend((x, -y) for x, y in reversed(pts))
        Polygon(*pts, align=Align.NONE)

        # 1. Floor-to-web sweep fillet (EX-1515 = R 4.76 mm / 3/16").
        diag_dx = (x_web_end if has_side_wall else x_lip_back) - x_floor
        diag_dy = inner_w / 2.0 - floor_w / 2.0
        diag_len = math.hypot(diag_dx, diag_dy)
        turn = math.atan2(diag_dx, diag_dy)
        half_turn_tan = math.tan(turn / 2.0) if turn > 0.05 else 0.414
        max_t_floor = min(floor_w * 0.42, diag_len * 0.45)
        r_floor = min(4.76 * scale, max_t_floor / max(half_turn_tan, 0.1))
        v_floor = [v for v in slot_sk.vertices() if abs(v.X - x_floor) < 0.05]
        if v_floor and r_floor > 0.15:
            fillet(v_floor, radius=r_floor)

        # 2. Web-to-cavity-wall transition fillet.
        if has_side_wall:
            side_len = x_lip_back - x_web_end
            r_cav = min(
                1.27 * scale,
                side_len * 0.42,
                (inner_w / 2.0 - (lip_bead_half if has_bead_step else slot_open / 2.0)) * 0.42,
            )
            r_web = min(1.0 * scale, (side_len - r_cav) * 0.7, diag_len * 0.25)
            v_web = [
                v
                for v in slot_sk.vertices()
                if abs(v.X - x_web_end) < 0.05 and abs(abs(v.Y) - inner_w / 2.0) < 0.05
            ]
            if v_web and r_web > 0.15:
                fillet(v_web, radius=r_web)
        else:
            r_cav = min(
                1.0 * scale,
                (inner_w / 2.0 - (lip_bead_half if has_bead_step else slot_open / 2.0)) * 0.35,
                diag_len * 0.25,
            )

        # 3. Outer cavity corner fillet (EX-1515 = R 1.27 mm).
        v_cav = [
            v
            for v in slot_sk.vertices()
            if abs(v.X - x_lip_back) < 0.05 and abs(abs(v.Y) - inner_w / 2.0) < 0.05
        ]
        if v_cav and r_cav > 0.15:
            fillet(v_cav, radius=r_cav)

        # 4. Bead step fillets.
        if has_bead_step:
            step_h = x_lip_back - x_lip_tip
            bead_w = lip_bead_half - slot_open / 2.0
            r_step_in = min(
                0.30 * scale,
                step_h * 0.38,
                (inner_w / 2.0 - lip_bead_half - r_cav) * 0.4,
            )
            r_step_out = min(0.40 * scale, step_h * 0.45, bead_w * 0.22)
            v_step_in = [
                v
                for v in slot_sk.vertices()
                if abs(v.X - x_lip_back) < 0.05 and abs(abs(v.Y) - lip_bead_half) < 0.05
            ]
            if v_step_in and r_step_in > 0.08:
                fillet(v_step_in, radius=r_step_in)
            v_step_out = [
                v
                for v in slot_sk.vertices()
                if abs(v.X - x_lip_tip) < 0.05 and abs(abs(v.Y) - lip_bead_half) < 0.05
            ]
            if v_step_out and r_step_out > 0.08:
                fillet(v_step_out, radius=r_step_out)
        else:
            bead_w = inner_w / 2.0 - slot_open / 2.0
            r_step_out = 0.0

        # 5. Inner lip tip fillet (EX-1515 = R 1.50 mm).
        adjacent_r = r_step_out if has_bead_step else r_cav
        r_tip = min(1.50 * scale, lip_t * 0.37, max(0.0, (bead_w - adjacent_r) * 0.65))
        v_tip_in = [
            v
            for v in slot_sk.vertices()
            if abs(v.X - x_lip_tip) < 0.05 and abs(abs(v.Y) - slot_open / 2.0) < 0.05
        ]
        if v_tip_in and r_tip > 0.1:
            fillet(v_tip_in, radius=r_tip)

    # Corner hollow pockets (EX-1515: 1.77 mm outer wall, 1.61 mm inner wall, R 2.79 outer / R 0.25 inner).
    outer_wall = 1.77 * scale
    inner_wall = 1.61 * scale
    hollow_max = half - outer_wall
    hollow_min = max(inner_w / 2.0 + inner_wall, x_floor + 1.6 * scale)
    hollow_size = hollow_max - hollow_min
    hollow_sk = None
    if hollow_size > 2.2:
        with BuildSketch(Plane.XY) as hsk:
            Polygon(
                (hollow_min, hollow_min),
                (hollow_max, hollow_min),
                (hollow_max, hollow_max),
                (hollow_min, hollow_max),
                align=Align.NONE,
            )
            r_h_out = min(2.79 * scale, hollow_size * 0.52)
            r_h_in = min(0.25 * scale, hollow_size * 0.1)
            vo = [
                v
                for v in hsk.vertices()
                if abs(v.X - hollow_max) < 0.05 and abs(v.Y - hollow_max) < 0.05
            ]
            vi = [v for v in hsk.vertices() if v not in vo]
            if vo and r_h_out > 0.1:
                fillet(vo, radius=r_h_out)
            if vi and r_h_in > 0.05:
                fillet(vi, radius=r_h_in)
            hollow_sk = hsk.sketch

    bore_r = min(3.265 * scale, max(0.0, x_floor - 2.0 * scale))

    with BuildSketch(Plane.XY) as sk_xy:
        RectangleRounded(width, width, corner_r)

        if tan_drop > 1e-4 and y_corner_tan > slot_open / 2.0 + 1.0:
            with PolarLocations(0, 4):
                for s in (-1.0, 1.0):
                    y0 = slot_open / 2.0 - 0.5
                    Polygon(
                        (half + 1.0, s * y0),
                        (half - (y_corner_tan - y0) * tan_drop, s * y0),
                        (half, s * y_corner_tan),
                        (half + 1.0, s * y_corner_tan),
                        align=Align.NONE,
                        mode=Mode.SUBTRACT,
                    )

        with PolarLocations(0, 4):
            insert(slot_sk.sketch, mode=Mode.SUBTRACT)
            if hollow_sk is not None:
                insert(hollow_sk, mode=Mode.SUBTRACT)

        if bore_r > 1.0:
            Circle(bore_r, mode=Mode.SUBTRACT)

        # Round the 8 outer lip mouth corners.
        mouth_verts = [
            v
            for v in sk_xy.vertices()
            if (
                abs(abs(v.Y) - slot_open / 2.0) < 0.05
                and abs(v.X) > half - max(1.0, drop_at_lip + 0.5)
            )
            or (
                abs(abs(v.X) - slot_open / 2.0) < 0.05
                and abs(v.Y) > half - max(1.0, drop_at_lip + 0.5)
            )
        ]
        if mouth_verts and r_tip > 0.1:
            fillet(mouth_verts, radius=r_tip)

    with BuildPart() as bar:
        with BuildSketch(Plane.XY):
            insert(sk_xy.sketch)
        if centered:
            extrude(amount=length / 2.0, both=True)
        else:
            extrude(amount=length)

    return bar.part


def export_filename(params: TSlotProfileParams) -> str:
    return f"tslot_profile_{params.profile_width:g}mm_slot{params.slot_opening:g}mm"


if __name__ == "__main__":
    params = TSlotProfileParams()
    part = create_tslot_profile(params)
    run_model(part, export_filename(params), stl=EXPORT_STL, step=EXPORT_STEP)
