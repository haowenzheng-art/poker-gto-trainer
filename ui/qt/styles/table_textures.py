"""
Enhanced table textures and gradients for realistic poker table appearance.

This module provides advanced visual effects for the poker table including:
- Multi-layered gradients for depth
- Felt texture patterns
- Wood rim effects
- Lighting highlights
- Shadow effects
"""
from PyQt6.QtGui import (QColor, QLinearGradient, QRadialGradient, QBrush,
                          QPen, QPainter, QPainterPath, QPolygonF)
from PyQt6.QtCore import Qt, QPointF, QRectF
from typing import Tuple, Optional
import math


def create_realistic_table_felt(width: int, height: int,
                                 color_scheme: str = "classic_green") -> QLinearGradient:
    """Create a realistic table felt gradient with depth and lighting.

    Args:
        width: Table width
        height: Table height
        color_scheme: Color scheme name

    Returns:
        Linear gradient for table surface
    """
    color_schemes = {
        "classic_green": {
            "dark": "#0a3d1c",
            "mid_dark": "#14532d",
            "mid": "#166534",
            "mid_light": "#22c55e",
            "light": "#4ade80",
        },
        "deep_blue": {
            "dark": "#0c1929",
            "mid_dark": "#0f2744",
            "mid": "#1e3a5f",
            "mid_light": "#3b82f6",
            "light": "#60a5fa",
        },
        "burgundy": {
            "dark": "#3c0a0a",
            "mid_dark": "#7f1d1d",
            "mid": "#991b1b",
            "mid_light": "#dc2626",
            "light": "#f87171",
        },
        "emerald": {
            "dark": "#064e3b",
            "mid_dark": "#065f46",
            "mid": "#10b981",
            "mid_light": "#34d399",
            "light": "#6ee7b7",
        },
        "midnight": {
            "dark": "#020617",
            "mid_dark": "#0f172a",
            "mid": "#1e293b",
            "mid_light": "#334155",
            "light": "#475569",
        },
    }

    colors = color_schemes.get(color_scheme, color_schemes["classic_green"])

    gradient = QLinearGradient(0, 0, 0, height)
    gradient.setColorAt(0.0, QColor(colors["dark"]))
    gradient.setColorAt(0.15, QColor(colors["mid_dark"]))
    gradient.setColorAt(0.35, QColor(colors["mid"]))
    gradient.setColorAt(0.5, QColor(colors["mid_light"]))
    gradient.setColorAt(0.65, QColor(colors["mid"]))
    gradient.setColorAt(0.85, QColor(colors["mid_dark"]))
    gradient.setColorAt(1.0, QColor(colors["dark"]))

    return gradient


def create_rim_gradient(width: int, height: int,
                        wood_type: str = "dark_oak") -> QLinearGradient:
    """Create wood rim gradient.

    Args:
        width: Table width
        height: Table height
        wood_type: Type of wood

    Returns:
        Linear gradient for rim
    """
    wood_types = {
        "dark_oak": {
            "dark": "#2d1f14",
            "mid": "#4a3728",
            "light": "#6b4c35",
        },
        "mahogany": {
            "dark": "#3d1e1e",
            "mid": "#5c2e2e",
            "light": "#7c3f3f",
        },
        "cherry": {
            "dark": "#4a1c1c",
            "mid": "#6b2c2c",
            "light": "#8c3c3c",
        },
        "walnut": {
            "dark": "#3d2b1f",
            "mid": "#5c422f",
            "light": "#7d583f",
        },
    }

    colors = wood_types.get(wood_type, wood_types["dark_oak"])

    gradient = QLinearGradient(0, 0, width, height)
    gradient.setColorAt(0.0, QColor(colors["dark"]))
    gradient.setColorAt(0.2, QColor(colors["mid"]))
    gradient.setColorAt(0.5, QColor(colors["light"]))
    gradient.setColorAt(0.8, QColor(colors["mid"]))
    gradient.setColorAt(1.0, QColor(colors["dark"]))

    return gradient


