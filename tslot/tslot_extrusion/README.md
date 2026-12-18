# T-Slot Extrusion

A length of T-slot extrusion, drawn from a [T-slot profile](../tslot_profile/). The other T-slot models show it as the bar they mount to.

- `profile`: the extrusion series to draw.
- `length`: 80 mm by default.
- `centered`: centers the bar on Z = 0 instead of standing it on the build plate.

It can also be printed, as a stand-in for testing the fit of other parts or to compare a profile with a real bar. It is not a structural replacement for aluminum.

## Usage

```bash
python tslot/tslot_extrusion/tslot_extrusion.py --export stl
```

In a model's `preview_<stem>`, use `reference_extrusion(profile, length)`, which returns a bar centered on Z = 0:

```python
from tslot.tslot_extrusion import reference_extrusion
```
