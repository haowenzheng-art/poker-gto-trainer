"""Seat animations: current player highlight, fold effect, and win animation."""
from PyQt6.QtWidgets import QWidget, QLabel
from PyQt6.QtCore import Qt, QPointF, QPropertyAnimation, QSequentialAnimationGroup, pyqtProperty, QTimer, QEasingCurve
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QRadialGradient

from ui.qt.components.seat_widget import SeatWidget
from ui.qt.styles.theme import theme


class AnimatedSeatWidget(SeatWidget):
    """Enhanced seat widget with animation support."""

    def __init__(self, seat: int, parent: QWidget | None = None):
        super().__init__(seat, parent)
        self._glow_intensity = 0.0
        self._highlight_pulse = False

    @pyqtProperty(float)
    def glow_intensity(self) -> float:
        return self._glow_intensity

    @glow_intensity.setter
    def glow_intensity(self, value: float):
        self._glow_intensity = value
        self._badge.update()

    def set_highlight_pulse(self, pulse: bool):
        """Set whether the seat should pulse with highlight."""
        self._highlight_pulse = pulse

    def start_pulse_animation(self):
        """Start pulsing glow animation for current player."""
        if not self._highlight_pulse:
            return

        def pulse():
            if not self._highlight_pulse:
                return

            anim = QPropertyAnimation(self, b"glow_intensity")
            anim.setDuration(1000)
            anim.setStartValue(0.0)
            anim.setKeyValueAt(0.5, 1.0)
            anim.setEndValue(0.0)
            anim.setEasingCurve(QEasingCurve.Type.InOutSine)
            anim.finished.connect(pulse)
            anim.start()

        pulse()

    def stop_pulse_animation(self):
        """Stop pulsing glow animation."""
        self._highlight_pulse = False


class SeatAnimations:
    """Manages all seat-related animations."""

    def __init__(self, table_surface: QWidget):
        self._table_surface = table_surface
        self._animations_enabled = True
        self._animation_duration = 300  # milliseconds
        self._pulsing_seats: set[int] = set()

    def set_enabled(self, enabled: bool):
        """Enable or disable all animations."""
        self._animations_enabled = enabled

    def set_duration(self, duration: int):
        """Set animation duration (200-500ms recommended)."""
        self._animation_duration = max(200, min(500, duration))

    def highlight_current_player(self, seat: int, callback=None):
        """Highlight the current player with glowing border."""
        if not self._animations_enabled:
            if callback:
                callback()
            return

        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]

        # Clear previous pulsing seats
        for old_seat in self._pulsing_seats:
            if old_seat < len(seats) and old_seat != seat:
                seats[old_seat].set_current(False)

        self._pulsing_seats = {seat}
        seat_widget.set_current(True)

        if callback:
            QTimer.singleShot(self._animation_duration, callback)

    def clear_all_highlights(self, callback=None):
        """Clear all player highlights."""
        seats = getattr(self._table_surface, '_seats', [])
        for seat_widget in seats:
            seat_widget.set_current(False)

        self._pulsing_seats.clear()

        if callback:
            QTimer.singleShot(100, callback)

    def animate_fold(self, seat: int, callback=None):
        """Animate player folding (cards gray out and fade)."""
        if not self._animations_enabled:
            if callback:
                callback()
            return

        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]

        # Animate cards fading
        card1 = getattr(seat_widget, '_card1', None)
        card2 = getattr(seat_widget, '_card2', None)

        from PyQt6.QtCore import QParallelAnimationGroup
        group = QParallelAnimationGroup()

        if card1 and hasattr(card1, 'fade_out'):
            fade_anim = QPropertyAnimation(card1, b"opacity")
            fade_anim.setDuration(self._animation_duration)
            fade_anim.setStartValue(1.0)
            fade_anim.setEndValue(0.3)
            fade_anim.setEasingCurve(QEasingCurve.Type.InCubic)
            group.addAnimation(fade_anim)

        if card2 and hasattr(card2, 'fade_out'):
            fade_anim = QPropertyAnimation(card2, b"opacity")
            fade_anim.setDuration(self._animation_duration)
            fade_anim.setStartValue(1.0)
            fade_anim.setEndValue(0.3)
            fade_anim.setEasingCurve(QEasingCurve.Type.InCubic)
            group.addAnimation(fade_anim)

        if group.animationCount() > 0:
            group.start()

            def on_finished():
                seat_widget.set_folded(True)
                if callback:
                    callback()

            group.finished.connect(on_finished)
        else:
            seat_widget.set_folded(True)
            if callback:
                callback()

    def animate_win(self, seat: int, amount: int, callback=None):
        """Animate player winning (show trophy and amount)."""
        if not self._animations_enabled:
            if callback:
                callback()
            return

        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]
        seat_widget.show_win_animation(f"+${amount}")

        # Hide after 3 seconds
        if callback:
            QTimer.singleShot(3000, callback)

    def animate_action(self, seat: int, action_type: str, amount: int = 0,
                      callback=None):
        """Animate player action (show action text briefly)."""
        if not self._animations_enabled:
            if callback:
                callback()
            return

        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]

        if amount > 0:
            seat_widget.set_action(f"{action_type} ${amount}")
        else:
            seat_widget.set_action(action_type)

        # Hide action after 2 seconds
        if callback:
            QTimer.singleShot(2000, callback)

    def animate_stack_update(self, seat: int, old_stack: int, new_stack: int,
                            callback=None):
        """Animate stack amount change."""
        if not self._animations_enabled or old_stack == new_stack:
            if callback:
                callback()
            return

        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]

        if new_stack > old_stack:
            # Won chips - flash green
            original_color = seat_widget._stack_label.styleSheet()
            seat_widget._stack_label.setStyleSheet(original_color.replace(
                theme.colors.status_active,
                "#10b981"
            ))

            QTimer.singleShot(500, lambda: seat_widget._stack_label.setStyleSheet(original_color))
        elif new_stack < old_stack:
            # Lost chips - flash red briefly
            original_color = seat_widget._stack_label.styleSheet()
            seat_widget._stack_label.setStyleSheet(original_color.replace(
                theme.colors.status_active,
                "#ef4444"
            ))

            QTimer.singleShot(500, lambda: seat_widget._stack_label.setStyleSheet(original_color))

        if callback:
            QTimer.singleShot(500, callback)