# T-Slot Utility Hook

Hook for cables, hoses and tools that mounts to a T-slot extrusion, either with a quarter turn or with a bolt.

## Features

- **Two mounts** (`mount.mount_type`):
  - `quarter_turn` (default): a separate printed [lug](../quarter_turn_lug/) locks into the slot without hardware. Best for light loads.
  - `bolted`: one piece, held by a bolt and T-nut. Use this for heavy loads. Optional alignment tabs stop it twisting.
- **Three shapes** (`hook.style`): a curved `J`, a square `L`, or `double_prong` for tools that hang between two arms.
- **Adjustable size**: reach, lip height, width, arm thickness and root gusset.

The app shows the extrusion for reference. It is not exported.

## Presets

| Preset | Extrusion | Mount | Reach |
| :--- | :--- | :--- | :--- |
| **15 Series Quarter-Turn J-Hook** *(default)* | 15 series | Quarter turn | 32 mm |
| **15 Series — Heavy Bolted J-Hook** | 15 series | Bolted, 5/16" | 45 mm |
| **15 Series — Double-Prong Tool Hook** | 15 series | Bolted, 5/16" | 40 mm |
| **40 Series (8mm Slot) — Quarter-Turn J-Hook** | 40 series, 8 mm slot | Quarter turn | 32 mm |
| **40 Series (10mm Slot) — Bolted L-Hook** | 40 series, 10 mm slot | Bolted, M8 | 40 mm |

No load rating has been tested.

## Assembly (Quarter Turn)

1. Slide the lug into the dovetail on the back of the hook until it stops.
2. Hold the hook sideways and push the lug into the slot.
3. Turn the hook 90° clockwise, seen from the front, until it stops upright.

## Printing

Print as laid out, without supports. The hook lies on its side so its layers follow the curve, which is the strongest way to print it. The quarter-turn version puts the hook and lug on one plate; `mount.part_mode` outputs either one alone.

Check the lug's fit in your extrusion with its [test plug](../quarter_turn_lug/) first.

## Usage

```bash
python tslot/tslot_hook/tslot_hook.py --preset 15_series_bolted_heavy --export stl
```
