# Articulated Snake

Parametric print-in-place articulated snake built with `build123d` for SliderCAD.

## Features

- **Raised 1-2-1 diamond scales** (`diamond_scales`), faceted viper chevrons (`keeled_chevron`), or smooth lofted links (`smooth`)
- **Support-free print-in-place hinges**: horizontal cross-bar and closed-loop joints sitting flush on `Z = 0` with tunable `clearance`
- **Adjustable venomous head (`head`)**: choose `arrowhead` (wide jowls & pointed snout), `viper`, or `rounded`, and tune `length_scale`, `width_scale`, `height_scale`, `snout_sharpness`, and `eye_size`
- **Optional rattle tail**: choose between a sleek `tapered` tail tip or a segmented `rattle` with configurable bead count
- **Three build-plate layouts**: `s_curve`, `straight`, and `coiled` spiral

## Printing Recommendations

- **Nozzle**: 0.4 mm (default `0.4 mm` hinge clearance)
- **Layer height**: 0.16–0.20 mm
- **Supports**: None (`0%` supports required)
- **Bed adhesion**: Brim is usually not needed on a clean PEI sheet, though a small outer brim can help if your bed adhesion is marginal (avoid brim inside the hinge slots)
- **Infill / Walls**: 2–3 perimeters, 15% gyroid infill
