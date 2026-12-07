"""Parametric T-slot utility hook (quarter-turn or bolted; J, L, or double-prong).

Supports tool-free quarter-turn drop-in mounting for light-duty cable/tool hooks
and bolted + alignment-tab mounting for heavy-duty loads.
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
    Compound,
    Locations,
    Mode,
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    extrude,
    fillet,
    insert,
)
from slidercad import default_preset, group, param, register_libraries, run_model

register_libraries(__file__)
from helpers.fasteners import (
    FastenerParams,
    create_fastener_cutout,
    resolve_fastener,
)
from tslot.quarter_turn_lug import QuarterTurnLugParams, create_quarter_turn_lug
from tslot.tslot_helpers import AlignmentTabParams, create_alignment_tab
from tslot.tslot_profile import TSlotProfileParams, create_tslot_profile

# ==============================================================================
# Standardized Export Configuration
# ==============================================================================
EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)


@dataclass
class HookMountParams:
    """Mounting interface and backing plate dimensions."""

    mount_type: Literal["quarter_turn", "bolted"] = param(
        "quarter_turn",
        label="Mount Type",
        desc="Drop-in quarter-turn lug (no hardware) or bolted T-nut mount",
    )
    base_height: float = param(
        32.0,
        label="Backing Plate Height",
        desc="Vertical height of the backing plate against the extrusion",
        unit="mm", min=20.0, max=80.0, step=1.0,
    )
    base_thickness: float = param(
        6.0,
        label="Backing Plate Thickness",
        desc="Thickness of the backing plate",
        unit="mm", min=4.0, max=14.0, step=0.5,
    )


@dataclass
class HookBodyParams:
    """Hook silhouette, reach, lip height, and arm cross-section."""

    style: Literal["J", "L", "double_prong"] = param(
        "J",
        label="Hook Style",
        desc="Curved J-hook, square L-hook, or dual-prong tool/cable hook",
    )
    reach: float = param(
        30.0,
        label="Hook Reach",
        desc="Horizontal projection from the front of the backing plate",
        unit="mm", min=10.0, max=120.0, step=1.0,
    )
    lip_height: float = param(
        15.0,
        label="Upward Lip Height",
        desc="Height of the upward retention tip above the hook arm",
        unit="mm", min=5.0, max=50.0, step=1.0,
    )
    hook_width: float = param(
        14.0,
        label="Hook Prong Width",
        desc="Width of each hook prong along the extrusion slot",
        unit="mm", min=8.0, max=40.0, step=1.0,
    )
    arm_thickness: float = param(
        7.0,
        label="Arm Thickness",
        desc="Thickness of the hook arm and upward lip",
        unit="mm", min=4.0, max=16.0, step=0.5,
    )
    prong_gap: float = param(
        16.0,
        label="Prong Gap",
        desc="Clear gap between the two prongs",
        unit="mm", min=6.0, max=60.0, step=1.0,
        when={"style": "double_prong"},
    )
    gusset_size: float = param(
        10.0,
        label="Root Gusset Size",
        desc="Triangular stiffening gusset above the hook arm root (0 = none)",
        unit="mm", min=0.0, max=30.0, step=1.0,
    )
    edge_fillet: float = param(
        1.5,
        label="Arm Edge Fillet",
        desc="Rounding radius on the hook prong edges",
        unit="mm", min=0.0, max=4.0, step=0.25,
    )


@default_preset(
    "15 Series Quarter-Turn J-Hook",
    desc="Drop-in quarter-turn J-hook for cables and light tools on 15-series T-slot extrusion",
)
@dataclass
class TSlotHookParams:
    """Parameters for a T-slot utility hook."""

    profile: TSlotProfileParams = group(TSlotProfileParams)
    mount: HookMountParams = group(HookMountParams)
    lug: QuarterTurnLugParams = group(
        QuarterTurnLugParams,
        hide=("profile",),
        when={"mount.mount_type": "quarter_turn"},
    )
    fastener: FastenerParams = group(
        FastenerParams,
        when={"mount.mount_type": "bolted"},
    )
    tabs: AlignmentTabParams = group(
        AlignmentTabParams,
        when={"mount.mount_type": "bolted"},
    )
    hook: HookBodyParams = group(HookBodyParams)


def _build_single_prong(
    hook: HookBodyParams,
    *,
    base_t: float,
    z0: float,
    max_gusset_z: float,
) -> Part:
    """Build one hook prong (with rounded tip and optional root gusset) in Plane.XZ."""
    t = hook.arm_thickness
    x0 = base_t - 1.0
    x_tip = base_t + hook.reach
    z_top = z0 + t + hook.lip_height

    with BuildPart() as prong:
        with BuildSketch(Plane.XZ) as sk:
            Polygon(
                (x0, z0),
                (x_tip, z0),
                (x_tip, z_top),
                (x_tip - t, z_top),
                (x_tip - t, z0 + t),
                (x0, z0 + t),
                align=Align.NONE,
            )
            verts = sk.vertices()
            outer_bend = [
                v for v in verts if abs(v.X - x_tip) < 0.05 and abs(v.Z - z0) < 0.05
            ]
            inner_bend = [
                v
                for v in verts
                if abs(v.X - (x_tip - t)) < 0.05 and abs(v.Z - (z0 + t)) < 0.05
            ]
            tip_verts = [v for v in verts if abs(v.Z - z_top) < 0.05]

            if hook.style == "L":
                r_outer = min(t * 0.75, hook.reach * 0.35)
                r_inner = min(t * 0.35, hook.reach * 0.25, hook.lip_height * 0.35)
            else:
                r_outer = min(hook.reach * 0.48, t + hook.lip_height * 0.45)
                r_inner = min(hook.reach * 0.35, hook.lip_height * 0.45)

            r_tip = min(t / 2.0 - 0.05, hook.lip_height * 0.45)
            if outer_bend and r_outer > 0.1:
                fillet(outer_bend, radius=r_outer)
            if inner_bend and r_inner > 0.1:
                fillet(inner_bend, radius=r_inner)
            if tip_verts and r_tip > 0.1:
                fillet(tip_verts, radius=r_tip)

        extrude(amount=hook.hook_width / 2.0, both=True)

        safe_fillet = min(hook.edge_fillet, t * 0.28, hook.hook_width * 0.28)
        if safe_fillet > 0.05:
            fillet_edges = [
                e
                for e in prong.edges()
                if e.center().X > base_t + 0.5
                and abs(abs(e.center().Y) - hook.hook_width / 2.0) < 0.05
            ]
            if fillet_edges:
                fillet(fillet_edges, radius=safe_fillet)

        if hook.gusset_size > 0.5:
            gx = min(hook.gusset_size, max(0.0, hook.reach - t - 2.0))
            gz = min(hook.gusset_size, max(0.0, max_gusset_z))
            if gx > 1.5 and gz > 1.5:
                with BuildSketch(Plane.XZ):
                    Polygon(
                        (base_t - 1.0, z0 + t - 0.5),
                        (base_t + gx, z0 + t - 0.5),
                        (base_t - 1.0, z0 + t + gz),
                        align=Align.NONE,
                    )
                extrude(amount=hook.hook_width / 2.0, both=True)

    return prong.part


def _layout(params: TSlotHookParams):
    profile = params.profile
    mount = params.mount
    hook = params.hook

    arm_span_y = (
        2.0 * hook.hook_width + hook.prong_gap
        if hook.style == "double_prong"
        else hook.hook_width
    )

    if mount.mount_type == "bolted":
        resolved = resolve_fastener(params.fastener, auto_bolt=profile.default_bolt)
        min_w = resolved.head_diameter + 6.0
        min_h = hook.arm_thickness + resolved.head_diameter + 10.0
        plate_w = max(arm_span_y, min_w)
        plate_h = max(mount.base_height, min_h)
        z_bolt = plate_h / 2.0 - resolved.head_diameter / 2.0 - 3.5
        z0 = -plate_h / 2.0
        max_gusset_z = (z_bolt - resolved.head_diameter / 2.0 - 2.0) - (z0 + hook.arm_thickness)
    else:
        resolved = None
        min_w = profile.slot_opening + 4.0
        plate_w = max(arm_span_y, min_w)
        plate_h = max(mount.base_height, hook.arm_thickness + 10.0)
        z0 = -plate_h / 2.0
        z_bolt = 0.0
        max_gusset_z = plate_h - hook.arm_thickness - 2.0
    return resolved, plate_w, plate_h, z0, z_bolt, max_gusset_z


def create_tslot_hook(params: TSlotHookParams) -> Part:
    """Build a quarter-turn or bolted T-slot utility hook."""
    profile = params.profile
    mount = params.mount
    hook = params.hook

    resolved, plate_w, plate_h, z0, z_bolt, max_gusset_z = _layout(params)

    with BuildPart() as body:
        with Locations((0, 0, 0)):
            Box(
                mount.base_thickness,
                plate_w,
                plate_h,
                align=(Align.MIN, Align.CENTER, Align.CENTER),
            )
        plate_edges = [
            e
            for e in body.edges().filter_by(Axis.X)
            if e.center().X > mount.base_thickness * 0.5
        ]
        if plate_edges:
            fillet(plate_edges, radius=min(2.0, plate_w * 0.15))

        prong = _build_single_prong(
            hook,
            base_t=mount.base_thickness,
            z0=z0,
            max_gusset_z=max_gusset_z,
        )
        if hook.style == "double_prong":
            offset_y = (hook.prong_gap + hook.hook_width) / 2.0
            for sign in (-1.0, 1.0):
                with Locations((0, sign * offset_y, 0)):
                    insert(prong)
        else:
            insert(prong)

        if mount.mount_type == "quarter_turn":
            insert(create_quarter_turn_lug(params.lug, profile=profile, overlap=1.0))
        else:
            assert resolved is not None
            cutter = create_fastener_cutout(
                resolved,
                depth=mount.base_thickness,
                head_face_z=mount.base_thickness,
                min_remaining_wall=2.0,
                slot_axis="Y",
            )
            with Locations(Pos(0, 0, z_bolt) * Rot(0, 90, 0)):
                insert(cutter, mode=Mode.SUBTRACT)

            if params.tabs.enabled:
                z_tab = z_bolt - resolved.head_diameter / 2.0 - profile.slot_opening / 2.0 - 2.5
                if z_tab - profile.slot_opening / 2.0 >= -plate_h / 2.0 + 1.0:
                    tab_len = max(6.0, min(14.0, plate_w - 4.0))
                    tab_part = create_alignment_tab(params.tabs, profile, length=tab_len)
                    insert(Pos(0, 0, z_tab) * Rot(0, 90, 0) * Rot(0, 0, 90) * tab_part)

    part = body.part
    part.label = "Utility Hook"
    return part


def preview_tslot_hook(params: TSlotHookParams) -> Part:
    """Context T-slot extrusion bar behind the utility hook."""
    profile = params.profile
    _, plate_w, _, _, _, _ = _layout(params)
    ref_bar = Pos(-profile.profile_width / 2.0, 0, 0) * create_tslot_profile(
        profile,
        length=max(60.0, plate_w + 20.0),
    )
    ref_bar.label = "Reference Extrusion"
    return ref_bar


def export_filename(params: TSlotHookParams) -> str:
    style = params.hook.style.lower()
    return (
        f"tslot_hook_{params.profile.profile_width:g}mm_"
        f"{params.mount.mount_type}_{style}_{params.hook.reach:g}mm"
    )


if __name__ == "__main__":
    params = TSlotHookParams()
    part = create_tslot_hook(params)
    run_model(
        part,
        export_filename(params),
        preview=preview_tslot_hook(params),
        stl=EXPORT_STL,
        step=EXPORT_STEP,
    )
