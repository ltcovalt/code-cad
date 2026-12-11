"""Support-free 2-piece quarter-turn flush panel mount block.

Consists of two support-free printable pieces joined by a vertical sliding
half-dovetail with a self-supporting 45° sloped top stop:
- **Main Block** (prints upright on Z=0): flat back with 45°-topped vertical
  dovetail socket and vertical panel mounting interface supporting 3D-printed
  ISO/UNC internal threads (default, zero bridging), a brass heat-set insert
  (zero bridging), or a side-entry captive square nut pocket with a 2-step
  bridge ceiling (no midair slot perimeters).
- **Quarter-Turn Lug Insert** (prints flat on its side on Z=0): drop-in 90°
  locking T-lug with continuous horizontal layer lines through its dovetail
  tenon, neck, and locking wings.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Color,
    Compound,
    Cone,
    Cylinder,
    Locations,
    Mode,
    Part,
    Plane,
    Pos,
    Rot,
    SlotCenterToCenter,
    extrude,
    fillet,
    insert,
)
from slidercad import base_preset, group, param, register_libraries, run_model

register_libraries(__file__)
from helpers.fasteners import (
    HEAT_SET_SPECS,
    SELF_TAP_SPECS,
    THREAD_SPECS,
    HeatSetSize,
    SelfTapSize,
    ThreadSize,
    create_internal_thread_features,
)
from tslot.tslot_extrusion import TslotExtrusionParams, create_tslot_extrusion
from tslot.quarter_turn_lug import (
    DovetailSpec,
    QuarterTurnLugParams,
    compute_dovetail_spec,
    create_lug_dovetail_socket,
    create_quarter_turn_lug,
    orient_lug_for_print,
)
from tslot.tslot_profile import TSlotProfileParams

# ==============================================================================
# Standardized Export Configuration
# ==============================================================================
EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)


@dataclass
class PanelBlockCoreParams:
    """Output mode, panel setback, block envelope, and dovetail fit."""

    part_mode: Literal["print_plate", "assembled", "block", "lug"] = param(
        "print_plate",
        label="Part Output",
        desc="Both pieces flat on Z=0 for support-free printing, assembled preview, or a single piece",
    )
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
        unit="mm", min=18.0, max=50.0, step=0.5,
    )
    block_depth: float = param(
        22.0,
        label="Block Depth (From Extrusion)",
        desc="Projection of the block from the extrusion slot face into the panel opening",
        unit="mm", min=18.0, max=40.0, step=0.5,
    )
    bolt_edge_offset: float = param(
        13.0,
        label="Bolt Center Offset",
        desc="Distance from the extrusion slot face to the panel bolt centerline",
        unit="mm", min=8.5, max=30.0, step=0.1,
    )
    top_wall_thickness: float = param(
        2.6,
        label="Roof Thickness Above Nut",
        desc="Solid wall thickness between panel mounting face and square nut pocket",
        unit="mm", min=1.6, max=6.0, step=0.1,
        when={"fastener.fastener_type": "square_nut"},
    )


@dataclass
class PanelFastenerParams:
    """Panel mounting interface: printed threads, self-tapping pilot, heat-set insert, or square nut."""

    fastener_type: Literal["printed_thread", "self_tapping", "heat_set_insert", "square_nut"] = param(
        "printed_thread",
        label="Fastener Style",
        desc="3D-printed internal threads, self-tapping pilot hole, brass heat-set insert, or side-entry square nut",
    )
    # --- Printed internal threads ---
    thread_size: ThreadSize = param(
        "M6",
        label="Thread Size",
        desc="Standard ISO metric or UNC printed internal thread size",
        when={"fastener_type": "printed_thread"},
    )
    thread_diameter: float = param(
        6.0,
        label="Custom Major Diameter",
        desc="Nominal major diameter of the custom printed thread",
        unit="mm", min=3.0, max=12.0, step=0.1,
        when={"fastener_type": "printed_thread", "thread_size": "custom"},
    )
    thread_pitch: float = param(
        1.0,
        label="Custom Thread Pitch",
        desc="Pitch of the custom printed thread",
        unit="mm", min=0.5, max=2.0, step=0.05,
        when={"fastener_type": "printed_thread", "thread_size": "custom"},
    )
    thread_clearance: float = param(
        0.3,
        label="Thread Fit Clearance",
        desc="Diametral FDM clearance added to the internal thread for smooth metal-bolt engagement",
        unit="mm", min=0.0, max=0.8, step=0.05,
        when={"fastener_type": "printed_thread"},
    )
    # --- Self-tapping pilot hole ---
    tap_size: SelfTapSize = param(
        "M6",
        label="Bolt Size (Self-Tapping)",
        desc="Standard bolt size for a smooth pilot hole sized to self-tap directly into printed plastic",
        when={"fastener_type": "self_tapping"},
    )
    tap_hole_diameter: float = param(
        5.2,
        label="Custom Pilot Diameter",
        desc="Custom pilot hole diameter for self-tapping",
        unit="mm", min=2.0, max=11.0, step=0.1,
        when={"fastener_type": "self_tapping", "tap_size": "custom"},
    )
    tap_clearance: float = param(
        0.0,
        label="Pilot Fit Adjustment",
        desc="Fine diametral offset applied to the self-tapping pilot hole (- tighter bite, + easier drive)",
        unit="mm", min=-0.4, max=0.6, step=0.05,
        when={"fastener_type": "self_tapping"},
    )
    # --- Brass heat-set insert ---
    insert_size: HeatSetSize = param(
        "M6",
        label="Heat-Set Insert Size",
        desc="Standard brass heat-set threaded insert size",
        when={"fastener_type": "heat_set_insert"},
    )
    insert_diameter: float = param(
        8.0,
        label="Custom Insert Hole Diameter",
        desc="Pilot hole diameter sized for melting in the brass insert",
        unit="mm", min=3.5, max=12.0, step=0.1,
        when={"fastener_type": "heat_set_insert", "insert_size": "custom"},
    )
    insert_depth: float = param(
        12.7,
        label="Custom Insert Depth",
        desc="Pilot pocket depth for the brass insert",
        unit="mm", min=4.0, max=20.0, step=0.1,
        when={"fastener_type": "heat_set_insert", "insert_size": "custom"},
    )
    insert_bolt_clearance: float = param(
        6.6,
        label="Custom Bolt Clearance",
        desc="Through-bore diameter below the insert so long bolts never bottom out",
        unit="mm", min=2.5, max=10.0, step=0.1,
        when={"fastener_type": "heat_set_insert", "insert_size": "custom"},
    )
    # --- Captive square nut ---
    nut_width: float = param(
        10.0,
        label="Square Nut Width",
        desc="Width across flats of the captive square nut (M6 DIN 557/562 = 10.0)",
        unit="mm", min=5.0, max=16.0, step=0.1,
        when={"fastener_type": "square_nut"},
    )
    nut_thickness: float = param(
        5.0,
        label="Square Nut Thickness",
        desc="Thickness of the square nut (M6 DIN 557 = 5.0, DIN 562 thin = 3.2)",
        unit="mm", min=2.0, max=8.0, step=0.1,
        when={"fastener_type": "square_nut"},
    )
    nut_clearance: float = param(
        0.3,
        label="Nut Pocket Clearance",
        desc="Total clearance added to nut width and thickness",
        unit="mm", min=0.1, max=0.8, step=0.05,
        when={"fastener_type": "square_nut"},
    )
    bolt_hole_diameter: float = param(
        6.6,
        label="Panel Bolt Clearance",
        desc="Clearance hole diameter for the panel mounting bolt (M6 = 6.6)",
        unit="mm", min=3.2, max=10.0, step=0.1,
        when={"fastener_type": "square_nut"},
    )
    slide_travel: float = param(
        6.0,
        label="Nut Slide Travel",
        desc="Sliding adjustment travel along the slot axis to forgive panel hole alignment (0 = fixed pocket)",
        unit="mm", min=0.0, max=16.0, step=0.5,
        when={"fastener_type": "square_nut"},
    )


@base_preset(
    "15 Series 1/4\" Flush Panel Block (Printed M6)",
    desc="Zero-bridge 2-piece quarter-turn flush panel mount block with 45° sliding dovetail lug and printed M6 threads",
)
@dataclass
class PanelMountBlockParams:
    """Parameters for a 2-piece quarter-turn flush panel mount block."""

    profile: TSlotProfileParams = group(TSlotProfileParams, preset="15_series")
    lug: QuarterTurnLugParams = group(
        QuarterTurnLugParams,
        hide=("profile", "standalone_style", "test_label"),
    )
    panel: PanelBlockCoreParams = group(PanelBlockCoreParams)
    fastener: PanelFastenerParams = group(PanelFastenerParams)


def _resolve_thread(fastener: PanelFastenerParams) -> tuple[float, float]:
    if fastener.thread_size == "custom":
        return fastener.thread_diameter, fastener.thread_pitch
    return THREAD_SPECS[fastener.thread_size]


def _resolve_self_tap(fastener: PanelFastenerParams) -> float:
    base_d = (
        fastener.tap_hole_diameter
        if fastener.tap_size == "custom"
        else SELF_TAP_SPECS[fastener.tap_size]
    )
    return max(1.5, base_d + fastener.tap_clearance)


def _resolve_heat_set(fastener: PanelFastenerParams) -> tuple[float, float, float]:
    if fastener.insert_size == "custom":
        return fastener.insert_diameter, fastener.insert_depth, fastener.insert_bolt_clearance
    return HEAT_SET_SPECS[fastener.insert_size]


@dataclass(frozen=True)
class _Layout:
    z_mount: float
    z_bottom: float
    dovetail: DovetailSpec
    x_bolt: float
    x_pocket_min: float


def _layout(params: PanelMountBlockParams) -> _Layout:
    """Compute shared block, 45° dovetail, and fastener coordinates."""
    profile = params.profile
    panel = params.panel
    fastener = params.fastener

    z_mount = (profile.profile_width / 2.0) - panel.panel_thickness - panel.flush_offset
    neck_w = max(2.5, profile.slot_opening - 2.0 * params.lug.width_clearance)
    lug_half_z = max(neck_w + 1.2, profile.slot_inner_width - 2.0 * params.lug.cavity_clearance) / 2.0

    if fastener.fastener_type == "square_nut":
        pocket_h = fastener.nut_thickness + fastener.nut_clearance
        pocket_w = fastener.nut_width + fastener.nut_clearance
        nut_z_bottom = z_mount - panel.top_wall_thickness - pocket_h
        z_bottom = min(-lug_half_z, nut_z_bottom - 2.0)
        x_feature_min = panel.bolt_edge_offset - pocket_w / 2.0
    elif fastener.fastener_type == "heat_set_insert":
        ins_d, ins_depth, _ = _resolve_heat_set(fastener)
        z_bottom = min(-lug_half_z, z_mount - ins_depth - 2.5)
        x_feature_min = panel.bolt_edge_offset - ins_d / 2.0
    elif fastener.fastener_type == "self_tapping":
        pilot_d = _resolve_self_tap(fastener)
        z_bottom = min(-lug_half_z, z_mount - 12.0)
        x_feature_min = panel.bolt_edge_offset - pilot_d / 2.0
    else:  # printed_thread
        maj_d, _ = _resolve_thread(fastener)
        z_bottom = min(-lug_half_z, z_mount - 12.0)
        x_feature_min = panel.bolt_edge_offset - (maj_d + fastener.thread_clearance) / 2.0

    if z_mount <= z_bottom + 6.0:
        raise ValueError(
            "Panel thickness + flush setback leaves insufficient block height inside the extrusion width."
        )

    dt = compute_dovetail_spec(
        params.lug,
        profile,
        slide_axis="Z",
        max_depth=min(4.2, max(2.4, x_feature_min - 2.0)),
        max_flare=min(3.2, max(1.2, (panel.block_length - neck_w) / 2.0 - 2.5)),
        z_bottom=z_bottom,
        max_z_top=z_mount,
    )

    if fastener.fastener_type == "square_nut":
        pocket_w = fastener.nut_width + fastener.nut_clearance
        min_x = dt.depth + 2.0
        max_x = panel.block_depth - pocket_w - 2.0
        if max_x < min_x:
            raise ValueError(
                "Block depth is too shallow for a closed-front side-entry square nut pocket; increase block_depth."
            )
        x_pocket_min = min(max_x, max(min_x, panel.bolt_edge_offset - pocket_w / 2.0))
        x_bolt = x_pocket_min + pocket_w / 2.0
    else:
        x_bolt = max(dt.depth + 2.0 + (panel.bolt_edge_offset - x_feature_min), panel.bolt_edge_offset)
        x_pocket_min = x_bolt

    return _Layout(
        z_mount=z_mount,
        z_bottom=z_bottom,
        dovetail=dt,
        x_bolt=x_bolt,
        x_pocket_min=x_pocket_min,
    )


def _build_main_block(params: PanelMountBlockParams, lay: _Layout) -> Part:
    """Build the upright main panel block with a 45°-stopped vertical half-dovetail socket."""
    panel = params.panel
    fastener = params.fastener
    block_height = lay.z_mount - lay.z_bottom
    socket_cutter = create_lug_dovetail_socket(lay.dovetail, sweep_width=panel.block_length + 4.0)

    with BuildPart() as block:
        with Locations((0, 0, lay.z_bottom)):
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

        insert(socket_cutter, mode=Mode.SUBTRACT)

        if fastener.fastener_type == "square_nut":
            pocket_h = fastener.nut_thickness + fastener.nut_clearance
            pocket_w = fastener.nut_width + fastener.nut_clearance
            nut_z_bottom = lay.z_mount - panel.top_wall_thickness - pocket_h
            nut_z_top = nut_z_bottom + pocket_h
            effective_travel = min(
                fastener.slide_travel,
                max(0.0, panel.block_length - pocket_w - 4.0),
            )

            # Side-entry square nut pocket (+Y entry) keeps both -X and +X walls solid
            # so the bridge span stays fixed at pocket_w (~10.3 mm) regardless of slide_travel.
            y_pocket_min = -(pocket_w + effective_travel) / 2.0
            y_pocket_max = panel.block_length / 2.0 + 1.0
            with Locations((lay.x_pocket_min, y_pocket_min, nut_z_bottom)):
                Box(
                    pocket_w,
                    y_pocket_max - y_pocket_min,
                    pocket_h,
                    align=(Align.MIN, Align.MIN, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

            # 2-step bridge ceiling above the nut pocket so the bolt slot never prints in midair:
            # Step 1 bridges across X (pocket_w); Step 2 bridges across Y onto Step 1's shelf.
            step_h = min(0.25, max(0.0, (panel.top_wall_thickness - 1.0) / 2.0))
            slot_total_y = effective_travel + fastener.bolt_hole_diameter
            if step_h >= 0.15:
                with Locations((lay.x_bolt, 0.0, nut_z_top)):
                    Box(
                        pocket_w,
                        slot_total_y,
                        step_h,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )
                with Locations((lay.x_bolt, 0.0, nut_z_top + step_h)):
                    Box(
                        fastener.bolt_hole_diameter,
                        slot_total_y,
                        step_h,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )

            if effective_travel > 0.0:
                slot_plane = Plane(
                    origin=(lay.x_bolt, 0.0, lay.z_mount + 0.5),
                    x_dir=(0, 1, 0),
                    z_dir=(0, 0, 1),
                )
                with BuildSketch(slot_plane):
                    SlotCenterToCenter(effective_travel, fastener.bolt_hole_diameter)
                extrude(amount=-(block_height + 1.0), mode=Mode.SUBTRACT)
            else:
                with Locations((lay.x_bolt, 0, lay.z_bottom - 0.5)):
                    Cylinder(
                        radius=fastener.bolt_hole_diameter / 2.0,
                        height=block_height + 1.0,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )
        elif fastener.fastener_type == "heat_set_insert":
            ins_d, ins_depth, bolt_clear = _resolve_heat_set(fastener)
            eff_depth = min(ins_depth, block_height - 1.0)
            with Locations((lay.x_bolt, 0, lay.z_bottom - 0.5)):
                Cylinder(
                    radius=bolt_clear / 2.0,
                    height=block_height + 1.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )
            with Locations((lay.x_bolt, 0, lay.z_mount + 0.5)):
                Cylinder(
                    radius=ins_d / 2.0,
                    height=eff_depth + 0.5,
                    align=(Align.CENTER, Align.CENTER, Align.MAX),
                    mode=Mode.SUBTRACT,
                )
            with Locations((lay.x_bolt, 0, lay.z_mount - 0.6)):
                Cone(
                    bottom_radius=ins_d / 2.0,
                    top_radius=ins_d / 2.0 + 0.6,
                    height=0.8,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )
        elif fastener.fastener_type == "self_tapping":
            pilot_d = _resolve_self_tap(fastener)
            with Locations((lay.x_bolt, 0, lay.z_bottom - 0.5)):
                Cylinder(
                    radius=pilot_d / 2.0,
                    height=block_height + 1.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )
            with Locations((lay.x_bolt, 0, lay.z_mount - 0.8)):
                Cone(
                    bottom_radius=pilot_d / 2.0,
                    top_radius=pilot_d / 2.0 + 0.8,
                    height=1.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )
            with Locations((lay.x_bolt, 0, lay.z_bottom - 0.2)):
                Cone(
                    bottom_radius=pilot_d / 2.0 + 0.5,
                    top_radius=pilot_d / 2.0,
                    height=0.7,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )
        else:  # printed_thread
            maj_d, pitch = _resolve_thread(fastener)
            bore_cutter, thread_ridge = create_internal_thread_features(
                major_diameter=maj_d,
                pitch=pitch,
                z_bottom=lay.z_bottom,
                z_top=lay.z_mount,
                clearance=fastener.thread_clearance,
            )
            with Locations((lay.x_bolt, 0, 0)):
                insert(bore_cutter, mode=Mode.SUBTRACT)
                insert(thread_ridge, mode=Mode.ADD)

    part = Pos(0, 0, -lay.z_bottom) * block.part
    part.label = "Panel Mount Block"
    return part


def create_panel_mount_block(params: PanelMountBlockParams) -> Part | Compound:
    """Build the support-free 2-piece quarter-turn flush panel mount block."""
    lay = _layout(params)
    mode = params.panel.part_mode

    if mode == "block":
        return _build_main_block(params, lay)

    lug_assembled = create_quarter_turn_lug(
        params.lug,
        profile=params.profile,
        dovetail=lay.dovetail,
    )

    if mode == "lug":
        return orient_lug_for_print(lug_assembled, lay.dovetail)

    main_block = _build_main_block(params, lay)

    if mode == "assembled":
        lug_in_place = Pos(0, 0, -lay.z_bottom) * lug_assembled
        lug_in_place.label = "Quarter-Turn Lug Insert"
        return Compound(children=[main_block, lug_in_place])

    # Default: "print_plate" — both pieces sitting flat on Z=0 with clean spacing.
    flat_lug = orient_lug_for_print(lug_assembled, lay.dovetail)
    lug_bb = flat_lug.bounding_box()
    placed_lug = Pos(
        -lug_bb.min.X,
        params.panel.block_length / 2.0 + 8.0 - lug_bb.min.Y,
        0,
    ) * flat_lug
    placed_lug.label = "Quarter-Turn Lug Insert"
    return Compound(children=[main_block, placed_lug])


def preview_panel_mount_block(params: PanelMountBlockParams) -> Compound | Part:
    """Context T-slot extrusion bar and mating panel aligned to the active part mode."""
    lay = _layout(params)
    profile = params.profile
    panel = params.panel

    if panel.part_mode == "lug":
        canonical_bar = (
            Pos(-profile.profile_width / 2.0, 0, 0)
            * Rot(90, 0, 0)
            * create_tslot_extrusion(
                TslotExtrusionParams(profile=profile, length=60.0, centered=True)
            )
        )
        ref_bar = orient_lug_for_print(canonical_bar, lay.dovetail)
        ref_bar.label = "Reference Extrusion"
        return ref_bar

    ref_bar = (
        Pos(-profile.profile_width / 2.0, 0, -lay.z_bottom)
        * Rot(90, 0, 0)
        * create_tslot_extrusion(TslotExtrusionParams(profile=profile, length=60.0, centered=True))
    )
    ref_bar.label = "Reference Extrusion"

    ref_panel = Pos(0.5, 0, lay.z_mount - lay.z_bottom) * Box(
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
        f"p{params.panel.panel_thickness:g}mm_"
        f"{params.fastener.fastener_type}_{params.panel.part_mode}"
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