def create_felt_texture_pattern(width: int, height: int,
                                 density: float = 0.3) -> QPainterPath:
    """Create a felt texture pattern using small dots.

    Args:
        width: Table width
        height: Table height
        density: Density of texture (0.0 to 1.0)

    Returns:
        QPainterPath with texture dots
    """
    import random
    random.seed(42)  # Consistent pattern

    path = QPainterPath()

    spacing = max(2, int(10 - density * 8))
    dot_size = 1

    for x in range(0, width, spacing):
        for y in range(0, height, spacing):
            if random.random() < density:
                # Add small dot
                path.addEllipse(QPointF(x + random.uniform(-1, 1),
                                       y + random.uniform(-1, 1)),
                               dot_size, dot_size)

    return path


def create_wood_grain_pattern(width: int, height: int,
                               intensity: float = 0.2) -> QPainterPath:
    """Create wood grain pattern for the rim.

    Args:
        width: Table width
        height: Table height
        intensity: Intensity of grain

    Returns:
        QPainterPath with grain lines
    """
    import random
    random.seed(42)

    path = QPainterPath()

    num_lines = int(20 + intensity * 30)

    for i in range(num_lines):
        # Create curved grain lines
        path.moveTo(0, random.uniform(0, height))

        # Bezier curve
        cp1 = QPointF(width * 0.3, random.uniform(0, height))
        cp2 = QPointF(width * 0.7, random.uniform(0, height))
        end = QPointF(width, random.uniform(0, height))

        path.cubicTo(cp1, cp2, end)

    return path


def create_table_shadow(width: int, height: int,
                       shadow_size: int = 20) -> QRadialGradient:
    """Create a radial gradient for table shadow.

    Args:
        width: Table width
        height: Table height
        shadow_size: Size of shadow

    Returns:
        Radial gradient for shadow
    """
    cx, cy = width / 2, height / 2
    max_dim = max(width, height)

    gradient = QRadialGradient(cx, cy, max_dim / 2 + shadow_size)
    gradient.setColorAt(0.6, QColor(0, 0, 0, 0))
    gradient.setColorAt(0.8, QColor(0, 0, 0, 50))
    gradient.setColorAt(0.95, QColor(0, 0, 0, 100))
    gradient.setColorAt(1.0, QColor(0, 0, 0, 0))

    return gradient


