# Articulated Snake

Parametric print-in-place articulated snake built with `build123d` for SliderCAD.

## Features

- **Full-coverage scale styles**: choose `overlapping` (multi-row brick-laid overlapping reptile scales with tunable `scale_rows`), `spiky` (dramatic swept bush-viper spikes), `viper_scales` (single-row shingled scale columns), or `smooth` (sleek textureless links)
- **Selectable print-in-place hinges (`joints.style`)**: defaults to `enclosed` (vertical pivot pins and corbelled rings inside a continuous flat belly on `Z = 0` for clean bottoms and strong bed adhesion), with `open_hinge` available as an option (bottom-open horizontal cross-bar hinges for looser vertical drape)
- **Adjustable venomous head (`head`)**: choose `arrowhead` (broad pit-viper jowls & blunt snout), `viper`, or `rounded`, and tune `length_scale`, `width_scale`, `height_scale`, `snout_taper`, `snout_length`, `nose_tip_radius`, `cheek_length`, `cheek_radius`, `eye_size`, and `scale_blend` (subtle rear-head scale transition)
- **Articulated tail & rattle**: choose between an individually articulated `tapered` tail (`tail_segments`) or an individually articulated `rattle` (`rattle_beads`) that follows the spine curve all the way to the tip, with `tail_scale` to adjust overall tail size
- **Three build-plate layouts**: `s_curve`, `straight`, and `coiled` spiral

## Printing Recommendations

- **Nozzle**: 0.4 mm (default `0.4 mm` hinge clearance)
- **Layer height**: 0.16–0.20 mm
- **Supports**: None (`0%` supports required)
- **Bed adhesion**: Brim is usually not needed on a clean PEI sheet, though a small outer brim can help if your bed adhesion is marginal (avoid brim inside the hinge slots)
- **Infill / Walls**: 2–3 perimeters, 15% gyroid infill
