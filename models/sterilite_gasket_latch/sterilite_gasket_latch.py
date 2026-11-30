"""
Replacement latch handle for Sterilite Gasket Box storage containers.

Sterilite Gasket Boxes share a common hinged latch across most sizes: the latch
pivots on two side pins that snap into ears on the lid, hangs down over the
lid/base rims, and a hook at its lower end catches under the base rim to
compress the gasket.

Features:
- Hinge barrel with integral snap-in side pins (chamfered tips) or a
  through-hole for a separate dowel/filament pin
- Configurable hinge-to-catch reach (tunes gasket clamp tension)
- Hook with undercut catch face and lead-in chamfer for smooth closing
- Thumb tab below the hook with optional outward flare
- Optional outer stiffening ribs along both long edges
- Optional flat back (trims barrel and pins flush with the outer face) for
  support-free printing on the back face

Default dimensions are community-informed estimates; measure an original latch
and tune ``core``/``pins`` before final printing (see README).
"""

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional

from build123d import *

try:
    from utils.params import group, param
except ImportError:
    import sys

    for _p in Path(__file__).resolve().parents:
        if (_p / "utils").is_dir():
            sys.path.insert(0, str(_p))
            break
    from utils.params import group, param

MODEL_NAME: str = "Sterilite Gasket Latch"

# ==============================================================================
# Standardized Export Configuration
# ==============================================================================
EXPORT_STL: bool = False      # Save .stl to repo-root exports/ (default: False)
EXPORT_STEP: bool = False     # Save .step to repo-root exports/ (default: False)


@dataclass
class CoreParams:
    """Main latch body dimensions."""

    width: float = param(
        38.0,
        desc="Latch body width between the lid hinge ears",
        unit="mm", min=10.0, max=100.0, step=0.1,
    )
    hinge_to_catch: float = param(
        40.0,
        label="Hinge-to-Catch Reach",
        desc="Distance from pivot axis down to the hook's catch face (shorter = tighter clamp)",
        unit="mm", min=10.0, max=120.0, step=0.1,
    )
    thickness: float = param(
        2.8,
        desc="Plate thickness",
        unit="mm", min=1.2, max=8.0, step=0.1,
    )
    inner_face_offset: Optional[float] = param(
        None,
        desc="Horizontal distance from pivot axis to the plate's inner (box-side) face (Auto = plate centered on axis)",
        unit="mm", min=-10.0, max=15.0, step=0.1,
    )
    barrel_diameter: float = param(
        7.5,
        desc="Hinge barrel diameter around the pivot axis",
        unit="mm", min=3.0, max=20.0, step=0.1,
    )


@dataclass
class PinParams:
    """Pivot pins that snap into the lid ears."""

    style: Literal["integral", "hole"] = param(
        "integral",
        desc="Integral printed side pins, or a through-hole for a separate dowel/filament pin",
    )
    diameter: float = param(
        3.5,
        desc="Nominal pivot pin diameter (lid ear hole size)",
        unit="mm", min=1.0, max=10.0, step=0.05,
    )
    length: float = param(
        2.5,
        desc="Pin protrusion beyond each side of the latch",
        unit="mm", min=0.5, max=10.0, step=0.1,
        when={"style": "integral"},
    )
    fit_clearance: float = param(
        0.15,
        desc="Diametral clearance (integral: pin shrinks; hole: bore grows)",
        unit="mm", min=-0.5, max=1.0, step=0.05,
    )
    tip_chamfer: float = param(
        0.5,
        desc="Snap-in lead chamfer on pin tips",
        unit="mm", min=0.0, max=2.0, step=0.05,
        when={"style": "integral"},
    )


@dataclass
class HookParams:
    """Catch hook that grips under the base rim."""

    depth: float = param(
        4.5,
        desc="Inward hook protrusion from the plate's inner face",
        unit="mm", min=1.0, max=15.0, step=0.1,
    )
    thickness: float = param(
        3.0,
        desc="Vertical hook thickness below the catch face",
        unit="mm", min=1.0, max=10.0, step=0.1,
    )
    catch_angle: float = param(
        5.0,
        desc="Undercut angle of the catch face (positive tilts the tip up for positive retention)",
        unit="°", min=-15.0, max=25.0, step=0.5,
    )
    lead_in: float = param(
        1.5,
        desc="Chamfer on the hook tip's lower corner for smooth closing",
        unit="mm", min=0.0, max=6.0, step=0.1,
    )


