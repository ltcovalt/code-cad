"""T-slot aluminum extrusion profile specification.

The mating dimensions of a T-slot extrusion series: slot opening, cavity, lip, depth and
the default bolt. Presets cover common imperial and metric series; measure a bar you own
and save it as your own preset to use it in every model that links this spec.

A spec holds values only and never builds geometry: `tslot/tslot_extrusion` draws the bar.
"""

from __future__ import annotations

__role__ = "spec"

import math
from dataclasses import dataclass
from typing import Literal

from slidercad import param


@dataclass
class TSlotProfileParams:
    """T-slot extrusion mating dimensions and default hardware size."""

    profile_width: float = param(
        label="Profile Width",
        description="Outer square width of a single extrusion slot pitch (EX-1515 = 38.10, 40 Series = 40.0)",
        unit="mm",
        min=15.0,
        max=60.0,
        step=0.1,
    )
    slot_opening: float = param(
        label="Slot Opening",
        description="Clear outer slot opening width (EX-1515 = 8.13, 40 Series = 8.0/8.2 or 10.0)",
        unit="mm",
        min=4.0,
        max=14.0,
        step=0.05,
    )
    slot_inner_width: float = param(
        label="Slot Cavity Width",
        description="Maximum internal T-slot cavity width behind the retention lips (EX-1515 = 20.57)",
        unit="mm",
        min=8.0,
        max=26.0,
        step=0.1,
    )
    lip_thickness: float = param(
        label="Lip Thickness",
        description="Depth of the inward-facing T-slot lip hook (EX-1515 = 4.06)",
        unit="mm",
        min=1.2,
        max=8.0,
        step=0.05,
    )
    slot_depth: float = param(
        label="Slot Total Depth",
        description="Total depth from outer face datum to the flat slot floor (EX-1515 = 12.31, i.e., 19.05 - 13.49/2)",
        unit="mm",
        min=4.0,
        max=18.0,
        step=0.05,
    )
    slot_floor_width: float = param(
        label="Slot Floor Width",
        description="Theoretical P.I. width of the T-slot floor between 45° diagonal webs (EX-1515 = 9.18 P.I., 5.24 flat between R4.76 fillets)",
        unit="mm",
        min=4.0,
        max=18.0,
        step=0.1,
    )
    drop_lock_angle: float = param(
        label="Drop-Lock Face Angle",
        description="Inward outer-face slope from corners toward slot opening (EX-1515 = 1.4°, flat metric = 0°)",
        unit="°",
        min=0.0,
        max=3.0,
        step=0.1,
    )
    default_bolt: Literal["5/16", "1/4", "M8", "M6", "M5"] = param(
        label="Default Bolt Size",
        description="Default bolt size used when a model's fastener is set to 'auto'",
    )

    @property
    def effective_lip_depth(self) -> float:
        """Distance from the outer corner datum to the inner lip tip face."""
        width = max(12.0, self.profile_width)
        half = width / 2.0
        scale = width / 38.1
        slot_open = min(self.slot_opening, width * 0.45)
        inner_w = max(slot_open + 1.0, min(self.slot_inner_width, width - 3.2 * scale))
        corner_r = min(3.18 * scale, max(0.5, (width - inner_w) / 3.0))
        lip_bead_half = min(
            slot_open / 2.0 + 2.795 * scale,
            slot_open / 2.0 + (inner_w - slot_open) * 0.42,
        )
        y_lip_ref = (slot_open / 2.0 + lip_bead_half) / 2.0 + 0.39 * scale
        drop_at_lip = max(
            0.0,
            (half - corner_r - y_lip_ref) * math.tan(math.radians(max(0.0, self.drop_lock_angle))),
        )
        return self.lip_thickness + drop_at_lip
