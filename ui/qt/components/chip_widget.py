"""Chip widget: displays realistic poker chips with 3D effect and stacking.

Redesigned with:
- Realistic 3D chip design with gradients
- Color-coded denominations
- Staggered stacking for realism
- Edge details and highlights
- Smooth movement animations
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout
from PyQt6.QtCore import Qt, QSize, QPointF, QPropertyAnimation
from PyQt6.QtGui import (QPainter, QColor, QPen, QFont, QLinearGradient,
                         QRadialGradient, QBrush, QPainterPath)

from ui.qt.styles.theme import theme

# Chip dimensions and spacing
CHIP_W = 36
CHIP_H = 36
CHIP_THICKNESS = 4
CHIP_GAP = 2
STACK_OFFSET = 12


class Denomination:
    """Poker chip denominations with colors."""

    def __init__(self, value: int, name: str, primary_color: str,
                 secondary_color: str, edge_color: str):
        self.value = value
        self.name = name
        self.primary_color = primary_color
        self.secondary_color = secondary_color
        self.edge_color = edge_color


# Standard chip denominations
DENOMINATIONS = [
    # $5 chip - Green
    Denomination(
        value=5,
        name="$5",
        primary_color="#10b981",
        secondary_color="#059669",
        edge_color="#047857",
    ),
    # $10 chip - Blue
    Denomination(
        value=10,
        name="$10",
        primary_color="#3b82f6",
        secondary_color="#2563eb",
        edge_color="#1d4ed8",
    ),
    # $25 chip - Red
    Denomination(
        value=25,
        name="$25",
        primary_color="#ef4444",
        secondary_color="#dc2626",
        edge_color="#b91c1c",
    ),
    # $100 chip - Gold
    Denomination(
        value=100,
        name="$100",
        primary_color="#fbbf24",
        secondary_color="#f59e0b",
        edge_color="#d97706",
    ),
    # $500 chip - Purple
    Denomination(
        value=500,
        name="$500",
        primary_color="#8b5cf6",
        secondary_color="#7c3aed",
        edge_color="#6d28d9",
    ),
]


class ChipWidget(QWidget):
    """A single poker chip with 3D design."""

    def __init__(self, value: int, parent: QWidget | None = None):
        super().__init__(parent)
        self._value = value
        self._denom = self._get_denomination(value)
        self._rotation = 0.0
        self.setFixedSize(CHIP_W, CHIP_H)
        self.setMouseTracking(True)

    @property
    def value(self) -> int:
        return self._value

    def _get_denomination(self, value: int) -> Denomination:
        """Get denomination configuration for a value."""
        for denom in DENOMINATIONS:
            if denom.value == value:
                return denom
        # Default to $5
        return DENOMINATIONS[0]

    def paintEvent(self, event):
        """Paint realistic 3D chip."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx, cy = w / 2, h / 2

        # 1. Draw shadow
        self._draw_shadow(painter)

        # 2. Draw chip body (3D cylinder effect)
        self._draw_chip_body(painter, cx, cy)

        # 3. Draw edge details
        self._draw_edge_details(painter, cx, cy)

        # 4. Draw denomination (side view)
        self._draw_denomination(painter, cx, cy)

        # 5. Draw top surface highlights
        self._draw_top_highlights(painter, cx, cy)

        painter.end()

    def _draw_shadow(self, painter: QPainter):
        """Draw chip shadow for 3D effect."""
        ox, oy, blur, color = theme.shadow.md
        shadow_color = QColor(color)

        # Draw multiple layers for soft shadow
        for i in range(3):
            offset = (2 - i) * 2
            alpha = int(255 / (i + 1) * 0.12)
            shadow_color.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(shadow_color)
            painter.drawEllipse(offset, offset, CHIP_W - offset*2, CHIP_H - offset*2)

    def _draw_chip_body(self, painter: QPainter, cx: float, cy: float):
        """Draw main chip body with gradient."""
        # Create radial gradient for 3D effect
        gradient = QRadialGradient(cx - 8, cy - 8, CHIP_W)
        gradient.setColorAt(0.0, QColor(self._denom.primary_color).lighter(130))
        gradient.setColorAt(0.2, QColor(self._denom.primary_color).lighter(110))
        gradient.setColorAt(0.5, QColor(self._denom.primary_color))
        gradient.setColorAt(0.8, QColor(self._denom.secondary_color))
        gradient.setColorAt(1.0, QColor(self._denom.secondary_color).darker(110))

        # Draw chip circle
        painter.setPen(QPen(QColor(self._denom.edge_color), 2))
        painter.setBrush(QBrush(gradient))
        painter.drawEllipse(2, 2, CHIP_W - 4, CHIP_H - 4)

    def _draw_edge_details(self, painter: QPainter, cx: float, cy: float):
        """Draw edge pattern (pips/dots) around chip."""
        pips = 8
        radius = CHIP_W / 2 - 6

        painter.setPen(QPen(QColor(self._denom.secondary_color).lighter(130), 1))

        for i in range(pips):
            angle = (2 * 3.14159 * i) / pips
            x = cx + radius * angle - 1
            y = cy + radius * angle - 1
            painter.drawPoint(int(x), int(y))

    def _draw_denomination(self, painter: QPainter, cx: float, cy: float):
        """Draw denomination text on chip."""
        # Only show for larger chips
        if self._value < 25:
            return

        painter.setPen(QColor(self._denom.secondary_color).lighter(140))

        # Draw "$" above value
        dollar_font = QFont("Inter", 8, QFont.Weight.Bold)
        painter.setFont(dollar_font)
        painter.drawText(int(cx - 10), int(cy - 8), 20, 12,
                        Qt.AlignmentFlag.AlignLeft, "$")

        # Draw value
        value_font = QFont("Inter", 9, QFont.Weight.Bold)
        painter.setFont(value_font)
        value_text = str(self._value)
        painter.drawText(int(cx - 8), int(cy + 2), 16, 12,
                        Qt.AlignmentFlag.AlignLeft, value_text)

    def _draw_top_highlights(self, painter: QPainter, cx: float, cy: float):
        """Draw specular highlights on top of chip."""
        highlight_color = QColor(255, 255, 255, 40)  # Semi-transparent white

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(highlight_color)

        # Top-left highlight
        painter.drawEllipse(cx - 10, cy - 10, 8, 6)

        # Small center highlight
        painter.drawEllipse(cx - 3, cy - 3, 3, 2)

    def sizeHint(self) -> QSize:
        return QSize(CHIP_W, CHIP_H)


