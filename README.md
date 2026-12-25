# Parametric CAD Models

Luke's personal [SliderCAD](https://github.com/slidercad/slidercad) model library: parametric parts for 3D printing, RC cars and T-slot framing, written in Python with [build123d](https://github.com/gumyr/build123d).

> [!NOTE]
> This is a draft workspace. Models can change or disappear without notice, and may use SliderCAD features that are not released yet. For the maintained library, see [slidercad/models](https://github.com/slidercad/models).

---

## Models

| Model | Description |
| :--- | :--- |
| [Articulated Snake](models/articulated_snake/) | Flexible print-in-place snake with a choice of scales, heads and tails |
| [Container Lid](models/container_lid/) | Replacement snap-on lid for glass food containers (work in progress) |
| [RC LiPo Battery Caddy](models/rc_battery_caddy/) | Storage rack, pit caddy and magnetic carrying case for RC LiPo hardcase packs |
| [RC Tire Caddy](models/rc_tire_caddy/) | Stacking towers with a snap-on lid for 1/10 RC tires |
| [Sterilite Gasket Box Latch](models/sterilite_gasket_box_latch/) | Replacement `1932-L` latch for Sterilite 1931–1943 Gasket Box containers |

### T-Slot Hardware

These all take their dimensions from one shared extrusion profile.

| Model | Description |
| :--- | :--- |
| [Corner Gusset](tslot/gusset/) | 90° bracket for joining two extrusions |
| [Joining Plate](tslot/joining_plate/) | Flat straight, L, T or cross plate for joining extrusions |
| [Panel Mount Block](tslot/panel_mount_block/) | Holds a panel flush with the frame |
| [Utility Hook](tslot/tslot_hook/) | Hangs cables, hoses and tools from an extrusion |

### Shared Parts

| Part | Description |
| :--- | :--- |
| [Quarter-Turn Lug](tslot/quarter_turn_lug/) | Component: the locking insert used by the hook and panel block |
| [T-Slot Extrusion](tslot/tslot_extrusion/) | Component: a length of extrusion, shown as the bar each part mounts to |
| [Machine Screw](specs/machine_screw/) | Spec: thread, pilot, and optional head sizes for machine screws. Add your own here |
| [T-Slot Profile](tslot/tslot_profile/) | Spec: slot dimensions for each extrusion. Add your own here |
| [`helpers/fasteners.py`](helpers/fasteners.py) | Helper: fastener hole cutouts, heat-set insert sizes and printed internal threads |
| [`tslot/tslot_helpers.py`](tslot/tslot_helpers.py) | Helper: shared slot geometry, alignment tabs and slot spacing |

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

Then run any model with `--help` to see how to pick a preset, export or skip the viewer:

```bash
python tslot/gusset/gusset.py --help
```

To see models in a browser, start the viewer with `python -m ocp_viewer` and open `http://127.0.0.1:3939` before running a model. In VS Code, open the OCP CAD Viewer panel instead. Exports go to the gitignored `exports/` folder.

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
