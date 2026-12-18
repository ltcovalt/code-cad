# RC Tire Caddy

Stacks 1/10 RC buggy and truck tires in C-shaped towers, with a snap-on lid. The default is one tower holding a full set of 2WD carpet tires: 2 rears and 2 fronts.

## Features

- **Tire sizes**: five built-in profiles, or `custom` front and rear sizes.
- **Four arrangements** (`layout.arrangement`):
  - `per_set`: 2 rears and 2 fronts in each tower.
  - `by_axle`: separate towers sized for fronts and rears.
  - `rears_only` / `fronts_only`: one size throughout; you choose the number of towers and tires per tower.
- **C-sleeve towers**: a 90° front opening for reaching the tires, and a sloped reinforcement at the base. Neighboring towers share a wall.
- **Wall cutouts** (`cutouts.shape`): `hex_truss` (default), `honeycomb`, `crowned_arch`, `teardrop` or `stadium`. The wall between towers stays solid unless you turn on `cutouts.shared_wall`, so tire pins do not snag on it.
- **Two lid styles** (`lid.style`): `outer_cap` slips over all the towers as one piece, and `inner_plug` presses into each tower separately. Towers of different heights, as `by_axle` makes, always get plugs.
- **Contoured or Gridfinity base**: the Gridfinity base sizes itself. One 2WD tower needs 3×3 units.
- **Center-rod alternatives** (`support.support_style`): an M4 or M5 threaded rod with a printed knob, or a printed post with a body-clip hole and no lid.

| `tire.tire_profile` | Rear (OD × width) | Front (OD × width) |
| :--- | :--- | :--- |
| `buggy_2wd_carpet_slim` *(default)* | 84 × 41 mm | 76 × 24 mm |
| `buggy_2wd_carpet_wide` | 84 × 41 mm | 78 × 29 mm |
| `buggy_4wd_carpet` | 84 × 41 mm | 78 × 31 mm |
| `buggy_2wd_dirt` | 85 × 42 mm | 80 × 28 mm |
| `stadium_truck` | 106 × 52 mm | 106 × 52 mm |

## Presets

Sizes are for the caddy alone, without its lid.

| Preset | Holds | Size (W × D × H) |
| :--- | :--- | :--- |
| **Single Tower + Lid** *(default)* | 1 set (4 tires) | 100 × 100 × 138 mm |
| **Double Tower** | 2 sets (8 tires) | 191 × 100 × 138 mm |
| **Single Tower - Honeycomb** | 1 set (4 tires) | 100 × 100 × 138 mm |
| **C-Sleeve & Press-Fit Lid Test Ring (22 mm)** | Fit check | 100 × 100 × 26 mm |

## Printing

- Print without supports. The lid prints top-down.
- The caddy and lid share one plate by default, which needs about 212 mm of bed depth at the default size. For a smaller bed, set `lid.output` to `caddy` and `lid` and print them separately.
- Print the test ring first. It checks the tire fit (`tire.radial_clearance`, added to the diameter) and the lid fit (`lid.clearance`, per side).
- If the lid is hard to snap on in a rigid filament, lower `lid.snap_bead` or turn on `lid.flexure_slots`.
- For the rod styles, raise `base.base_thickness` so the nut sits fully in the base: 6 mm for M4, 6.5 mm for M5.

## Usage

```bash
python models/rc_tire_caddy/rc_tire_caddy.py --preset double_tower_1_10_2wd_carpet_2_sets_8_tires --export stl
```
