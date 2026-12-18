# RC LiPo Battery Caddy

Support-free storage rack and pit caddy for RC car LiPo hardcase packs, set up for 2S shorty packs and adjustable to any size.

## Features

- **Battery sizes**: four built-in hardcase sizes, or `custom` length, width and thickness.
- **Three ways up** (`battery.orientation`): `upright` on the narrow end (most compact), `on_edge` on the long edge (lower and more stable), or `flat`.
- **Three layouts** (`layout.pattern`):
  - `grid`: columns × rows, with an optional 90° turn of every slot.
  - `pinwheel`: four packs around a center square, which can be a storage cubby, a finger pull loop, or solid.
  - `auto_pack`: fits as many packs as it can into a target footprint of 42 mm units, mixing slot directions where that helps.
- **Flat or Gridfinity base**: the Gridfinity base sizes itself to the layout and can have magnet pockets and screw holes.
- **Cutouts**: finger notches in the outer walls, and push-out and drain holes in the floor (flat base only).

| `battery.battery_type` | Length × width × thickness |
| :--- | :--- |
| `shorty_standard` *(default)* | 96 × 47 × 25.1 mm |
| `shorty_lcg` | 96 × 47 × 22.5 mm |
| `shorty_ulcg` | 96 × 47 × 18.5 mm |
| `stick_standard` | 139 × 47 × 25.1 mm |

Hardcase sizes vary by brand, so measure your packs. `battery.clearance` (1 mm by default) is the total added to each pocket's length and width, not the gap per side.

## Presets

| Preset | Holds | Size (W × D × H) |
| :--- | :--- | :--- |
| **2S Shorty 4-Pack (Upright)** *(default)* | 4 | 118 × 54 × 48 mm |
| **2S Shorty 4-Pack (2×2 Flat Grid)** | 4 | 61 × 104 × 48 mm |
| **2S Shorty 6-Pack (3×2 Flat Grid)** | 6 | 89 × 104 × 48 mm |
| **2S Shorty 4-Pack (On Long Edge)** | 4 | 118 × 103 × 31 mm |
| **2S Shorty LCG 4-Pack (Upright)** | 4 | 107 × 54 × 48 mm |
| **2S Shorty ULCG / Slim 4-Pack (Upright)** | 4 | 91 × 54 × 48 mm |
| **2S Shorty 4-Pack Pinwheel (Gridfinity 2×2)** | 4 | 83.5 × 83.5 × 53 mm |
| **2S Shorty 4-Pack Pinwheel + Pull Loop (Gridfinity 2×2)** | 4 | 83.5 × 83.5 × 108 mm |
| **2S Shorty 2-Pack Slim Strip (Gridfinity 3×1)** | 2 | 125.5 × 41.5 × 53 mm |
| **2S Shorty 6-Pack Auto-Pack (Gridfinity 3×2)** | 6 | 125.5 × 83.5 × 53 mm |
| **2S Shorty Single Test-Fit Collar** | 1 | 32 × 54 × 15 mm |

The pull loop caddy is verified: it was printed in PCTG, and only the top of the loop needed a little cleanup. The others have not been marked as tested.

## Printing

- Print as laid out, without supports.
- Print the **Test-Fit Collar** first and slide it along a pack. If it is tight or loose, change `battery.clearance`.

## Usage

```bash
python models/rc_battery_caddy/rc_battery_caddy.py --preset shorty_3x2_pack_gridfinity --export stl
```
