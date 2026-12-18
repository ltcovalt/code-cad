# T-Slot Panel Mount Block

Two-piece block that holds a panel flush with the outer face of a T-slot frame. It locks into the slot with a quarter turn, so it can be added to a frame that is already built.

## How It Works

1. Slide the [quarter-turn lug](../quarter_turn_lug/) into the dovetail on the back of the block until it stops.
2. Hold the block turned 90° and push the lug into the slot.
3. Turn the block 90° clockwise, seen from outside the slot, until it stops.
4. Set the panel on the block and bolt it down.

Set `panel.panel_thickness` to your panel. `panel.flush_offset` sets the panel deeper, for example to leave room for a gasket.

## Fastener Options

| `fastener.fastener_type` | Use it for |
| :--- | :--- |
| `printed_thread` *(default)* | A machine screw straight into printed threads, M4–M8, 1/4-20 or 5/16-18 |
| `self_tapping` | A bolt that cuts its own thread in a smooth pilot hole |
| `heat_set_insert` | A brass insert, for repeated use |
| `square_nut` | A captive nut that slides in from the side, with 6 mm of travel to line up with the panel hole |

All default to M6, and each has a custom size. Heat-set insert dimensions vary by brand, so check yours against the hole size.

## Presets

| Preset | Extrusion | Panel | Fastener |
| :--- | :--- | :--- | :--- |
| **15 Series 1/4" Flush Panel Block (Printed M6)** *(default)* | 15 series | 6.35 mm | Printed thread |
| **15 Series — 1/4" Panel (Captive M6 Square Nut)** | 15 series | 6.35 mm | Square nut |
| **15 Series — 1/4" Panel (M6 Heat-Set Insert)** | 15 series | 6.35 mm | Heat-set insert |
| **15 Series — 1/8" Panel (Thin DIN 562 Nut)** | 15 series | 3.18 mm | Thin square nut |
| **40 Series (8mm Slot) — 1/4" Panel (Printed M6)** | 40 series, 8 mm slot | 6.35 mm | Printed thread |
| **40 Series (10mm Slot) — 6mm Panel (Printed M6)** | 40 series, 10 mm slot | 6 mm | Printed thread |

## Printing

Both pieces print on one plate without supports: the block upright, and the lug on its side so its layers run along its length. `panel.part_mode` outputs one piece alone, or `assembled` to check the fit on screen.

Check the lug's fit in your extrusion with its [test plug](../quarter_turn_lug/) before printing a full set.

## Usage

```bash
python tslot/panel_mount_block/panel_mount_block.py --preset 15_series_m6_heat_set --export stl
```
