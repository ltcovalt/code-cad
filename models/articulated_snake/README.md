# Articulated Snake

Print-in-place articulated snake. It comes off the bed as one flexible piece, with no assembly.

## Features

- **Size and pose (`body`)**: set `total_length`, `width` and `height`, and lay it out as an `s_curve`, `straight` or `coiled`. The number of segments is worked out from the size unless you set `segment_count`.
- **Scale styles (`scales.style`)**: `overlapping` (staggered rows of reptile scales, set by `scale_rows`), `spiky` (swept bush-viper spikes), `viper_scales` (a single row per segment) or `smooth`. `scale_relief` sets how far the scales stand out.
- **Hinges (`joints.style`)**: `enclosed` (default) hides vertical pins behind a flat, closed belly that grips the bed well. `open_hinge` uses cross-bars open at the bottom, for a looser vertical drape.
- **Head (`head`)**: `arrowhead` (broad pit viper), `viper` or `rounded`, with controls for length, width, height, snout, nose, cheeks and eyes. `scale_blend` carries a light scale texture onto the back of the head.
- **Tail (`scales.tail_style`)**: `tapered` with 1–5 articulated pieces (`tail_segments`), or `rattle` with 2–7 (`rattle_beads`). `tail_scale` resizes either one.

## Presets

| Preset | Scales and tail | Bed space |
| :--- | :--- | :--- |
| **6" Arrowhead Viper** *(default)* | Overlapping, tapered | 117 × 85 mm |
| **6" Diamondback Rattlesnake** | Overlapping, 4-bead rattle | 112 × 89 mm |
| **6" Straight Viper** | Viper scales, tapered | 153 × 19 mm |
| **10" Coiled Rattlesnake** | Overlapping, 5-bead rattle | 95 × 112 mm |
| **6" Spiky Bush Viper** | Spiky, tapered | 117 × 85 mm |
| **6" Smooth Fidget Snake** | Smooth, tapered | 117 × 83 mm |
| **4.5" Mini Pocket Fidget** | Overlapping, tapered | 99 × 57 mm |
| **6" Loose Tolerance (0.5 mm)** | Overlapping, tapered | 118 × 85 mm |

## Printing Recommendations

- **Nozzle**: 0.4 mm
- **Layer height**: 0.16–0.20 mm
- **Supports**: none. Supports inside the hinges would lock them.
- **Bed adhesion**: a brim is usually not needed on a clean PEI sheet. If you add one, keep it to the outside and out of the gaps between segments.
- **Walls and infill**: 2–3 perimeters, 15% gyroid
- **Stiff or fused joints**: try the **Loose Tolerance** preset, or raise `joints.clearance` from its 0.4 mm default.

## Usage

```bash
python models/articulated_snake/articulated_snake.py --preset coiled_rattler_10in --export 3mf
```
