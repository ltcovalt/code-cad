# Sterilite Gasket Box Latch

Parametric `build123d` replacement latch for **Sterilite Gasket Box** storage containers. Most Gasket Box sizes share the same hinged latch: it pivots on two side pins that snap into ears on the lid, hangs over the lid/base rims, and a hook at the bottom catches under the base rim to compress the gasket.

> [!WARNING]
> The defaults are **estimates**, not measurements. Measure an original latch (see below), update the parameters, and print one test latch before printing a full set.

---

## Features

- **Hinge barrel + pivot pins**: Integral snap-in side pins with chamfered tips, or a through-hole for a separate dowel/filament pin (`pins.style = "hole"`), since the original pins are the usual failure point.
- **Tunable clamp tension**: `core.hinge_to_catch` sets the reach from the pivot to the hook. Shorten it to clamp the gasket harder.
- **Positive-retention hook**: Undercut catch face (`hook.catch_angle`) plus a lead-in chamfer so the latch closes smoothly.
- **Thumb tab**: Optional tab below the hook with an outward flare.
- **Stiffening ribs**: Optional outer ribs along both long edges.
- **Flat back**: Trims the barrel and pins flush with the outer face so the latch prints flat without supports (pins become D-shaped).
- **Orientation**: `printing.orientation` outputs the part lying outer face down (`print`) or hanging as installed (`installed`).

---

## Measuring an Original Latch

Measure with calipers on an intact latch, or on the lid ears if the latch is broken:

| Measurement | Parameter |
|:---|:---|
| Latch width (or the gap between the two lid ears, minus ~0.4 mm) | `core.width` |
| Pivot pin diameter (or lid ear hole diameter) | `pins.diameter` |
| How far each pin sticks out past the latch side | `pins.length` |
| Distance from the pin center down to the top of the hook | `core.hinge_to_catch` |
| Plate thickness | `core.thickness` |
| How far the hook sticks in from the plate | `hook.depth` |
| Hook height | `hook.thickness` |
| Horizontal distance from pin center to the plate's inner face | `core.inner_face_offset` |

---

## Parameter Reference (`SteriliteGasketLatchParams`)

| Parameter | Type | Default | Description |
|:---|:---:|:---:|:---|
| `core.width` | `float` | `38.0` | Latch body width between the lid hinge ears (mm) |
| `core.hinge_to_catch` | `float` | `40.0` | Pivot axis to hook catch face (mm). Shorter means a tighter clamp |
| `core.thickness` | `float` | `2.8` | Plate thickness (mm) |
| `core.inner_face_offset` | `Optional[float]` | `None` | Pivot axis to plate inner face (mm). `None` centers the plate on the axis |
| `core.barrel_diameter` | `float` | `7.5` | Hinge barrel diameter (mm) |
| `pins.style` | `Literal` | `"integral"` | `"integral"` printed pins, or `"hole"` for a separate pin |
| `pins.diameter` | `float` | `3.5` | Nominal pivot pin diameter (mm) |
| `pins.length` | `float` | `2.5` | Pin protrusion per side (mm, integral only) |
| `pins.fit_clearance` | `float` | `0.15` | Diametral clearance (mm). Integral pins shrink by it, holes grow by it |
| `pins.tip_chamfer` | `float` | `0.5` | Pin tip lead chamfer (mm, integral only) |
| `hook.depth` | `float` | `4.5` | Inward hook protrusion (mm) |
| `hook.thickness` | `float` | `3.0` | Hook height below the catch face (mm) |
| `hook.catch_angle` | `float` | `5.0` | Catch face undercut angle (°) |
| `hook.lead_in` | `float` | `1.5` | Lead-in chamfer on the hook tip (mm) |
| `tab.enabled` | `bool` | `True` | Thumb tab below the hook |
| `tab.length` | `float` | `7.0` | Tab length (mm) |
| `tab.flare_angle` | `float` | `20.0` | Outward tab tilt (°). Trimmed when `flat_back` is on |
| `ribs.enabled` | `bool` | `False` | Outer stiffening ribs |
| `ribs.width` | `float` | `1.6` | Rib width (mm) |
| `ribs.height` | `float` | `1.5` | Rib protrusion (mm) |
| `printing.flat_back` | `bool` | `False` | Trim barrel and pins flush with the back face |
| `printing.orientation` | `Literal` | `"print"` | `"print"` (outer face down) or `"installed"` |

---

## Presets

| Preset | Description |
|:---|:---|
| **Standard Integral Pins** *(default)* | Printed 3.5 mm snap-in pins and a flared thumb tab |
| **Flat Back (Easy Print)** | Barrel and pins trimmed flush and the tab kept straight, so it prints flat without supports |
| **Dowel Pin (3 mm)** | Through-hole for a separate 3 mm dowel or cut nail |

---

## Print Recommendations

- **Material**: PETG, ABS, or ASA. PLA tends to crack under repeated flexing.
- **Walls**: 3–4 perimeters so the pins are solid plastic.
- **Infill**: 40% or more (gyroid or cubic).
- **Supports**: With the default shape, the barrel and flared tab sit lower than the plate, so it needs supports. Use the **Flat Back (Easy Print)** preset to print without supports.

---

## Usage

```bash
python models/sterilite_gasket_latch/sterilite_gasket_latch.py --preset flat_back_easy_print --export stl
```
