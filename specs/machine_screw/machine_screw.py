"""Size of a machine screw, socket or pan head.

Models read the thread, head and self-tapping pilot size from here, so you pick a screw once.
"""

from __future__ import annotations

__role__ = "spec"

from dataclasses import dataclass

from slidercad import param


@dataclass
class MachineScrewParams:
    """Size of a machine screw, socket or pan head."""

    major_diameter: float = param(
        description="Outer diameter of the thread",
        unit="mm",
        min=1.0,
        max=12.0,
        step=0.01,
    )
    head_diameter: float = param(
        description="Diameter of the round head, measured with calipers",
        unit="mm",
        min=2.0,
        max=20.0,
        step=0.01,
    )
    head_height: float = param(
        description="Height of the head above the part",
        unit="mm",
        min=1.0,
        max=12.0,
        step=0.01,
    )
    pilot_diameter: float = param(
        description="Hole diameter that lets the screw cut its own thread in printed plastic",
        unit="mm",
        min=1.0,
        max=10.0,
        step=0.05,
    )
