"""Replacement for the large thumb key at the tip of the Dygma Defy's thumb cluster."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from build123d import *
from slidercad import export_layout, group, param

MODEL_NAME: str = "Dygma Defy Thumb Key"

# Kailh Choc V1 (PG1350) switch, from its datasheet.
SLOT_SPACING = 5.7
SLOT_THICKNESS = 1.2
SLOT_WIDTH = 3.0
STEM_LENGTH, STEM_WIDTH = 11.0, 4.7
SWITCH_TRAVEL = 3.0
STEM_ABOVE_PLATE = 5.0
# Room the switch housing needs inside the rim at full travel, along and across the prongs.
HOUSING_ROOM = (15.0, 14.2)

# Kailh Choc V1 stabilizer stem: a cross that plugs into the cap.
CROSS_LENGTH = 4.2
CROSS_ARM = 1.0
SOCKET_RADIUS = 3.2
SOCKET_DROP = 1.8
SOCKET_RISE = 0.4

CORNER_RADIUS = 1.0
# Rounding the top edge needs a radius smaller than the corners it runs around.
MAX_EDGE_RADIUS = 0.8
PLATE_THICKNESS = 1.6
PRONG_ROOT_FILLET = 0.2
PRONG_TIP_CHAMFER = 0.25
# Tallest 45° slope between the walls and the ceiling.
MAX_SLOPE = 2.4


@dataclass
class ShapeParams:
    """Outline and height of the key, seen from above."""

    length: float = param(
        38.8,
        description="Overall length, along the long straight edge beside the other thumb keys",
        unit="mm",
        min=34.0,
        max=44.0,
        step=0.1,
    )
    inner_width: float = param(
        16.0,
        description="Width of the square end, nearest the palm rest",
        unit="mm",
        min=14.0,
        max=20.0,
        step=0.1,
    )
    outer_width: float = param(
        18.3,
        description="Width at the rounded end, measured to where the two edges would meet",
        unit="mm",
        min=15.0,
        max=22.0,
        step=0.1,
    )
    outer_slant: float = param(
        7.8,
        description="How far the rounded end leans in from the tip of the long edge",
        unit="mm",
        min=0.0,
        max=11.0,
        step=0.1,
    )
    outer_radius: float = param(
        12.2,
        description="Radius of the large rounded corner",
        unit="mm",
        min=2.0,
        max=15.0,
        step=0.1,
    )
    height: float = param(
        5.5,
        description="Height from the bottom of the rim to the highest point of the key",
        unit="mm",
        min=4.0,
        max=10.0,
        step=0.1,
        when={"piece": "key"},
        callout=("warning", "Estimated: measure your old key"),
    )
    crown: float = param(
        0.6,
        description="How much higher the middle is than the long edges",
        unit="mm",
        min=0.0,
        max=1.5,
        step=0.1,
        when={"piece": "key"},
    )
    edge_radius: float = param(
        0.6,
        description="Rounding of the edge around the top",
        unit="mm",
        min=0.0,
        max=MAX_EDGE_RADIUS,
        step=0.1,
        when={"piece": "key"},
    )


@dataclass
class WallParams:
    """Thickness of the shell."""

    wall_thickness: float = param(
        1.5,
        description="Thickness of the side walls; the rim stays thinner beside the switch, which needs the room",
        unit="mm",
        min=0.9,
        max=4.0,
        step=0.1,
    )
    top_thickness: float = param(
        1.4,
        description="Thickness of the top at its thinnest",
        unit="mm",
        min=0.8,
        max=3.0,
        step=0.1,
    )
    rim_depth: float = param(
        1.2,
        description="How far the rim hangs below the base of the prongs",
        unit="mm",
        min=0.0,
        max=STEM_ABOVE_PLATE - SWITCH_TRAVEL - 0.2,
        step=0.1,
    )


@dataclass
class ProngParams:
    """The two prongs that push into the switch."""

    length: float = param(
        3.0,
        description="How far the prongs reach into the switch",
        unit="mm",
        min=1.5,
        max=4.5,
        step=0.1,
    )
    clearance: float = param(
        0.03,
        description="Gap on each side of a prong in its slot; lower grips harder",
        unit="mm",
        min=-0.05,
        max=0.15,
        step=0.01,
    )
    direction: Literal["along", "across"] = param(
        "along",
        description="Whether the two prongs sit side by side along the long edge or across it",
    )
    from_inner_end: float = param(
        18.0,
        description="Distance from the square end to the point midway between the prongs",
        unit="mm",
        min=16.0,
        max=22.0,
        step=0.1,
    )
    from_long_edge: float = param(
        8.7,
        description="Distance from the long straight edge to the point midway between the prongs",
        unit="mm",
        min=8.0,
        max=10.0,
        step=0.1,
    )


@dataclass
class StabilizerParams:
    """Sockets for the stabilizer stems on either side of the switch."""

    enabled: bool = param(True, description="Add a socket for each stabilizer stem")
    spacing: float = param(
        24.0,
        description="Distance between the centers of the two stabilizer stems",
        unit="mm",
        min=22.0,
        max=26.0,
        step=0.1,
        when={"enabled": True},
    )
    clearance: float = param(
        0.08,
        description="Gap on each side of the stem in its socket; lower grips harder",
        unit="mm",
        min=0.0,
        max=0.25,
        step=0.01,
        when={"enabled": True},
    )


@dataclass
class DefyThumbKeyParams:
    piece: Literal["key", "test_plate"] = param(
        "key",
        description="Print the whole key, or a thin plate that checks its outline, prongs and sockets",
    )
    side: Literal["left", "right"] = param("left", description="Which half of the keyboard the key is for")
    prongs: ProngParams = group(
        ProngParams,
        callout=("warning", "Position is estimated: measure your old key or print the test plate first"),
    )
    walls: WallParams = group(WallParams, when={"piece": "key"})
    shape: ShapeParams = group(ShapeParams)
    stabilizer: StabilizerParams = group(
        StabilizerParams,
        callout="Made for Kailh Choc V1 stabilizers: check that your old key has cross-shaped sockets",
    )


def _outline(params: DefyThumbKeyParams, inset: float = 0.0) -> Sketch:
    """Left key's outline from above, with the switch at the origin and the long edge toward +Y."""
    shape, prongs = params.shape, params.prongs
    left, top = -prongs.from_inner_end, prongs.from_long_edge
    # Rounding the pointed tip shortens it, so start from a longer one: length is what calipers read.
    tip_angle = math.atan2(shape.outer_width, shape.outer_slant)
    tip = left + shape.length + CORNER_RADIUS * (1 / math.tan(tip_angle / 2) - 1)
    outer_corner = (tip - shape.outer_slant, top - shape.outer_width)
    with BuildSketch() as sketch:
        Polygon(
            (left, top),
            (left, top - shape.inner_width),
            outer_corner,
            (tip, top),
            align=None,
        )
        fillet(sketch.vertices().sort_by_distance(outer_corner)[1:], CORNER_RADIUS)
        fillet(sketch.vertices().sort_by_distance(outer_corner)[0], shape.outer_radius)
        if inset:
            offset(amount=-inset, kind=Kind.INTERSECTION)
    return sketch.sketch


