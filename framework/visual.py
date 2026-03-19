"""Visual styles for diagrams."""
from dataclasses import dataclass
from enum import Enum


class LineStyle(Enum):
    """Line style for arrows."""
    SOLID = "solid"
    DASHED = "dashed"
    DOTTED = "dotted"


class ArrowCurve(Enum):
    """Arrow curvature."""
    STRAIGHT = "straight"
    BEND_LEFT = "bend_left"
    BEND_RIGHT = "bend_right"


@dataclass
class VisualMeta:
    """Visual metadata for diagram elements."""
    color: str = "black"
    line_style: LineStyle = LineStyle.SOLID
    curve: ArrowCurve = ArrowCurve.STRAIGHT
    hidden: bool = False  # Hide from diagram


class Colors:
    """Predefined colors."""
    BLUE = "#0000FF"
    GREEN = "#00AA00"
    ORANGE = "#CC7000"
    RED = "#CC0000"
    PINK = "#FF1493"
    PURPLE = "#8B008B"
    BLACK = "#000000"
    GRAY = "#666666"
