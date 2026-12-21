"""Thread size of a machine screw.

Models read the thread and self-tapping pilot size from here, so you pick a screw once.
"""

from __future__ import annotations

__role__ = "spec"

from dataclasses import dataclass

from slidercad import param


@dataclass
class MachineScrewParams:
    """Thread size of a machine screw."""

    major_diameter: float = param(
        description="Outer diameter of the thread",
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
