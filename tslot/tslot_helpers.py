"""T-slot domain helpers: anti-rotation alignment tabs and multi-slot pitch offsets."""

from __future__ import annotations

__role__ = "helper"

from dataclasses import dataclass

from build123d import Align, Axis, Box, BuildPart, Locations, Part, chamfer
from slidercad import param

from tslot.tslot_profile import TSlotProfileParams


@dataclass
class AlignmentTabParams:
    """Anti-rotation alignment boss engaged in the extrusion T-slot."""

    enabled: bool = param(
        False,
        label="Alignment Tabs",
        description="Add anti-rotation tabs that index into the T-slot opening (off by default for support-free printing)",
    )
    depth: float = param(
        2.5,
        label="Tab Depth",
        description="Protrusion depth into the T-slot opening",
        unit="mm",
        min=0.8,
        max=6.0,
        step=0.1,
        when={"enabled": True},
    )
    clearance: float = param(
        0.2,
        label="Tab Width Clearance",
        description="Per-side clearance inside the slot opening",
        unit="mm",
        min=0.05,
        max=0.6,
        step=0.05,
        when={"enabled": True},
    )
    chamfer: float = param(
        0.6,
        label="Lead-In Chamfer",
        description="Chamfer around the bottom tip of the alignment tab for easy seating",
        unit="mm",
        min=0.0,
        max=2.0,
        step=0.1,
        when={"enabled": True},
    )


def create_alignment_tab(
    params: AlignmentTabParams,
    profile: TSlotProfileParams,
    *,
    length: float,
    overlap: float = 0.5,
) -> Part:
    """Create an anti-rotation tab along X, protruding along -Z with +overlap into host."""
    tab_width = max(1.5, profile.slot_opening - 2.0 * params.clearance)
    tab_depth = min(params.depth, max(0.8, profile.slot_depth - 0.5))
    safe_length = max(2.0, length)
    total_h = tab_depth + overlap

    with BuildPart() as tab:
        with Locations((0, 0, -tab_depth)):
            Box(
                safe_length,
                tab_width,
                total_h,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        safe_chamfer = min(
            params.chamfer,
            tab_depth * 0.4,
            tab_width * 0.3,
            safe_length * 0.25,
        )
        if safe_chamfer > 0.05:
            bottom_face = tab.faces().sort_by(Axis.Z)[0]
            chamfer(bottom_face.edges(), length=safe_chamfer)

    return tab.part


def slot_center_offsets(count: int, pitch: float) -> list[float]:
    """Return symmetric slot centerline offsets for ``count`` parallel slots."""
    return [(i - (count - 1) / 2.0) * pitch for i in range(count)]
