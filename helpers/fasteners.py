"""Reusable parametric fastener specifications and 3D hole-cutout builders.

Shared hardware helper intended to be imported by models across domains without
exposing a standalone model or cluttering SliderCAD's Explorer.
"""

from __future__ import annotations

__role__ = "helper"

from dataclasses import dataclass
import math
from typing import Literal, Optional

from build123d import (
    Align,
    BuildPart,
    BuildSketch,
    Cone,
    Cylinder,
    Locations,
    Part,
    Plane,
    Rot,
    SlotCenterToCenter,
    extrude,
    loft,
)
from slidercad import param

BoltSize = Literal["auto", "5/16", "1/4", "M8", "M6", "M5", "M4", "M3", "custom"]
HeadStyle = Literal["through", "counterbore", "countersunk"]


@dataclass(frozen=True)
class BoltSpec:
    """Standard clearance and head dimensions (mm) for a nominal bolt size."""

    clearance_diameter: float
    shcs_head_diameter: float
    shcs_head_depth: float
    countersink_diameter: float
    countersink_angle: float


BOLT_SPECS: dict[str, BoltSpec] = {
    "5/16": BoltSpec(8.4, 13.2, 8.4, 16.5, 82.0),
    "1/4": BoltSpec(6.8, 10.4, 6.8, 13.5, 82.0),
    "M8": BoltSpec(8.5, 13.8, 8.4, 16.8, 90.0),
    "M6": BoltSpec(6.5, 10.8, 6.4, 12.8, 90.0),
    "M5": BoltSpec(5.5, 9.2, 5.4, 10.6, 90.0),
    "M4": BoltSpec(4.5, 7.6, 4.4, 8.6, 90.0),
    "M3": BoltSpec(3.4, 6.0, 3.4, 6.5, 90.0),
}


@dataclass
class FastenerParams:
    """Fastener size, head style, and optional slot elongation."""

    bolt_size: BoltSize = param(
        "auto",
        label="Bolt Size",
        desc="Nominal bolt size ('auto' follows the selected T-slot profile)",
    )
    head_style: HeadStyle = param(
        "counterbore",
        label="Head Style",
        desc="Plain through hole, SHCS counterbore, or flat-head countersink",
    )
    hole_diameter: float = param(
        8.4,
        label="Hole Diameter",
        desc="Custom through-hole clearance diameter",
        unit="mm", min=2.0, max=20.0, step=0.1,
        when={"bolt_size": "custom"},
    )
    head_diameter: float = param(
        13.2,
        label="Head Diameter",
        desc="Custom counterbore or countersink outer diameter",
        unit="mm", min=4.0, max=32.0, step=0.1,
        when={"bolt_size": "custom", "head_style": ["counterbore", "countersunk"]},
    )
    head_depth: Optional[float] = param(
        None,
        label="Counterbore Depth",
        desc="Counterbore pocket depth (Auto uses standard SHCS head height)",
        unit="mm", min=1.0, max=20.0, step=0.1,
        when={"head_style": "counterbore"},
    )
    slot_elongation: float = param(
        0.0,
        label="Slot Elongation",
        desc="Extra center-to-center slot travel for alignment adjustability (0 = round hole)",
        unit="mm", min=0.0, max=20.0, step=0.5,
    )


@dataclass(frozen=True)
class ResolvedFastener:
    """Concrete fastener dimensions resolved from FastenerParams and profile defaults."""

    hole_diameter: float
    head_style: HeadStyle
    head_diameter: float
    head_depth: float
    countersink_angle: float
    slot_elongation: float


def resolve_fastener(
    params: FastenerParams,
    *,
    auto_bolt: str = "5/16",
) -> ResolvedFastener:
    """Resolve ``FastenerParams`` into concrete dimensions using ``BOLT_SPECS``."""
    if params.bolt_size == "custom":
        hole_d = max(1.5, params.hole_diameter)
        head_d = max(hole_d + 0.5, params.head_diameter)
        default_head_depth = hole_d
        cs_angle = 90.0
    else:
        key = auto_bolt if params.bolt_size == "auto" else params.bolt_size
        spec = BOLT_SPECS.get(key, BOLT_SPECS["5/16"])
        hole_d = spec.clearance_diameter
        head_d = (
            spec.countersink_diameter
            if params.head_style == "countersunk"
            else spec.shcs_head_diameter
        )
        default_head_depth = spec.shcs_head_depth
        cs_angle = spec.countersink_angle

    head_depth = (
        params.head_depth if params.head_depth is not None else default_head_depth
    )
    return ResolvedFastener(
        hole_diameter=hole_d,
        head_style=params.head_style,
        head_diameter=max(hole_d + 0.4, head_d),
        head_depth=max(0.5, head_depth),
        countersink_angle=cs_angle,
        slot_elongation=max(0.0, params.slot_elongation),
    )


