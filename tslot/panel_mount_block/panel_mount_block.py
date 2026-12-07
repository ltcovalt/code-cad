"""TNUTZ-style quarter-turn flush panel mount block with captive square nut.

Locks into a T-slot extrusion with a 90° drop-in turn and mounts a panel flush
with the outer face of the extrusion using a captive square nut (default M6)
with optional sliding adjustment travel.
"""

from __future__ import annotations

from dataclasses import dataclass

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Color,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Part,
    Plane,
    Pos,
    SlotCenterToCenter,
    extrude,
    fillet,
    insert,
)
from slidercad import default_preset, group, param, register_libraries, run_model

register_libraries(__file__)
from tslot.quarter_turn_lug import QuarterTurnLugParams, create_quarter_turn_lug
from tslot.tslot_profile import TSlotProfileParams, create_tslot_profile

# ==============================================================================
# Standardized Export Configuration
# ==============================================================================
EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)


@dataclass
class PanelBlockCoreParams:
    """Panel thickness, flush setback, and outer block dimensions."""

    panel_thickness: float = param(
        6.35,
        label="Panel Thickness",
        desc="Thickness of the panel mounted flush to the outer extrusion face (1/4\" = 6.35)",
        unit="mm", min=1.5, max=15.0, step=0.05,
    )
    flush_offset: float = param(
        0.0,
        label="Flush Setback Offset",
        desc="Extra inward setback for gasket or recess (0 = panel outer face flush with extrusion)",
        unit="mm", min=-5.0, max=10.0, step=0.1,
    )
    block_length: float = param(
        26.0,
        label="Block Length (Along Slot)",
        desc="Length of the block parallel to the extrusion slot",
        unit="mm", min=18.0, max=50.0, step=1.0,
    )
    block_depth: float = param(
        22.0,
        label="Block Depth (From Extrusion)",
        desc="Projection of the block from the extrusion slot face into the panel opening",
        unit="mm", min=14.0, max=40.0, step=0.5,
    )
    bolt_edge_offset: float = param(
        12.0,
        label="Bolt Center Offset",
        desc="Distance from the extrusion slot face to the panel bolt centerline",
        unit="mm", min=7.0, max=30.0, step=0.5,
    )
    top_wall_thickness: float = param(
        2.6,
        label="Roof Thickness Above Nut",
        desc="Solid wall thickness between panel mounting face and square nut pocket",
        unit="mm", min=1.4, max=6.0, step=0.1,
    )


@dataclass
class SquareNutParams:
    """Captive square nut pocket and panel bolt slot dimensions."""

    nut_width: float = param(
        10.0,
        label="Square Nut Width",
        desc="Width across flats of the captive square nut (M6 DIN 557/562 = 10.0)",
        unit="mm", min=5.0, max=16.0, step=0.1,
    )
    nut_thickness: float = param(
        5.0,
        label="Square Nut Thickness",
        desc="Thickness of the square nut (M6 DIN 557 = 5.0, DIN 562 thin = 3.2)",
        unit="mm", min=2.0, max=8.0, step=0.1,
    )
    nut_clearance: float = param(
        0.3,
        label="Nut Pocket Clearance",
        desc="Total clearance added to nut width and thickness",
        unit="mm", min=0.1, max=0.8, step=0.05,
    )
    bolt_hole_diameter: float = param(
        6.6,
        label="Panel Bolt Clearance",
        desc="Clearance hole diameter for the panel mounting bolt (M6 = 6.6)",
        unit="mm", min=3.2, max=10.0, step=0.1,
    )
    slide_travel: float = param(
        6.0,
        label="Nut Slide Travel",
        desc="Sliding adjustment travel along the slot axis to forgive panel hole alignment (0 = fixed pocket)",
        unit="mm", min=0.0, max=16.0, step=0.5,
    )


@default_preset(
    "15 Series 1/4\" Flush Panel Block (M6)",
    desc="TNUTZ-style quarter-turn flush panel mount block for 1/4\" panels with captive M6 square nut",
)
@dataclass
class PanelMountBlockParams:
    """Parameters for a quarter-turn flush panel mount block."""

    profile: TSlotProfileParams = group(TSlotProfileParams)
    lug: QuarterTurnLugParams = group(
        QuarterTurnLugParams,
        hide=("profile",),
    )
    panel: PanelBlockCoreParams = group(PanelBlockCoreParams)
    nut: SquareNutParams = group(SquareNutParams)


