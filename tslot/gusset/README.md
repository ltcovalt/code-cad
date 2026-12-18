# T-Slot Corner Gusset

90° corner bracket for joining two T-slot extrusions, sized from a shared [T-slot profile](../tslot_profile/).

## Features

- **Any profile**: pick an extrusion series in `profile`. Arm length, hole spacing and the default bolt follow it.
- **Holes and width**: 1–4 holes per arm (`core.holes_x`, `core.holes_z`), across 1–3 slots side by side (`core.slot_count`; 2 fits 1530 and 4080).
- **Bracing** (`core.rib_style`): `side_webs` (default), `center_rib`, `enclosed` (solid, with bolt access pockets) or `none` (a plain L).
- **Fasteners**: plain through holes by default, or counterbored or countersunk, optionally slotted for adjustment. `auto` uses the profile's bolt: 5/16" for 15 series, M8 for 40 series.
- **Alignment tabs** (off by default): small ridges that sit in the slot and stop the bracket twisting.

The app shows the two extrusions for reference. They are not exported.

## Presets

| Preset | Extrusion | Holes |
| :--- | :--- | :--- |
| **15 Series 2-Hole Corner Gusset** *(default)* | 15 series | 1 per arm |
| **15 Series — 4-Hole Heavy Gusset** | 15 series | 2 per arm |
| **15 Series — 1530 Double-Slot Gusset** | 1530 | 1 per arm in each of 2 slots |
| **15 Series — Enclosed Solid Gusset** | 15 series | 1 per arm |
| **40 Series (8mm Slot) — 2-Hole Gusset** | 40 series, 8 mm slot | 1 per arm |
| **40 Series (10mm Slot) — 4-Hole Heavy** | 40 series, 10 mm slot | 2 per arm, 10 mm walls |

## Printing

Print as laid out. Braced styles rest on their sloped face with both arms rising at 45°, and the plain L lies on its side, so neither needs supports. Use plenty of walls: the bracket carries its load through the two flanges.

## Usage

```bash
python tslot/gusset/gusset.py --preset 15_series_4hole_heavy --export stl
```
