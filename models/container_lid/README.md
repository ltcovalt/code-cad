# Container Lid

Snap-fit replacement lid for round and rectangular food containers, such as Pyrex and Anchor Hocking glass bowls and dishes.

> [!NOTE]
> **Work in progress.** Most preset sizes have not been test printed. Measure your container and print a test ring before a full lid.

## Features

- **Round or rectangular**: set `core.shape`, then `core.diameter`, or `core.length`, `core.width` and `core.corner_radius`. For a square container, use equal length and width.
- **Beaded or smooth rims**: `core.rim_style = "beaded"` adds a retention bead that snaps under the glass lip. `"smooth"` is for straight walls: it leaves the bead out and adds two friction ribs inside the skirt instead.
- **Inner seal ring**: a tongue that sits just inside the glass to reduce slosh and leaks.
- **Pull tab**: the shared `pull_tab` component from the SliderCAD Models library, on the edge of round lids and the corner of rectangular ones (`structure.pull_tab_location` can move it to an edge). Grip ribs are on by default and the hanging hole is off. The tab can be turned off.
- **Stacking rim** (off by default): a raised ring on top that locates a stacked container.
- **Flex slots** (off by default): vertical cuts that let a rigid plastic skirt flex over the rim.
- **Test ring** (`core.test_ring`): leaves out the middle of the lid for a quicker fit check. At the default size it uses about 18 cm³ of plastic instead of 44 cm³.

## Measuring Your Container

| Measurement | Parameter |
| :--- | :--- |
| Outside of the rim lip, at its widest | `core.diameter`, or `core.length` and `core.width` |
| Outside corner radius (rectangular) | `core.corner_radius` |
| Height of the rim lip, top to underside | `core.rim_lip_height` |
| Glass thickness at the rim | `core.glass_wall_thickness` |

The bead sits 0.2 mm below the lip unless you set `snap_bead.offset`. For a bowl that narrows below the rim, `structure.skirt_taper` angles the skirt inward to follow it.

## Choosing a Material

There is no material setting. The defaults suit a flexible lid; for a rigid one, change these as a starting point and tune with a test ring:

| Setting | Flexible (TPU 95A) | Rigid (PETG / PCTG) |
| :--- | :--- | :--- |
| `core.fit_tolerance` | `-0.2` mm (default, stretches on) | about `+0.2` mm |
| `snap_bead.depth` | `0.8` mm (default) | about `0.35` mm |
| `flex_slots.enabled` | off (default) | on |

`core.fit_tolerance` is added to the container size, so a negative value makes a tighter lid. The Anchor Hocking presets use -0.6 to -1.4 mm.

## Presets

| Preset | Container size |
| :--- | :--- |
| **Standard Round (150 mm)** *(default)* | 150 mm |
| **Pyrex Round** 1-, 2-, 4- and 7-Cup | 98, 120, 150 and 185 mm |
| **Pyrex Rectangular** 3-, 6- and 11-Cup | 182 × 132, 225 × 175 and 280 × 200 mm |
| **Anchor Hocking Round** 1-, 2-, 4-, 6-, 7- and 10-Cup | 96, 122, 152, 187.3, 186 and 219 mm |
| **Anchor Hocking Rectangular** 4.75-Cup | 195 × 148 mm |

Only **Anchor Hocking Round 6-Cup** has been printed: usable in TPU 95A, slightly loose.

## Printing

The lid is laid out top-down, with the skirt pointing up. Turning on the stacking rim puts that rim on the bed and leaves the top plate raised above it, so it then needs supports.

## Usage

```bash
python models/container_lid/container_lid.py --preset pyrex_round_4_cup --export stl
```

From Python, with `models/container_lid/` as the working folder:

```python
from container_lid import ContainerLidParams, CoreParams, FlexSlotsParams, SnapBeadParams, create_container_lid

# Rigid lid for a rectangular dish
params = ContainerLidParams(
    core=CoreParams(shape="rectangular", length=195.0, width=145.0, corner_radius=22.0, fit_tolerance=0.2),
    snap_bead=SnapBeadParams(depth=0.35),
    flex_slots=FlexSlotsParams(enabled=True),
)
lid = create_container_lid(params)
```