def _layout(params: PanelMountBlockParams) -> tuple[float, float]:
    """Return ``(z_mount, z_bottom)`` shared by the printable block and context preview."""
    profile = params.profile
    panel = params.panel
    nut = params.nut

    z_mount = (profile.profile_width / 2.0) - panel.panel_thickness - panel.flush_offset
    lug_half_z = (profile.slot_inner_width - 2.0 * params.lug.cavity_clearance) / 2.0
    pocket_h = nut.nut_thickness + nut.nut_clearance
    nut_z_bottom = z_mount - panel.top_wall_thickness - pocket_h
    z_bottom = min(-lug_half_z, nut_z_bottom - 2.0)

    if z_mount <= z_bottom + 6.0:
        raise ValueError(
            "Panel thickness + flush setback leaves insufficient block height inside the extrusion width."
        )
    return z_mount, z_bottom


def create_panel_mount_block(params: PanelMountBlockParams) -> Part:
    """Build a quarter-turn flush panel mount block."""
    profile = params.profile
    panel = params.panel
    nut = params.nut

    z_mount, z_bottom = _layout(params)
    pocket_h = nut.nut_thickness + nut.nut_clearance
    pocket_w = nut.nut_width + nut.nut_clearance
    nut_z_bottom = z_mount - panel.top_wall_thickness - pocket_h

    effective_travel = min(nut.slide_travel, max(0.0, panel.block_length - pocket_w - 4.0))
    pocket_len_y = pocket_w + effective_travel

    x_pocket_min = max(3.5, panel.bolt_edge_offset - pocket_w / 2.0)
    x_bolt = x_pocket_min + pocket_w / 2.0
    block_height = z_mount - z_bottom

    with BuildPart() as block:
        with Locations((0, 0, z_bottom)):
            Box(
                panel.block_depth,
                panel.block_length,
                block_height,
                align=(Align.MIN, Align.CENTER, Align.MIN),
            )
        outer_v_edges = [
            e
            for e in block.edges().filter_by(Axis.Z)
            if e.center().X > panel.block_depth * 0.5
        ]
        if outer_v_edges:
            fillet(outer_v_edges, radius=2.0)

        insert(create_quarter_turn_lug(params.lug, profile=profile, overlap=1.0))

        # Captive square nut pocket entering from the +X outer face.
        with Locations((x_pocket_min, 0, nut_z_bottom)):
            Box(
                panel.block_depth - x_pocket_min + 1.0,
                pocket_len_y,
                pocket_h,
                align=(Align.MIN, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # Panel bolt clearance slot/hole all the way through Z so long bolts never bottom out.
        if effective_travel > 0.0:
            slot_plane = Plane(
                origin=(x_bolt, 0.0, z_mount + 0.5),
                x_dir=(0, 1, 0),
                z_dir=(0, 0, 1),
            )
            with BuildSketch(slot_plane):
                SlotCenterToCenter(effective_travel, nut.bolt_hole_diameter)
            extrude(amount=-(block_height + 1.0), mode=Mode.SUBTRACT)
        else:
            with Locations((x_bolt, 0, z_bottom - 0.5)):
                Cylinder(
                    radius=nut.bolt_hole_diameter / 2.0,
                    height=block_height + 1.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

    part = block.part
    part.label = "Panel Mount Block"
    return part


def preview_panel_mount_block(params: PanelMountBlockParams) -> Compound:
    """Context T-slot extrusion bar and mating panel."""
    z_mount, _ = _layout(params)
    profile = params.profile
    panel = params.panel

    ref_bar = Pos(-profile.profile_width / 2.0, 0, 0) * create_tslot_profile(
        profile,
        length=60.0,
    )
    ref_bar.label = "Reference Extrusion"

    ref_panel = Pos(0.5, 0, z_mount) * Box(
        45.0,
        50.0,
        panel.panel_thickness,
        align=(Align.MIN, Align.CENTER, Align.MIN),
    )
    ref_panel.label = "Reference Panel"
    ref_panel.color = Color(0.35, 0.62, 0.85, 0.28)
    return Compound(children=[ref_bar, ref_panel])


def export_filename(params: PanelMountBlockParams) -> str:
    return (
        f"panel_mount_block_{params.profile.profile_width:g}mm_"
        f"p{params.panel.panel_thickness:g}mm"
    )


if __name__ == "__main__":
    params = PanelMountBlockParams()
    part = create_panel_mount_block(params)
    run_model(
        part,
        export_filename(params),
        preview=preview_panel_mount_block(params),
        stl=EXPORT_STL,
        step=EXPORT_STEP,
    )
