# Parametric CAD Models (build123d)

A collection of parametric, code-driven 3D CAD models and generators built with [build123d](https://github.com/gumyr/build123d) and Python. Designed primarily for 3D printing, functional workshop organization, and rack hardware.

---

## Prerequisites

1. **Python 3.10+** (with virtual environment recommended)
2. **CAD Libraries & Viewer**:
   - **Standalone / Neovim / Browser (Recommended)**:
     ```bash
     pip install build123d ocp_viewer
     ```
   - **VS Code Extension**:
     ```bash
     pip install build123d ocp-vscode
     ```
     Install the **OCP CAD Viewer** extension (`bierpatese.ocp-cad-viewer` or `OCP CAD Viewer`) in VS Code.

---

## 3D Interactive Viewer Setup

All model scripts include universal viewer bindings that automatically support both standalone `ocp_viewer` and VS Code `ocp-vscode`:

- **Standalone Mode (Neovim / Terminal / Browser)**:
  1. Start the standalone viewer server in a terminal or tmux split:
     ```bash
     python -m ocp_viewer
     # (or python -m ocp_vscode if using ocp-vscode)
     ```
  2. Open **`http://127.0.0.1:3939`** in your browser.
  3. Execute any script (e.g. from Neovim via `:!python %` or terminal `python model.py`). The 3D model immediately streams to your browser tab.

- **VS Code Mode**:
  Open the **OCP CAD Viewer** panel in VS Code before executing scripts.

---

## Repository Structure

Each generator is structured in its own directory with its source script, optional `presets.json`, and dedicated documentation. Standalone script exports write to the gitignored root `exports/` directory:

```
cad/
├── .gitignore
├── README.md                   # Repository overview (this file)
├── exports/                    # Gitignored output directory for local STL/STEP/3MF exports
├── utils/                      # Core zero-dependency helpers (params.py, runner.py)
├── models/                     # 3D printable model scripts
│   ├── bottle_caddy/           # Benchtop and Gridfinity storage caddy for cylindrical bottles
│   ├── container_lid/          # Snap-fit lids for round and rectangular food containers (WIP)
│   ├── rc_battery_caddy/       # Storage rack and pit caddy for RC LiPo hardcase batteries
│   ├── rc_tire_caddy/          # Vertical stacking C-sleeve caddy for 1/10 RC buggy tires
│   └── sterilite_gasket_latch/ # Replacement latch for Sterilite Gasket Box containers
└── .agents/                    # Agent skills, references, and validation scripts
```

---

## Available Models

| Model | Description | Output Formats |
| :--- | :--- | :--- |
| **[Bottle Caddy](models/bottle_caddy/)** | Parametric benchtop and Gridfinity storage caddy for cylindrical bottles (RC shock oil, diff fluid, CA glue, hobby paints) with grid/staggered layouts, rectangular or scalloped walls, label-viewing windows, and test-fit collar mode. | STL, STEP |
| **[Container Lid](models/container_lid/)** | Snap-fit lid for round and rectangular food containers with sealing bead, stacking rim, and pull tab, plus Pyrex and Anchor Hocking presets (WIP). | STL, STEP |
| **[RC LiPo Battery Caddy](models/rc_battery_caddy/)** | Storage rack and pit caddy for RC LiPo hardcase batteries (2S shorty, LCG, ULCG, stick, and custom packs) with flat or Gridfinity base, grid/pinwheel/auto-pack layouts, grip cutouts, and test-fit mode. | STL, STEP |
| **[RC Tire Caddy](models/rc_tire_caddy/)** | Vertical stacking C-sleeve caddy for 1/10 RC buggy & stadium truck tires (2WD/4WD carpet, dirt, custom) with 45° base root gussets, joined tower bridges, support-free hex-truss cutouts, matching press-fit retention lids, flat or Gridfinity base, and test-fit mode. | STL, STEP |
| **[Sterilite Gasket Latch](models/sterilite_gasket_latch/)** | Replacement hinged latch for Sterilite Gasket Box containers with snap-in or dowel pivot pins, tunable clamp reach, undercut catch hook, thumb tab, and flat-back easy-print mode (WIP, unverified dimensions). | STL, STEP |

---

## Workflow & Tips

- **Shared Components**: Reusable components (`gridfinity_base`, `pull_tab`) are not duplicated here. Models import them from the `slidercad_models` library via `library.json` (`from slidercad_models.components...`) — both inside SliderCAD and standalone via `register_libraries(__file__)`.

- **Interactive Viewer**: Scripts call `show()` using `ocp_viewer` (with fallback to `ocp_vscode`). Run `python -m ocp_viewer` (or open the VS Code panel) before executing scripts.
- **Multi-Material Slicing**: For multi-color flush inlays, multi-body `.step` files can be imported directly into Bambu Studio, OrcaSlicer, or PrusaSlicer as a unified multi-part object with 1-click filament slot assignment.