def _socket_centers(params: DefyThumbKeyParams) -> list[tuple[float, float]]:
    if not params.stabilizer.enabled:
        return []
    return [(-params.stabilizer.spacing / 2, 0.0), (params.stabilizer.spacing / 2, 0.0)]


def _prong_turn(params: DefyThumbKeyParams) -> Rot:
    return Rot(Z=90 if params.prongs.direction == "across" else 0)


def _lift(params: DefyThumbKeyParams) -> float:
    """Height of the prongs' base when the lowest point of the part is at Z = 0."""
    lowest = [params.prongs.length]
    if params.stabilizer.enabled:
        lowest.append(SOCKET_DROP)
    if params.piece == "key":
        lowest.append(params.walls.rim_depth)
    return max(lowest)


def _place(shape: Shape, params: DefyThumbKeyParams) -> Shape:
    """Move a shape built as a left key, with the prongs' base at Z = 0, to where the part goes."""
    if params.side == "right":
        shape = mirror(shape, about=Plane.YZ)
    return Pos(Z=_lift(params)) * shape


def _shell(params: DefyThumbKeyParams) -> tuple[Part, float]:
    """Return the hollow key without its prongs and sockets, and the height of its ceiling."""
    shape, walls = params.shape, params.walls
    edge_z = shape.height - walls.rim_depth - shape.crown
    ceiling = max(0.0, edge_z - walls.top_thickness)
    with BuildPart() as solid:
        with BuildSketch(Plane.XY.offset(-walls.rim_depth)):
            insert(_outline(params))
        extrude(amount=shape.height)
        if shape.crown > 0:
            half = shape.outer_width / 2
            radius = (half**2 + shape.crown**2) / (2 * shape.crown)
            with Locations((0, params.prongs.from_long_edge - half, edge_z + shape.crown - radius)):
                Cylinder(radius, 4 * shape.length, rotation=(0, 90, 0), mode=Mode.INTERSECT)
        if shape.edge_radius > 0:
            fillet(solid.faces().sort_by(Axis.Z)[-1].edges(), min(shape.edge_radius, MAX_EDGE_RADIUS))

    room = _outline(params, inset=walls.wall_thickness)
    slope = min(ceiling, MAX_SLOPE)
    with BuildPart() as shell:
        insert(solid)
        with BuildSketch(Plane.XY.offset(-walls.rim_depth)):
            insert(room)
        extrude(amount=walls.rim_depth + ceiling - slope, mode=Mode.SUBTRACT)
        if slope > 0:
            with BuildSketch(Plane.XY.offset(ceiling - slope)):
                insert(room)
            extrude(amount=slope, taper=45, mode=Mode.SUBTRACT)
        if walls.rim_depth > 0:
            with BuildSketch(Plane.XY.offset(-walls.rim_depth)):
                insert(_prong_turn(params) * Rectangle(*HOUSING_ROOM))
            extrude(amount=walls.rim_depth, mode=Mode.SUBTRACT)
    return shell.part, ceiling