def _extrude_profile_along_neg_z(
    *,
    diameter: float,
    z_top: float,
    height: float,
    slot_elongation: float,
    slot_axis: Literal["X", "Y"],
) -> None:
    """Create a round or slotted prism inside the active BuildPart from z_top downward."""
    if height <= 0.0:
        return
    if slot_elongation <= 0.0:
        with Locations((0, 0, z_top)):
            Cylinder(
                radius=diameter / 2.0,
                height=height,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
            )
        return

    rot_z = 90.0 if slot_axis == "Y" else 0.0
    with BuildSketch(Plane.XY.offset(z_top) * Rot(0, 0, rot_z)):
        SlotCenterToCenter(slot_elongation, diameter)
    extrude(amount=-height)


def create_fastener_cutout(
    resolved: ResolvedFastener,
    *,
    depth: float,
    head_face_z: float = 0.0,
    head_clearance_above: float = 0.5,
    min_remaining_wall: float = 2.5,
    slot_axis: Literal["X", "Y"] = "X",
) -> Part:
    """Build a single solid cutter for a through, counterbored, or countersunk fastener."""
    through_bottom = head_face_z - depth - 0.5
    through_top = head_face_z + head_clearance_above
    through_height = through_top - through_bottom

    with BuildPart() as cutter:
        _extrude_profile_along_neg_z(
            diameter=resolved.hole_diameter,
            z_top=through_top,
            height=through_height,
            slot_elongation=resolved.slot_elongation,
            slot_axis=slot_axis,
        )

        if resolved.head_style == "counterbore":
            max_cb_depth = max(0.0, depth - min_remaining_wall)
            cb_depth = min(resolved.head_depth, max_cb_depth)
            cb_top = head_face_z + head_clearance_above
            cb_height = cb_depth + head_clearance_above
            if cb_height > 0.0 and cb_depth > 0.0:
                _extrude_profile_along_neg_z(
                    diameter=resolved.head_diameter,
                    z_top=cb_top,
                    height=cb_height,
                    slot_elongation=resolved.slot_elongation,
                    slot_axis=slot_axis,
                )
        elif resolved.head_style == "countersunk":
            half_angle_rad = math.radians(resolved.countersink_angle / 2.0)
            radial_delta = (resolved.head_diameter - resolved.hole_diameter) / 2.0
            raw_cs_depth = radial_delta / max(0.1, math.tan(half_angle_rad))
            cs_depth = min(raw_cs_depth, max(0.6, depth - 0.5))

            if resolved.slot_elongation <= 0.0:
                with Locations((0, 0, head_face_z - cs_depth)):
                    Cone(
                        bottom_radius=resolved.hole_diameter / 2.0,
                        top_radius=resolved.head_diameter / 2.0,
                        height=cs_depth,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                    )
            else:
                rot_z = 90.0 if slot_axis == "Y" else 0.0
                with BuildSketch(Plane.XY.offset(head_face_z) * Rot(0, 0, rot_z)) as sk_top:
                    SlotCenterToCenter(resolved.slot_elongation, resolved.head_diameter)
                with BuildSketch(Plane.XY.offset(head_face_z - cs_depth) * Rot(0, 0, rot_z)) as sk_bot:
                    SlotCenterToCenter(resolved.slot_elongation, resolved.hole_diameter)
                loft([sk_top.sketch, sk_bot.sketch])

            if head_clearance_above > 0.0:
                _extrude_profile_along_neg_z(
                    diameter=resolved.head_diameter,
                    z_top=head_face_z + head_clearance_above,
                    height=head_clearance_above,
                    slot_elongation=resolved.slot_elongation,
                    slot_axis=slot_axis,
                )
        elif head_clearance_above > 0.5:
            _extrude_profile_along_neg_z(
                diameter=resolved.head_diameter,
                z_top=head_face_z + head_clearance_above,
                height=head_clearance_above,
                slot_elongation=resolved.slot_elongation,
                slot_axis=slot_axis,
            )

    return cutter.part