@dataclass
class TabParams:
    """Thumb tab below the hook for opening the latch."""

    enabled: bool = param(
        True,
        desc="Extend a thumb tab below the hook",
    )
    length: float = param(
        7.0,
        desc="Tab length below the hook",
        unit="mm", min=1.0, max=30.0, step=0.5,
    )
    flare_angle: float = param(
        20.0,
        desc="Outward tilt of the tab away from the box (trimmed by flat back)",
        unit="°", min=0.0, max=60.0, step=1.0,
    )


@dataclass
class RibParams:
    """Outer stiffening ribs along both long edges."""

    enabled: bool = param(
        False,
        desc="Add outer stiffening ribs along both long edges",
    )
    width: float = param(
        1.6,
        desc="Rib width (along latch width)",
        unit="mm", min=0.8, max=6.0, step=0.1,
    )
    height: float = param(
        1.5,
        desc="Rib protrusion from the outer face",
        unit="mm", min=0.4, max=6.0, step=0.1,
    )


@dataclass
class PrintParams:
    """Printability and output orientation."""

    flat_back: bool = param(
        False,
        desc="Trim barrel and pins flush with the outer face for support-free printing",
    )
    orientation: Literal["print", "installed"] = param(
        "print",
        desc="Lay outer face down on the bed, or show hanging as installed on the box",
    )


@dataclass
class SteriliteGasketLatchParams:
    """Parameters for the Sterilite Gasket Box replacement latch."""

    core: CoreParams = group(CoreParams)
    pins: PinParams = group(PinParams)
    hook: HookParams = group(HookParams)
    tab: TabParams = group(TabParams)
    ribs: RibParams = group(RibParams)
    printing: PrintParams = group(PrintParams)


def _validate(params: SteriliteGasketLatchParams) -> None:
    core, pins, hook = params.core, params.pins, params.hook
    for name, value in (
        ("core.width", core.width),
        ("core.hinge_to_catch", core.hinge_to_catch),
        ("core.thickness", core.thickness),
        ("core.barrel_diameter", core.barrel_diameter),
        ("pins.diameter", pins.diameter),
        ("hook.depth", hook.depth),
        ("hook.thickness", hook.thickness),
    ):
        if value <= 0:
            raise ValueError(f"{name} must be positive, got {value}")
    barrel_r = core.barrel_diameter / 2.0
    if core.hinge_to_catch <= barrel_r + 1.0:
        raise ValueError(
            f"core.hinge_to_catch ({core.hinge_to_catch}mm) must exceed barrel radius "
            f"+ 1mm ({barrel_r + 1.0:.2f}mm)"
        )
    if pins.style == "integral":
        pin_d = pins.diameter - pins.fit_clearance
        if pin_d <= 0:
            raise ValueError(f"Effective pin diameter ({pin_d:.2f}mm) must be positive")
        if pin_d >= core.barrel_diameter:
            raise ValueError(
                f"Effective pin diameter ({pin_d:.2f}mm) must be smaller than "
                f"barrel_diameter ({core.barrel_diameter}mm)"
            )
        if pins.tip_chamfer >= min(pins.length, pin_d / 2.0):
            raise ValueError("pins.tip_chamfer must be smaller than pin length and radius")
    else:
        hole_d = pins.diameter + pins.fit_clearance
        if core.barrel_diameter - hole_d < 2.0:
            raise ValueError(
                f"barrel_diameter ({core.barrel_diameter}mm) must leave >= 1mm wall "
                f"around the {hole_d:.2f}mm pin hole"
            )
    if hook.lead_in >= min(hook.depth, hook.thickness):
        raise ValueError("hook.lead_in must be smaller than hook depth and thickness")
    if params.ribs.enabled and 2.0 * params.ribs.width >= core.width:
        raise ValueError("ribs.width is too large for core.width")


