"""Parametric 90° T-slot corner gusset bracket.

Supports single- and multi-slot widths (e.g. 1515, 1530, 4040, 4080),
multiple holes per arm, four rib styles (side webs, center rib, enclosed,
or open L), configurable fasteners, and anti-rotation alignment tabs.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Literal, Optional

from build123d import (
    Align,
    Axis,
    BuildPart,
    BuildSketch,
    Compound,
    Location,
    Locations,
    Mode,
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    chamfer,
    extrude,
    insert,
)
from slidercad import base_preset, group, param, register_libraries, run_model

register_libraries(__file__)
from helpers.fasteners import (
    FastenerParams,
    create_fastener_cutout,
    resolve_fastener,
)
from tslot.tslot_extrusion import TslotExtrusionParams, create_tslot_extrusion
from tslot.tslot_helpers import (
    AlignmentTabParams,
    create_alignment_tab,
    slot_center_offsets,
)
from tslot.tslot_profile import TSlotProfileParams

# ==============================================================================
# Standardized Export Configuration
# ==============================================================================
EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)


@dataclass
class GussetCoreParams:
    """Arm hole counts, multi-slot width, wall thickness, and bracing ribs."""

    holes_x: int = param(
        1,
        label="Holes Along X Arm",
        desc="Number of fastener holes per slot along the horizontal arm",
        min=1, max=4, step=1,
    )
    holes_z: int = param(
        1,
        label="Holes Along Z Arm",
        desc="Number of fastener holes per slot along the vertical arm",
        min=1, max=4, step=1,
    )
    slot_count: int = param(
        1,
        label="Slot Width Count",
        desc="Number of parallel extrusion slots spanned (1 = 1515/4040, 2 = 1530/4080)",
        min=1, max=3, step=1,
    )
    wall_thickness: float = param(
        8.0,
        label="Wall Thickness",
        desc="Thickness of the two mounting flanges",
        unit="mm", min=4.0, max=15.0, step=0.5,
    )
    rib_style: Literal["side_webs", "center_rib", "enclosed", "none"] = param(
        "side_webs",
        label="Rib Style",
        desc="Bracing style: side webs, center rib, enclosed solid, or open L-bracket",
    )
    rib_thickness: float = param(
        5.0,
        label="Rib Thickness",
        desc="Thickness of side webs or center bracing rib",
        unit="mm", min=2.5, max=12.0, step=0.5,
        when={"rib_style": ["side_webs", "center_rib"]},
    )
    arm_length_x: Optional[float] = param(
        None,
        label="X Arm Length Override",
        desc="Custom horizontal arm length (Auto sizes from hole count and profile)",
        unit="mm", min=20.0, max=200.0, step=1.0,
    )
    arm_length_z: Optional[float] = param(
        None,
        label="Z Arm Length Override",
        desc="Custom vertical arm length (Auto sizes from hole count and profile)",
        unit="mm", min=20.0, max=200.0, step=1.0,
    )
    edge_chamfer: float = param(
        1.0,
        label="Outer Edge Chamfer",
        desc="Chamfer on the outer corner and flange tip edges",
        unit="mm", min=0.0, max=3.0, step=0.1,
    )


@base_preset(
    "15 Series 2-Hole Corner Gusset",
    desc="90° corner gusset bracket for 15-series T-slot extrusion with side webs",
)
@dataclass
class GussetParams:
    """Parameters for a 90° T-slot corner gusset bracket."""

    profile: TSlotProfileParams = group(TSlotProfileParams, preset="15_series")
    core: GussetCoreParams = group(GussetCoreParams)
    fastener: FastenerParams = group(
        FastenerParams,
        params={"head_style": "through"},
    )
    tabs: AlignmentTabParams = group(AlignmentTabParams)


def _compute_arm_holes(
    count: int,
    length_override: float | None,
    *,
    wall: float,
    pitch: float,
    head_d: float,
    slot_elongation: float,
) -> tuple[float, list[float]]:
    """Return (arm_length, hole_positions) along an arm starting at 0."""
    min_first = max(wall + head_d * 0.75 + 4.0, pitch * 0.6)
    end_margin = head_d / 2.0 + slot_elongation / 2.0 + 6.0

    if length_override is None:
        holes = [min_first + i * pitch for i in range(count)]
        arm_len = max(pitch, holes[-1] + end_margin)
        return arm_len, holes

    arm_len = max(min_first + end_margin, length_override)
    if count == 1:
        pos = max(min_first, min(arm_len - end_margin, arm_len * 0.55))
        return arm_len, [pos]

    span_start = min_first
    span_end = max(span_start + 1.0, arm_len - end_margin)
    step = (span_end - span_start) / (count - 1)
    return arm_len, [span_start + i * step for i in range(count)]


def _tab_placement(
    arm_len: float,
    holes: list[float],
    *,
    wall: float,
    hole_clear: float,
) -> tuple[float, float] | None:
    """Return (center_pos, tab_length) clear of all holes, or None if too tight."""
    after_start = holes[-1] + hole_clear / 2.0 + 1.5
    after_end = arm_len - 1.5
    if after_end - after_start >= 4.0:
        length = min(12.0, after_end - after_start)
        return (after_start + length / 2.0, length)

    before_start = wall + 2.0
    before_end = holes[0] - hole_clear / 2.0 - 1.5
    if before_end - before_start >= 4.0:
        length = min(12.0, before_end - before_start)
        return ((before_start + before_end) / 2.0, length)

    return None


def _layout(params: GussetParams):
    profile = params.profile
    core = params.core
    wall = core.wall_thickness
    resolved = resolve_fastener(params.fastener, auto_bolt=profile.default_bolt)
    lx, x_holes = _compute_arm_holes(
        core.holes_x,
        core.arm_length_x,
        wall=wall,
        pitch=profile.profile_width,
        head_d=resolved.head_diameter,
        slot_elongation=resolved.slot_elongation,
    )
    lz, z_holes = _compute_arm_holes(
        core.holes_z,
        core.arm_length_z,
        wall=wall,
        pitch=profile.profile_width,
        head_d=resolved.head_diameter,
        slot_elongation=resolved.slot_elongation,
    )
    return resolved, lx, x_holes, lz, z_holes


def _print_transform(params: GussetParams) -> Location:
    """Orient the gusset for support-free FDM printing flush on Z=0.

    Ribbed styles rest flat on their diagonal hypotenuse (with both arms rising at 45°);
    open L-brackets (rib_style='none') lie flat on their side.
    """
    core = params.core
    if core.rib_style == "none":
        width = core.slot_count * params.profile.profile_width - 0.6
        return Pos(0, 0, width / 2.0) * Rot(-90, 0, 0)

    wall = core.wall_thickness
    _, lx, _, lz, _ = _layout(params)
    dx = lx - wall
    dz = lz - wall
    theta = math.pi - math.atan2(dz, dx)
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)
    x1 = lx * cos_t + wall * sin_t
    x2 = wall * cos_t + lz * sin_t
    z_hyp = -lx * sin_t + wall * cos_t
    return Pos(-(x1 + x2) / 2.0, 0, -z_hyp) * Rot(0, math.degrees(theta), 0)


def create_gusset(params: GussetParams) -> Part:
    """Build a 90° T-slot corner gusset bracket."""
    profile = params.profile
    core = params.core
    wall = core.wall_thickness
    width = core.slot_count * profile.profile_width - 0.6

    resolved, lx, x_holes, lz, z_holes = _layout(params)

    y_slots = slot_center_offsets(core.slot_count, profile.profile_width)
    needs_pocket_clearance = core.rib_style in ("enclosed", "center_rib")

    with BuildPart() as bracket:
        with BuildSketch(Plane.XZ):
            Polygon(
                (0, 0),
                (lx, 0),
                (lx, wall),
                (wall, wall),
                (wall, lz),
                (0, lz),
                align=Align.NONE,
            )
        extrude(amount=width / 2.0, both=True)

        rib_poly = [
            (wall - 1.0, wall - 1.0),
            (lx, wall - 1.0),
            (lx, wall),
            (wall, lz),
            (wall - 1.0, lz),
        ]
        if core.rib_style == "side_webs":
            max_side_t = max(2.0, (width - resolved.head_diameter - 2.0) / 2.0)
            rib_t = (
                min(core.rib_thickness, max_side_t)
                if core.slot_count == 1
                else min(core.rib_thickness, width * 0.25)
            )
            for sign in (-1.0, 1.0):
                y_center = sign * (width / 2.0 - rib_t / 2.0)
                with BuildSketch(Plane.XZ.offset(-y_center)):
                    Polygon(*rib_poly, align=Align.NONE)
                extrude(amount=rib_t / 2.0, both=True)
        elif core.rib_style == "center_rib":
            rib_t = min(core.rib_thickness, width * 0.4)
            rib_ys = [0.0]
            if core.slot_count == 3:
                rib_ys.extend([-profile.profile_width / 2.0, profile.profile_width / 2.0])
            for ry in rib_ys:
                with BuildSketch(Plane.XZ.offset(-ry)):
                    Polygon(*rib_poly, align=Align.NONE)
                extrude(amount=rib_t / 2.0, both=True)
        elif core.rib_style == "enclosed":
            with BuildSketch(Plane.XZ):
                Polygon(*rib_poly, align=Align.NONE)
            extrude(amount=width / 2.0, both=True)

        # Fasteners through Arm A (Z=0 face, cutting along -Z).
        for hy in y_slots:
            for hx in x_holes:
                cutter_a = create_fastener_cutout(
                    resolved,
                    depth=wall,
                    head_face_z=wall,
                    head_clearance_above=lz if needs_pocket_clearance else 0.5,
                    min_remaining_wall=3.5,
                    slot_axis="X",
                )
                with Locations((hx, hy, 0)):
                    insert(cutter_a, mode=Mode.SUBTRACT)

        # Fasteners through Arm B (X=0 face, cutting along -X).
        for hy in y_slots:
            for hz in z_holes:
                cutter_b = create_fastener_cutout(
                    resolved,
                    depth=wall,
                    head_face_z=wall,
                    head_clearance_above=lx if needs_pocket_clearance else 0.5,
                    min_remaining_wall=3.5,
                    slot_axis="X",
                )
                with Locations(Pos(0, hy, hz) * Rot(0, 90, 0)):
                    insert(cutter_b, mode=Mode.SUBTRACT)

        # Anti-rotation alignment tabs.
        if params.tabs.enabled:
            hole_clear = resolved.hole_diameter + resolved.slot_elongation
            tab_a = _tab_placement(lx, x_holes, wall=wall, hole_clear=hole_clear)
            if tab_a is not None:
                tx, tlen = tab_a
                tab_part_a = create_alignment_tab(params.tabs, profile, length=tlen)
                for hy in y_slots:
                    insert(Pos(tx, hy, 0) * tab_part_a)

            tab_b = _tab_placement(lz, z_holes, wall=wall, hole_clear=hole_clear)
            if tab_b is not None:
                tz, tlen = tab_b
                tab_part_b = create_alignment_tab(params.tabs, profile, length=tlen)
                for hy in y_slots:
                    insert(Pos(0, hy, tz) * Rot(0, 90, 0) * tab_part_b)

        safe_chamfer = min(core.edge_chamfer, wall * 0.3)
        if safe_chamfer > 0.05:
            outer_coords = {(0.0, 0.0), (lx, 0.0), (0.0, lz)}
            target_edges = [
                e
                for e in bracket.edges().filter_by(Axis.Y)
                if any(
                    abs(e.center().X - ox) < 0.1 and abs(e.center().Z - oz) < 0.1
                    for ox, oz in outer_coords
                )
            ]
            if target_edges:
                chamfer(target_edges, length=safe_chamfer)

    part = _print_transform(params) * bracket.part
    part.label = "Gusset"
    return part


def preview_gusset(params: GussetParams) -> Compound:
    """90° context T-slot extrusion bar(s) mating with the gusset."""
    profile = params.profile
    pw = profile.profile_width
    _, lx, _, lz, _ = _layout(params)
    y_slots = slot_center_offsets(params.core.slot_count, pw)
    xform = _print_transform(params)

    x_start = -pw
    x_end = max(45.0, lx + 15.0)
    z_start = 0.0
    z_end = max(45.0, lz + 15.0)

    bars: list[Part] = []
    for idx, hy in enumerate(y_slots):
        suffix = f" {idx + 1}" if len(y_slots) > 1 else ""
        bar_x = (
            xform
            * Pos((x_start + x_end) / 2.0, hy, -pw / 2.0)
            * Rot(0, 90, 0)
            * create_tslot_extrusion(
                TslotExtrusionParams(profile=profile, length=x_end - x_start, centered=True)
            )
        )
        bar_x.label = f"Reference Extrusion X{suffix}"
        bars.append(bar_x)

        bar_z = (
            xform
            * Pos(-pw / 2.0, hy, (z_start + z_end) / 2.0)
            * create_tslot_extrusion(
                TslotExtrusionParams(profile=profile, length=z_end - z_start, centered=True)
            )
        )
        bar_z.label = f"Reference Extrusion Z{suffix}"
        bars.append(bar_z)

    return Compound(children=bars)


def export_filename(params: GussetParams) -> str:
    return (
        f"gusset_{params.profile.profile_width:g}mm_"
        f"{params.core.holes_x}x{params.core.holes_z}h_{params.core.rib_style}"
    )


if __name__ == "__main__":
    params = GussetParams()
    part = create_gusset(params)
    run_model(
        part,
        export_filename(params),
        preview=preview_gusset(params),
        stl=EXPORT_STL,
        step=EXPORT_STEP,
    )
