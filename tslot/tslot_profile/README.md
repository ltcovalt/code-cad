# T-Slot Profile

The slot dimensions and default bolt size of common T-slot extrusions. This is a spec: it holds values only, and the other T-slot models read their sizes from it.

## Profiles

| Preset | Width | Slot opening | Default bolt |
| :--- | :--- | :--- | :--- |
| **15 Series (1.5" / TNUTZ EX-1515)** *(preferred)* | 38.1 mm | 8.13 mm | 5/16" |
| **10 Series (1.0" / 25.4 mm Nominal)** | 25.4 mm | 6.5 mm | 1/4" |
| **20 Series (20 mm / 6mm Slot Nominal)** | 20 mm | 6 mm | M5 |
| **30 Series (30 mm / 8mm Slot Nominal)** | 30 mm | 8 mm | M6 |
| **40 Series — 8mm Slot (Nominal 4040)** | 40 mm | 8.2 mm | M8 |
| **40 Series — 8mm Slot (Item Line 8 / I-Type Nominal)** | 40 mm | 8 mm | M8 |
| **40 Series — 10mm Slot (Bosch / B-Type Nominal)** | 40 mm | 10 mm | M8 |

Only the 15 series is verified, against the TNUTZ EX-1515 drawing. The rest are nominal sizes, and slots vary between manufacturers, so measure your bar before relying on one.

## Adding Your Own Extrusion

Measure the bar and add a preset to `presets.json` with every field set:

| Field | What to measure |
| :--- | :--- |
| `profile_width` | Outside width of one slot's section: 38.1 mm for both 1515 and 1530 |
| `slot_opening` | Width of the slot at the face |
| `slot_inner_width` | Widest part of the cavity behind the lips |
| `lip_thickness` | Thickness of the lips the T-nut pulls against |
| `slot_depth` | Outer face to the floor of the slot |
| `slot_floor_width` | Width of the slot floor between the diagonal webs, ignoring the corner fillets |
| `drop_lock_angle` | Slope of the outer face toward the slot: 0° for flat faces, 1.4° for EX-1515 |
| `default_bolt` | `5/16`, `1/4`, `M8`, `M6` or `M5` |

Every T-slot model can then use it. To check it, print a short [extrusion](../tslot_extrusion/) and compare it with the real bar, or try a [quarter-turn lug](../quarter_turn_lug/) test plug in the slot.