def create_sterilite_gasket_latch(params: SteriliteGasketLatchParams) -> Part:
    """Build the latch solid.

    Installed frame: pivot axis on global X through the origin, latch hanging
    toward -Z, and +Y pointing inward toward the box.
    """
    _validate(params)
    core, pins, hook, tab, ribs = (
        params.core, params.pins, params.hook, params.tab, params.ribs,
    )

    t = core.thickness
    w = core.width
    barrel_r = core.barrel_diameter / 2.0
    y_in = t / 2.0 if core.inner_face_offset is None else core.inner_face_offset
    y_out = y_in - t
    z_catch = -core.hinge_to_catch
    z_bottom = z_catch - hook.thickness
    tip_rise = hook.depth * math.tan(math.radians(hook.catch_angle))
    y_tip = y_in + hook.depth

    # Side profile (Plane.YZ local x = global Y, local y = global Z)
    hook_pts = [
        (y_in, z_catch),
        (y_tip, z_catch + tip_rise),
        (y_tip, z_bottom + hook.lead_in),
        (y_tip - hook.lead_in, z_bottom),
    ]
    if tab.enabled:
        a = math.radians(tab.flare_angle)
        dy, dz = -math.sin(a) * tab.length, -math.cos(a) * tab.length
        tail_pts = [
            (y_in, z_bottom),
            (y_in + dy, z_bottom + dz),
            (y_out + dy, z_bottom + dz),
            (y_out, z_bottom),
        ]
    else:
        tail_pts = [(y_out, z_bottom)]
    profile_pts = [(y_out, 0.0), (y_in, 0.0), *hook_pts, *tail_pts]

    with BuildPart() as latch:
        with BuildSketch(Plane.YZ):
            Polygon(*profile_pts, align=None)
            Circle(barrel_r)
        extrude(amount=w / 2.0, both=True)

        if ribs.enabled:
            rib_top = -barrel_r
            rib_len = rib_top - z_bottom
            for sx in (-1.0, 1.0):
                with Locations((
                    sx * (w - ribs.width) / 2.0,
                    y_out - ribs.height / 2.0,
                    z_bottom + rib_len / 2.0,
                )):
                    Box(ribs.width, ribs.height, rib_len)

        if pins.style == "integral":
            pin_r = (pins.diameter - pins.fit_clearance) / 2.0
            for sx in (-1.0, 1.0):
                axis = Axis((sx * w / 2.0, 0.0, 0.0), (sx, 0.0, 0.0))
                pin = Solid.make_cylinder(pin_r, pins.length, Plane(axis.position, z_dir=axis.direction))
                if pins.tip_chamfer > 0:
                    tip_edges = pin.faces().sort_by(axis)[-1].edges()
                    pin = pin.chamfer(pins.tip_chamfer, pins.tip_chamfer, tip_edges)
                insert(pin)
        else:
            hole_r = (pins.diameter + pins.fit_clearance) / 2.0
            with BuildSketch(Plane.YZ.offset(-w / 2.0)):
                Circle(hole_r)
            extrude(amount=w, mode=Mode.SUBTRACT)

        back_y = y_out - (ribs.height if ribs.enabled else 0.0)
        if params.printing.flat_back:
            span = 4.0 * (w + core.hinge_to_catch + tab.length + 20.0)
            with Locations((0.0, back_y - span / 2.0, 0.0)):
                Box(span, span, span, mode=Mode.SUBTRACT)

    part = latch.part
    if params.printing.orientation == "print":
        part = part.rotate(Axis.X, 90.0)
        part = part.translate((0.0, 0.0, -part.bounding_box().min.Z))
    part.label = MODEL_NAME
    return part


def export_filename(params: SteriliteGasketLatchParams) -> str:
    """Return the standardized export stem (no extension)."""
    core = params.core
    parts = [
        "sterilite_gasket_latch",
        f"{core.width:g}x{core.hinge_to_catch:g}mm",
        "pins" if params.pins.style == "integral" else f"{params.pins.diameter:g}mm_dowel",
    ]
    if params.printing.flat_back:
        parts.append("flat_back")
    return "_".join(parts).lower()


if __name__ == "__main__":
    from utils.runner import run_model

    params = SteriliteGasketLatchParams()
    part = create_sterilite_gasket_latch(params)
    run_model(part, export_filename(params), stl=EXPORT_STL, step=EXPORT_STEP)