class ChipStackWidget(QWidget):
    """A realistic stack of poker chips.

    Features:
    - Staggered stacking for 3D effect
    - Automatic denomination breakdown
    - Limit on displayed chips
    - Smooth animations
    """

    def __init__(self, seat: int = 0, parent: QWidget | None = None):
        super().__init__(parent)
        self._seat = seat
        self._chips: list[ChipWidget] = []
        self._total_amount = 0
        self._target_x = 0
        self._target_y = 0
        self._current_x = 0
        self._current_y = 0

        # Set base size (will expand as chips are added)
        self.setFixedSize(150, CHIP_H + 20)

    @property
    def seat(self) -> int:
        return self._seat

    def set_amount(self, amount: int):
        """Display chips for the given amount."""
        # Clear existing chips
        self._clear_chips()

        self._total_amount = amount

        if amount == 0:
            self.hide()
            return

        # Calculate optimal chip breakdown
        chips_needed = self._calculate_chip_breakdown(amount)

        # Create chip widgets with stacking
        self._create_chip_stack(chips_needed)

        # Adjust widget size
        self._adjust_size()

        self.show()

    def _calculate_chip_breakdown(self, amount: int) -> list[tuple[int, int]]:
        """Calculate the best chip breakdown for an amount.

        Returns: list of (value, count) tuples
        """
        breakdown = []
        remaining = amount

        # Greedy algorithm: use largest chips first
        for denom in reversed(DENOMINATIONS):
            if remaining >= denom.value:
                count = remaining // denom.value
                if count > 0:
                    breakdown.append((denom.value, count))
                    remaining -= count * denom.value

        # Use $5 chips for remainder
        if remaining > 0:
            breakdown.append((5, (remaining + 4) // 5))

        return breakdown

    def _create_chip_stack(self, breakdown: list[tuple[int, int]]):
        """Create chip widgets with staggered stacking."""
        base_x, base_y = 20, 10
        row_y = base_y
        row_offset = 0

        # Track positions to stagger chips
        positions_used = set()

        for value, count in breakdown:
            denom = self._get_denom_obj(value)

            # Determine stack height for this denomination
            stack_height = min(count, 4)  # Max 4 chips per stack
            num_stacks = max(1, (count + 3) // 4)

            for stack_idx in range(num_stacks):
                stack_x = base_x + row_offset

                # Stack chips
                for chip_idx in range(stack_height):
                    chip = ChipWidget(value, self)
                    chip_y = row_y - chip_idx * CHIP_THICKNESS

                    # Stagger position slightly for realism
                    stagger_x = (stack_idx % 2) * 2
                    stagger_y = (chip_idx % 2) * 1

                    chip.move(int(stack_x + stagger_x), int(chip_y + stagger_y))
                    chip.show()
                    self._chips.append(chip)

                row_offset += CHIP_W + CHIP_GAP
                if row_offset > 120:
                    row_offset = 0
                    row_y += CHIP_H + 10

    def _get_denom_obj(self, value: int) -> Denomination:
        """Get denomination object for a value."""
        for denom in DENOMINATIONS:
            if denom.value == value:
                return denom
        return DENOMINATIONS[0]

    def _adjust_size(self):
        """Adjust widget size based on chip stack."""
        if not self._chips:
            self.setFixedSize(150, CHIP_H + 20)
            return

        # Find bounding box of all chips
        min_x = min(chip.x() for chip in self._chips)
        max_x = max(chip.x() + CHIP_W for chip in self._chips)
        min_y = min(chip.y() for chip in self._chips)
        max_y = max(chip.y() + CHIP_H for chip in self._chips)

        width = max_x - min_x + 10
        height = max_y - min_y + 10

        self.setFixedSize(int(width), int(height))

    def _clear_chips(self):
        """Remove all chip widgets."""
        for chip in self._chips:
            chip.setParent(None)
            chip.deleteLater()
        self._chips.clear()

    def animate_to(self, target_x: int, target_y: int, duration: int = 400,
                  callback=None):
        """Animate widget moving to target position."""
        # Create property animation
        from PyQt6.QtCore import pyqtProperty

        class PosWrapper(QWidget):
            def __init__(self, target):
                super().__init__(target.parent())
                self._target = target
                self._value = 0.0

            @pyqtProperty(float)
            def value(self):
                return self._value

            @value.setter
            def value(self, val):
                self._value = val
                self._target.move(
                    int(self._current_x + (self._target_x - self._current_x) * val),
                    int(self._current_y + (self._target_y - self._current_y) * val)
                )

        wrapper = PosWrapper(self)

        anim = QPropertyAnimation(wrapper, b"value")
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()

        if callback:
            anim.finished.connect(callback)

    def show_win_effect(self):
        """Show celebration effect for winning pot."""
        # Scale animation
        from PyQt6.QtCore import pyqtProperty

        class ScaleWrapper(QWidget):
            def __init__(self, target):
                super().__init__(target.parent())
                self._target = target
                self._scale = 1.0

            @pyqtProperty(float)
            def scale(self):
                return self._scale

            @scale.setter
            def scale(self, val):
                self._scale = val
                # Apply scale via stylesheet
                from PyQt6.QtGui import QTransform
                transform = QTransform()
                transform.scale(val, val)
                # Note: This is a simplified approach

        # Flash effect using color
        for chip in self._chips:
            # Temporarily make chip glow gold
            orig_color = chip.palette().color(chip.backgroundRole())
            from PyQt6.QtWidgets import QApplication
            app = QApplication.instance()
            if app:
                palette = app.palette()
                palette.setColor(chip.backgroundRole(), QColor(theme.colors.chip_100))
                chip.setPalette(palette)

        # Reset after 1 second
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(1000, lambda: self._reset_chip_colors())

    def _reset_chip_colors(self):
        """Reset chip colors to original."""
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            palette = app.palette()
            for chip in self._chips:
                chip.setPalette(palette)


def create_floating_chip(value: int, parent: QWidget | None = None) -> ChipWidget:
    """Create a floating chip widget for animations.

    Args:
        value: Chip denomination value
        parent: Parent widget

    Returns:
        ChipWidget configured for floating animation
    """
    chip = ChipWidget(value, parent)
    return chip