def create_lighting_highlight(width: int, height: int,
                              intensity: float = 0.15) -> QRadialGradient:
    """Create a lighting highlight gradient.

    Args:
        width: Table width
        height: Table height
        intensity: Intensity of highlight (0.0 to 1.0)

    Returns:
        Radial gradient for lighting highlight
    """
    cx, cy = width / 2, height / 2 - height * 0.2  # Light from above
    radius = min(width, height) * 0.6

    gradient = QRadialGradient(cx, cy, radius)
    alpha = int(255 * intensity)
    gradient.setColorAt(0.0, QColor(255, 255, 255, alpha))
    gradient.setColorAt(0.5, QColor(255, 255, 255, alpha // 2))
    gradient.setColorAt(1.0, QColor(255, 255, 255, 0))

    return gradient


def create_inner_line_gradient(width: int, height: int,
                               line_color: str = "#4ade80") -> QLinearGradient:
    """Create gradient for the inner decorative line.

    Args:
        width: Table width
        height: Table height
        line_color: Base color for the line

    Returns:
        Linear gradient for inner line
    """
    gradient = QLinearGradient(0, 0, 0, height)
    gradient.setColorAt(0.0, QColor(line_color))
    gradient.setColorAt(0.5, QColor(line_color).lighter(120))
    gradient.setColorAt(1.0, QColor(line_color))

    return gradient


def get_table_stroke_pen(line_type: str = "inner") -> QPen:
    """Get pen for table stroke.

    Args:
        line_type: Type of line ('inner', 'outer', 'decorative')

    Returns:
        QPen for the stroke
    """
    if line_type == "inner":
        return QPen(QColor("#4ade80"), 1, Qt.PenStyle.DashLine)
    elif line_type == "outer":
        return QPen(QColor("#1e40af"), 3, Qt.PenStyle.SolidLine)
    else:  # decorative
        return QPen(QColor("#166534"), 1, Qt.PenStyle.DotLine)


def create_seat_highlight(width: int, height: int, seat_idx: int,
                         total_seats: int, color: QColor) -> QRadialGradient:
    """Create a highlight gradient for a specific seat.

    Args:
        width: Table width
        height: Table height
        seat_idx: Index of the seat
        total_seats: Total number of seats
        color: Base color for highlight

    Returns:
        Radial gradient for seat highlight
    """
    # Calculate seat position
    angle_step = (2 * math.pi) / total_seats
    angle = (math.pi / 2) + (seat_idx * angle_step)

    rx = width / 2 - 120
    ry = height / 2 - 100
    cx = width / 2 + rx * math.cos(angle)
    cy = height / 2 + ry * math.sin(angle)

    gradient = QRadialGradient(cx, cy, 60)
    gradient.setColorAt(0.0, QColor(color.red(), color.green(), color.blue(), 100))
    gradient.setColorAt(0.5, QColor(color.red(), color.green(), color.blue(), 50))
    gradient.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))

    return gradient


def create_pot_glow(pot_size: int, base_color: QColor) -> QColor:
    """Get glow color based on pot size.

    Args:
        pot_size: Current pot size
        base_color: Base color

    Returns:
        Glow color with alpha based on pot size
    """
    # Larger pots have stronger glow
    intensity = min(1.0, pot_size / 500)
    alpha = int(100 + intensity * 155)

    return QColor(base_color.red(), base_color.green(),
                  base_color.blue(), alpha)


class TableRenderer:
    """Advanced table renderer with multiple visual layers."""

    def __init__(self, width: int, height: int,
                 color_scheme: str = "classic_green",
                 wood_type: str = "dark_oak"):
        self.width = width
        self.height = height
        self.color_scheme = color_scheme
        self.wood_type = wood_type

        self._felt_gradient = None
        self._rim_gradient = None
        self._shadow_gradient = None
        self._lighting_highlight = None
        self._felt_texture = None

    def get_felt_gradient(self) -> QLinearGradient:
        """Get the felt gradient."""
        if self._felt_gradient is None:
            self._felt_gradient = create_realistic_table_felt(
                self.width, self.height, self.color_scheme)
        return self._felt_gradient

    def get_rim_gradient(self) -> QLinearGradient:
        """Get the rim gradient."""
        if self._rim_gradient is None:
            self._rim_gradient = create_rim_gradient(
                self.width, self.height, self.wood_type)
        return self._rim_gradient

    def get_shadow_gradient(self) -> QRadialGradient:
        """Get the shadow gradient."""
        if self._shadow_gradient is None:
            self._shadow_gradient = create_table_shadow(self.width, self.height)
        return self._shadow_gradient

    def get_lighting_highlight(self) -> QRadialGradient:
        """Get the lighting highlight."""
        if self._lighting_highlight is None:
            self._lighting_highlight = create_lighting_highlight(
                self.width, self.height)
        return self._lighting_highlight

    def get_felt_texture(self) -> QPainterPath:
        """Get the felt texture pattern."""
        if self._felt_texture is None:
            self._felt_texture = create_felt_texture_pattern(
                self.width, self.height)
        return self._felt_texture

    def invalidate_cache(self):
        """Invalidate cached gradients (call when size changes)."""
        self._felt_gradient = None
        self._rim_gradient = None
        self._shadow_gradient = None
        self._lighting_highlight = None
        self._felt_texture = None