def _mounts(params: DefyThumbKeyParams, ceiling: float) -> Part:
    """Blocks behind the prongs and around the sockets, flared so they print on edge without support."""
    with BuildPart() as mounts:
        if ceiling > 0:
            with BuildSketch():
                insert(_prong_turn(params) * Rectangle(STEM_LENGTH, STEM_WIDTH))
            extrude(amount=ceiling, taper=-45)
        for center in _socket_centers(params):
            with BuildSketch(Plane.XY.offset(-SOCKET_DROP)):
                with Locations(center):
                    Circle(SOCKET_RADIUS)
            extrude(amount=SOCKET_DROP)
            if ceiling > 0:
                with Locations((*center, 0)):
                    Cone(
                        SOCKET_RADIUS,
                        SOCKET_RADIUS + ceiling,
                        ceiling,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                    )
        # Keep a mount near the end of the key inside its walls.
        with BuildSketch(Plane.XY.offset(-SOCKET_DROP)):
            insert(_outline(params))
        extrude(amount=SOCKET_DROP + ceiling, mode=Mode.INTERSECT)
    return mounts.part


def create(params: DefyThumbKeyParams) -> Part:
    """Build the key as it sits on the keyboard, with its prongs down."""
    prongs = params.prongs
    if params.piece == "test_plate":
        shell, ceiling = extrude(_outline(params), PLATE_THICKNESS), 0.0
    else:
        shell, ceiling = _shell(params)

    prong_x = [-SLOT_SPACING / 2, SLOT_SPACING / 2]
    turn = _prong_turn(params)
    with BuildPart() as key:
        insert(shell)
        if ceiling > 0 or params.stabilizer.enabled:
            insert(_mounts(params, ceiling))
        for center in _socket_centers(params):
            gap = 2 * params.stabilizer.clearance
            with BuildSketch(Plane.XY.offset(-SOCKET_DROP)):
                with Locations(center):
                    Rectangle(CROSS_LENGTH + gap, CROSS_ARM + gap)
                    Rectangle(CROSS_ARM + gap, CROSS_LENGTH + gap)
            extrude(amount=SOCKET_DROP + SOCKET_RISE, mode=Mode.SUBTRACT)

        with BuildPart(mode=Mode.PRIVATE) as prong:
            Box(
                SLOT_THICKNESS - 2 * prongs.clearance,
                SLOT_WIDTH - 2 * prongs.clearance,
                prongs.length,
                align=(Align.CENTER, Align.CENTER, Align.MAX),
            )
            chamfer(prong.faces().sort_by(Axis.Z)[0].edges(), PRONG_TIP_CHAMFER)
        centers = [turn * Pos(x) for x in prong_x]
        for center in centers:
            insert(center * prong.part)
        roots = [
            edge
            for edge in key.edges()
            if abs(edge.center().Z) < 1e-4
            and any((edge.center() - center.position).length < SLOT_WIDTH / 2 + 0.1 for center in centers)
        ]
        fillet(roots, PRONG_ROOT_FILLET)
    return _place(key.part, params)


