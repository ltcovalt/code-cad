# Parametric CAD Models

Luke's personal [SliderCAD](https://github.com/slidercad/slidercad) model library: parametric parts for 3D printing and RC cars, written in Python with [build123d](https://github.com/gumyr/build123d).

> [!NOTE]
> This is a draft workspace. Models can change or disappear without notice, and may use SliderCAD features that are not released yet. For the maintained library, see [slidercad/models](https://github.com/slidercad/models).

---

## Models

| Model | Description |
| :--- | :--- |
| [Articulated Snake](models/articulated_snake/) | Flexible print-in-place snake with a choice of scales, heads and tails |
| [Container Lid](models/container_lid/) | Replacement snap-on lid for glass food containers (work in progress) |
| [Dygma Defy Thumb Key](models/defy_thumb_key/) | Replacement for the large thumb key on a Dygma Defy keyboard |
| [RC LiPo Battery Caddy](models/rc_battery_caddy/) | Storage rack, pit caddy and magnetic carrying case for RC LiPo hardcase packs |
| [RC Tire Caddy](models/rc_tire_caddy/) | Stacking towers with a locking lid for 1/10 RC tires |
| [Sterilite Gasket Box Latch](models/sterilite_gasket_box_latch/) | Replacement `1932-L` latch for Sterilite 1931–1943 Gasket Box containers |

The container lid, Sterilite latch and both RC caddies use shared specs and components (`machine_screw`, `pull_tab`, `gridfinity_base`) from the [SliderCAD Models](https://github.com/slidercad/models) library, so they need it installed too. The graduated T-slot hardware suite (`tslot_gusset`, `tslot_joining_plate`, `tslot_panel_mount_block`, `tslot_hook`, `tslot_profile`, `tslot_extrusion`, `tslot_quarter_turn_lug`) now lives in [slidercad/models](https://github.com/slidercad/models).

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
python models/rc_battery_caddy/rc_battery_caddy.py --help
```

To see models in a browser, start the viewer with `python -m ocp_viewer` and open `http://127.0.0.1:3939` before running a model. In VS Code, open the OCP CAD Viewer panel instead. Exports go to the gitignored `exports/` folder.

---

## Layout

```
code-cad/
├── library.json     # Library ID and the libraries it needs
├── models/          # Standalone models
└── exports/         # Exported files (gitignored)
```

Each model has its own folder with its script, `presets.json` and README. See [`AGENTS.md`](AGENTS.md) for the authoring rules.
