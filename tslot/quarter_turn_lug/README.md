# Quarter-Turn Lug

Drops into a T-slot and locks with a 90° turn. This is the shared part that holds the [utility hook](../tslot_hook/) and [panel mount block](../panel_mount_block/) to the extrusion; on its own, it prints a test plug for checking the fit.

## Checking the Fit

Set `standalone_style` to `test_plug` and print it. The plug has a thumb grip marked with the settings that change the fit:

| Mark | Parameter | If the fit is wrong |
| :--- | :--- | :--- |
| `W` | `width_clearance` | Raise it if the plug will not drop into the slot |
| `S` | `stop_clearance` | Raise it if the plug stops before 90°, lower it if it turns past |
| `N` | `neck_clearance` | Raise it if the plug is too tight to turn, lower it if it rattles in and out |

Plain numbers are millimeters, so the default plug reads `W.25`, `S0` and `N+.05`. Use the values that fit in the `lug` settings of the hook or panel block.

If the corners rub during the turn, raise `cavity_clearance`, which is not marked on the plug.

## Other Options

- **Turn direction**: clockwise to lock, seen from outside the slot, or counterclockwise. `rotation_stop` off removes the stop, so it turns freely either way.
- **Depth**: fills the slot down to its floor unless you set `head_thickness`.
- **Standalone output**: `dovetail_side` (default) is the insert style the hook uses, and `dovetail_vertical` the style the panel block uses. Print spares from the hook or block itself with its `lug` part output, so the dovetail size matches.

## Presets

| Preset | Description |
| :--- | :--- |
| **Snug Cam Fit** *(default)* | Standard clearances with a 90° stop |
| **Loose Drop-In Fit** | More clearance, for painted or powder-coated extrusion or an uncalibrated printer |
| **Tight Cam Preload** | Less clearance, for a firm clamp |
| **Bidirectional (No Stop)** | No stop, turns either way |

All use the 15 series [profile](../tslot_profile/); change `profile` for another extrusion.

## Printing

Prints flat on its side without supports, so its layers run along the neck rather than across it.

## Usage

```bash
python tslot/quarter_turn_lug/quarter_turn_lug.py --preset loose_fit --export stl
```

To build it into another model, bind the lug's profile to the model's own so both always match:

```python
from tslot.quarter_turn_lug import QuarterTurnLugParams

lug: QuarterTurnLugParams = group(QuarterTurnLugParams, bind={"profile": "profile"})
```

`compute_dovetail_spec` and `create_lug_dovetail_socket` make the matching socket. [`tslot_hook.py`](../tslot_hook/tslot_hook.py) shows the full pattern.