def reference(params: DefyThumbKeyParams) -> Compound:
    """Show the switch, and the stabilizer stems, with the key at rest."""
    top = -SWITCH_TRAVEL
    with BuildPart() as switch:
        with BuildSketch(Plane.XY.offset(-STEM_ABOVE_PLATE)):
            Rectangle(15.0, 15.0)
        extrude(amount=0.8)
        with BuildSketch(Plane.XY.offset(-STEM_ABOVE_PLATE)):
            Rectangle(13.8, 13.8)
        extrude(amount=STEM_ABOVE_PLATE + top)
        with BuildSketch(Plane.XY.offset(-STEM_ABOVE_PLATE)):
            Rectangle(STEM_LENGTH, STEM_WIDTH)
        extrude(amount=STEM_ABOVE_PLATE)
        with BuildSketch(Plane.XY.offset(-STEM_ABOVE_PLATE)):
            with GridLocations(SLOT_SPACING, 0, 2, 1):
                Rectangle(SLOT_THICKNESS, SLOT_WIDTH)
        extrude(amount=STEM_ABOVE_PLATE, mode=Mode.SUBTRACT)
    shapes = [_prong_turn(params) * switch.part]
    shapes[0].label = "Reference Choc V1 Switch"
    for center in _socket_centers(params):
        with BuildPart() as stem:
            with BuildSketch(Plane.XY.offset(-SOCKET_DROP)):
                with Locations(center):
                    Rectangle(CROSS_LENGTH, CROSS_ARM)
                    Rectangle(CROSS_ARM, CROSS_LENGTH)
            extrude(amount=SOCKET_DROP + SOCKET_RISE / 2)
        stem.part.label = "Reference Stabilizer Stem"
        shapes.append(stem.part)
    placed = []
    for shape in shapes:
        moved = _place(shape, params)
        moved.label = shape.label
        placed.append(moved)
    return Compound(children=placed)


@export_layout("3D print")
def print_flat(part: Part, params: DefyThumbKeyParams) -> Part:
    """The key on its long straight edge, so layers run along the prongs; the test plate prongs up."""
    return Rot(X=180 if params.piece == "test_plate" else -90) * part


def export_filename(params: DefyThumbKeyParams) -> str:
    suffix = "_test_plate" if params.piece == "test_plate" else ""
    return f"defy_thumb_key_{params.side}{suffix}"


if __name__ == "__main__":
    from slidercad import main

    main()
