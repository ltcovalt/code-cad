# Parametric CAD Models

Luke's personal [SliderCAD](https://github.com/slidercad/slidercad) model library: parametric parts for 3D printing, RC cars and T-slot framing, written in Python with [build123d](https://github.com/gumyr/build123d).

> [!NOTE]
> This is a draft workspace. Models can change or disappear without notice, and may use SliderCAD features that are not released yet. For the maintained library, see [slidercad/models](https://github.com/slidercad/models).

---

## Models

Each model's README covers its options, presets and printing advice.

| Model | Description |
| :--- | :--- |
| [Articulated Snake](models/articulated_snake/) | Print-in-place snake with four scale styles, a tapered or rattle tail, and S-curve, straight or coiled layouts |
| [Container Lid](models/container_lid/) | Snap-fit lid for round and rectangular food containers, with Pyrex and Anchor Hocking presets (work in progress) |
| [RC LiPo Battery Caddy](models/rc_battery_caddy/) | Rack for RC LiPo hardcase packs in grid, pinwheel or auto-packed layouts, on a flat or Gridfinity base |
| [RC Tire Caddy](models/rc_tire_caddy/) | Stacking towers with a snap-on lid for 1/10 RC buggy and truck tires, on a contoured or Gridfinity base |
| [Sterilite Gasket Latch](models/sterilite_gasket_latch/) | Replacement latch for Sterilite Gasket Box containers (work in progress, dimensions are estimates) |

### T-Slot Hardware

These all take their dimensions from one shared extrusion profile, 15 series (1.5") by default, with 10, 20, 30 and 40 series also included.

| Model | Description |
| :--- | :--- |
| [Corner Gusset](tslot/gusset/) | 90° bracket for one to three slots, with four bracing styles |
| [Joining Plate](tslot/joining_plate/) | Flat straight, L, T or cross plate |
| [Panel Mount Block](tslot/panel_mount_block/) | Quarter-turn block that holds a panel flush with the frame |
| [Utility Hook](tslot/tslot_hook/) | J, L or double-prong hook with a quarter-turn or bolted mount |

### Shared Parts

| Part | Description |
| :--- | :--- |
| [Quarter-Turn Lug](tslot/quarter_turn_lug/) | Component: the locking insert used by the hook and panel block, with a test plug for checking the fit |
| [T-Slot Extrusion](tslot/tslot_extrusion/) | Component: a length of extrusion, shown as the bar each part mounts to |
| [T-Slot Profile](tslot/tslot_profile/) | Spec: slot dimensions for each extrusion series. Add your own measured bar here |
| [`helpers/fasteners.py`](helpers/fasteners.py) | Helper: bolt, thread, self-tapping and heat-set insert sizes, and the holes for them |
| [`tslot/tslot_helpers.py`](tslot/tslot_helpers.py) | Helper: alignment tabs and slot spacing |

The container lid and both RC caddies also use components (`pull_tab`, `gridfinity_base`) from the [SliderCAD Models](https://github.com/slidercad/models) library, so they need it installed too.

---

## Using the Models

### In SliderCAD

Add this folder and the SliderCAD Models library to SliderCAD, then pick a model to adjust its parameters and export it.

### From Python

You need Python 3.11 or newer and a viewer:

```bash
pip install build123d slidercad ocp_viewer
```

To use VS Code as the viewer, install `ocp-vscode` instead of `ocp_viewer`, along with the [OCP CAD Viewer](https://marketplace.visualstudio.com/items?itemName=bernhard-42.ocp-cad-viewer) extension (`bernhard-42.ocp-cad-viewer`).

For models that use the SliderCAD Models library, clone it beside this one:

```bash
git clone https://github.com/slidercad/models slidercad-models
```

Then run any model, except the T-slot profile, which is values only:

```bash
python models/rc_battery_caddy/rc_battery_caddy.py --list-presets
python models/rc_battery_caddy/rc_battery_caddy.py --preset shorty_2x2_upright --export stl,step
```

| Option | Does |
| :--- | :--- |
| `--list-presets` | Lists the model's presets |
| `--preset <key>` | Builds a preset instead of the defaults |
| `--export <format>` | Exports `stl`, `step` or `3mf` to the gitignored `exports/` folder |
| `--out <folder>` | Exports somewhere else |
| `--no-show` | Skips the viewer |

To see models in a browser, start the viewer with `python -m ocp_viewer` and open `http://127.0.0.1:3939` before running a model. In VS Code, open the OCP CAD Viewer panel instead.

---

## Layout

```
code-cad/
├── library.json     # Library ID and the libraries it needs
├── helpers/         # Code shared between models
├── models/          # Standalone models
├── tslot/           # T-slot models, with their shared profile, parts and helper
└── exports/         # Exported files (gitignored)
```

Each model has its own folder with its script, `presets.json` and README. See [`AGENTS.md`](AGENTS.md) for the authoring rules.
