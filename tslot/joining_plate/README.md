# T-Slot Joining Plate

Flat plate for joining T-slot extrusions in a straight, L, T or cross shape, sized from a shared [T-slot profile](../tslot_profile/).

## Features

- **Four shapes** (`core.shape`): `straight`, `L`, `T` and `cross`.
- **Hole counts**: set `core.holes_x` and `core.holes_y`. Arms share the hole where they meet, so an L with 3 and 3 has 5 holes.
- **Sized from the profile**: holes are one profile width apart and arms are 2 mm narrower than the extrusion. Both can be overridden.
- **Corner web** (`core.gusset_corner`): fills the inside corners of L and T plates.
- **Fasteners**: plain through holes by default, or counterbored or countersunk, optionally slotted for adjustment. `auto` uses the profile's bolt: 5/16" for 15 series, M8 for 40 series.
- **Alignment tabs** (off by default): small ridges that sit in the slot and stop the plate twisting.

The app shows the extrusions for reference. They are not exported.

## Presets

| Preset | Extrusion | Size |
| :--- | :--- | :--- |
| **15 Series 2-Hole Straight Plate** *(default)* | 15 series | 74 × 36 mm |
| **15 Series — 4-Hole Straight Plate** | 15 series | 150 × 36 mm |
| **15 Series — 5-Hole L-Plate (Gusseted)** | 15 series | 112 × 112 mm |
| **15 Series — 5-Hole T-Plate** | 15 series | 112 × 112 mm |
| **40 Series (8mm Slot) — 2-Hole Straight** | 40 series, 8 mm slot | 78 × 38 mm |
| **40 Series (10mm Slot) — 5-Hole L-Plate** | 40 series, 10 mm slot | 118 × 118 mm |

All are 6 mm thick.

## Printing

The plate prints flat without supports. With alignment tabs on, it is flipped so the tabs point up; any counterbores or countersinks then face the bed.

## Usage

```bash
python tslot/joining_plate/joining_plate.py --preset 15_series_5hole_T --export stl
```
