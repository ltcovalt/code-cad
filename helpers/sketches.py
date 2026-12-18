"""Sketch shapes shared by several models."""

from __future__ import annotations

__role__ = "helper"

from build123d import Rectangle, RectangleRounded


def rounded_rectangle(width: float, height: float, radius: float) -> None:
    """Add a centered rectangle to the active sketch, limiting the radius to what fits."""
    r = min(radius, width / 2.0 - 0.1, height / 2.0 - 0.1)
    if r > 0.05:
        RectangleRounded(width, height, r)
    else:
        Rectangle(width, height)
