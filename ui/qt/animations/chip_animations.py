"""Chip animations: bet, move to pot, and collect animations."""
from PyQt6.QtWidgets import QWidget, QLabel
from PyQt6.QtCore import Qt, QPointF, QPropertyAnimation, QParallelAnimationGroup, pyqtProperty, QTimer, QEasingCurve
from PyQt6.QtGui import QPainter, QColor, QFont

from ui.qt.components.chip_widget import ChipStackWidget
from ui.qt.styles.theme import theme


class AnimatedChipStackWidget(ChipStackWidget):
    """Enhanced chip stack widget with animation support."""

    def __init__(self, seat: int, parent: QWidget | None = None):
        super().__init__(seat, parent)
        self._opacity = 1.0
        self._scale = 1.0

    @pyqtProperty(float)
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, value: float):
        self._opacity = value
        self.update()

    @pyqtProperty(float)
    def scale(self) -> float:
        return self._scale

    @scale.setter
    def scale(self, value: float):
        self._scale = value
        self.update()

    def paintEvent(self, event):
        """Paint with opacity and scale support."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Apply transformations
        if self._scale != 1.0 or self._opacity < 1.0:
            cx, cy = self.width() / 2, self.height() / 2
            painter.translate(cx, cy)
            if self._scale != 1.0:
                painter.scale(self._scale, self._scale)
            if self._opacity < 1.0:
                painter.setOpacity(self._opacity)
            painter.translate(-cx, -cy)

        # Use parent paint logic
        super().paintEvent(event)

    def pop_in(self, duration: int = 200, callback=None):
        """Pop in animation when chips are bet."""
        anim = QPropertyAnimation(self, b"scale")
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutBack)
        anim.start()

        if callback:
            anim.finished.connect(callback)

    def fade_out(self, duration: int = 200, callback=None):
        """Fade out animation when chips move to pot."""
        anim = QPropertyAnimation(self, b"opacity")
        anim.setDuration(duration)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        anim.start()

        if callback:
            anim.finished.connect(callback)

    def collect(self, duration: int = 400, callback=None):
        """Collect animation (shrink to center)."""
        group = QParallelAnimationGroup()

        # Scale down
        scale_anim = QPropertyAnimation(self, b"scale")
        scale_anim.setDuration(duration)
        scale_anim.setStartValue(1.0)
        scale_anim.setEndValue(0.0)
        scale_anim.setEasingCurve(QEasingCurve.Type.InCubic)

        # Fade out
        fade_anim = QPropertyAnimation(self, b"opacity")
        fade_anim.setDuration(duration)
        fade_anim.setStartValue(1.0)
        fade_anim.setEndValue(0.0)
        fade_anim.setEasingCurve(QEasingCurve.Type.InCubic)

        group.addAnimation(scale_anim)
        group.addAnimation(fade_anim)
        group.start()

        if callback:
            group.finished.connect(callback)


class ChipAnimations:
    """Manages all chip-related animations."""

    def __init__(self, table_surface: QWidget):
        self._table_surface = table_surface
        self._animations_enabled = True
        self._animation_duration = 300  # milliseconds
        self._pot_center = QPointF(0, 0)

    def set_enabled(self, enabled: bool):
        """Enable or disable all animations."""
        self._animations_enabled = enabled

    def set_duration(self, duration: int):
        """Set animation duration (200-500ms recommended)."""
        self._animation_duration = max(200, min(500, duration))

    def update_pot_center(self, center: QPointF):
        """Update the center position of the pot."""
        self._pot_center = center

    def show_bet_chips(self, chip_widget: ChipStackWidget, amount: int,
                      callback=None):
        """Animate chips appearing when player bets."""
        if not self._animations_enabled:
            chip_widget.set_amount(amount)
            chip_widget.show()
            if callback:
                callback()
            return

        chip_widget.set_amount(amount)
        chip_widget._scale = 0.0
        chip_widget.update()
        chip_widget.show()

        chip_widget.pop_in(duration=self._animation_duration, callback=callback)

    def move_chips_to_pot(self, chip_widgets: list[ChipStackWidget],
                         pot_widget: QLabel | None = None, callback=None):
        """Animate chips moving from player positions to pot."""
        if not self._animations_enabled:
            for chip_widget in chip_widgets:
                chip_widget.hide()
            if callback:
                callback()
            return

        group = QParallelAnimationGroup()

        for chip_widget in chip_widgets:
            # Move animation
            if isinstance(chip_widget, AnimatedChipStackWidget):
                chip_widget.collect(duration=self._animation_duration)
            else:
                chip_widget.hide()

        group.start()

        if callback:
            group.finished.connect(callback)

    def collect_chips_by_winner(self, winner_seat: int, chip_widgets: dict[int, ChipStackWidget],
                              amount: int, callback=None):
        """Animate chips being collected by the winner."""
        if not self._animations_enabled:
            for chip_widget in chip_widgets.values():
                chip_widget.hide()
            if callback:
                callback()
            return

        # Get winner position
        seats = getattr(self._table_surface, '_seats', [])
        if winner_seat >= len(seats):
            if callback:
                callback()
            return

        winner_pos = seats[winner_seat].pos()

        group = QParallelAnimationGroup()

        for seat, chip_widget in chip_widgets.items():
            if isinstance(chip_widget, AnimatedChipStackWidget):
                # Animate chips moving toward winner
                chip_widget.collect(duration=self._animation_duration)

        group.start()

        if callback:
            group.finished.connect(callback)

    def animate_pot_increase(self, pot_widget: QLabel, from_amount: int,
                            to_amount: int, callback=None):
        """Animate pot amount counting up."""
        if not self._animations_enabled or from_amount >= to_amount:
            pot_widget.setText(f"Pot: ${to_amount}")
            if callback:
                callback()
            return

        steps = min(15, to_amount - from_amount)
        if steps <= 1:
            pot_widget.setText(f"Pot: ${to_amount}")
            if callback:
                callback()
            return

        delay = self._animation_duration // steps
        step_size = (to_amount - from_amount) / steps

        for i in range(steps):
            current_amount = int(from_amount + step_size * (i + 1))
            final_amount = to_amount if i == steps - 1 else current_amount

            def update():
                pot_widget.setText(f"Pot: ${final_amount}")

            QTimer.singleShot((i + 1) * delay, update)

        if callback:
            total_time = self._animation_duration + 50
            QTimer.singleShot(total_time, callback)