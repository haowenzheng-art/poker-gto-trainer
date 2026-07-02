"""Card animations: deal, flip, and community card reveal animations."""
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QPointF, QPropertyAnimation, QParallelAnimationGroup, QSequentialAnimationGroup, pyqtProperty, QTimer, QEasingCurve
from PyQt6.QtGui import QPainter, QColor

from ui.qt.components.card_widget import CardWidget
from ui.qt.styles.theme import theme


class AnimatedCardWidget(CardWidget):
    """Enhanced card widget with full animation support."""

    def __init__(self, card_str: str | None = None, face_up: bool = True,
                 parent: QWidget | None = None):
        super().__init__(card_str, face_up, parent)
        self._animating = False
        self._opacity = 1.0

    @pyqtProperty(float)
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, value: float):
        self._opacity = value
        self.update()

    def paintEvent(self, event):
        """Paint with opacity support for fade animations."""
        if not self._card_str:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Apply opacity
        if self._opacity < 1.0:
            painter.setOpacity(self._opacity)

        # Use parent paint logic
        painter.translate(self.width() / 2, self.height() / 2)
        w = self.width()
        h = self.height()

        # Apply hover scale
        if abs(self._hover_scale - 1.0) > 0.01:
            painter.scale(self._hover_scale, self._hover_scale)

        # Apply flip scale
        if abs(self._flip_scale - 1.0) > 0.01:
            painter.scale(self._flip_scale, 1.0)

        painter.translate(-w / 2, -h / 2)

        # Draw card shadow
        self._draw_shadow(painter)

        if not self._face_up:
            self._paint_back(painter)
        else:
            self._paint_face(painter)

        painter.end()

    def fade_in(self, duration: int = 200, callback=None):
        """Fade card in from transparent."""
        anim = QPropertyAnimation(self, b"opacity")
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()

        if callback:
            anim.finished.connect(callback)

    def fade_out(self, duration: int = 200, callback=None):
        """Fade card out to transparent."""
        anim = QPropertyAnimation(self, b"opacity")
        anim.setDuration(duration)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        anim.start()

        if callback:
            anim.finished.connect(callback)


class CardAnimations:
    """Manages all card-related animations."""

    def __init__(self, table_surface: QWidget):
        self._table_surface = table_surface
        self._animations_enabled = True
        self._animation_duration = 400  # milliseconds

    def set_enabled(self, enabled: bool):
        """Enable or disable all animations."""
        self._animations_enabled = enabled

    def set_duration(self, duration: int):
        """Set animation duration (200-500ms recommended)."""
        self._animation_duration = max(200, min(500, duration))

    def deal_card(self, card_widget: CardWidget, target_seat: int,
                  deck_position: QPointF | None = None, callback=None):
        """Animate card being dealt from deck to player position."""
        if not self._animations_enabled:
            card_widget.show()
            if callback:
                callback()
            return

        seats = getattr(self._table_surface, '_seats', [])
        if target_seat >= len(seats):
            card_widget.show()
            if callback:
                callback()
            return

        target_seat_widget = seats[target_seat]
        target_pos = target_seat_widget.pos()

        # Determine which card slot (first or second)
        if hasattr(target_seat_widget, '_card1') and target_seat_widget._card1 == card_widget:
            target_x = target_pos.x() + 25
        elif hasattr(target_seat_widget, '_card2') and target_seat_widget._card2 == card_widget:
            target_x = target_pos.x() + 77
        else:
            target_x = target_pos.x()

        target_y = target_pos.y() + 140

        if deck_position:
            # Position animation
            from PyQt6.QtCore import QVariantAnimation

            def update_pos(value: QPointF):
                card_widget.move(int(value.x()), int(value.y()))

            pos_anim = QVariantAnimation(card_widget)
            pos_anim.setDuration(self._animation_duration)
            pos_anim.setStartValue(deck_position)
            pos_anim.setEndValue(QPointF(target_x, target_y))
            pos_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            pos_anim.valueChanged.connect(update_pos)

            # Scale animation
            scale_anim = QPropertyAnimation(card_widget, b"hover_scale")
            scale_anim.setDuration(self._animation_duration)
            scale_anim.setStartValue(0.3)
            scale_anim.setEndValue(1.0)
            scale_anim.setEasingCurve(QEasingCurve.Type.OutBack)

            # Fade animation
            card_widget._opacity = 0.8
            card_widget.update()

            fade_anim = QPropertyAnimation(card_widget, b"opacity")
            fade_anim.setDuration(self._animation_duration)
            fade_anim.setStartValue(0.5)
            fade_anim.setEndValue(1.0)
            fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

            # Run in parallel
            group = QParallelAnimationGroup()
            group.addAnimation(pos_anim)
            group.addAnimation(scale_anim)
            group.addAnimation(fade_anim)
            group.start()

            if callback:
                group.finished.connect(callback)
        else:
            # Just scale animation
            card_widget._hover_scale = 0.0
            card_widget.update()

            scale_anim = QPropertyAnimation(card_widget, b"hover_scale")
            scale_anim.setDuration(self._animation_duration)
            scale_anim.setStartValue(0.0)
            scale_anim.setEndValue(1.0)
            scale_anim.setEasingCurve(QEasingCurve.Type.OutBack)
            scale_anim.start()

            if callback:
                scale_anim.finished.connect(callback)

    def flip_card(self, card_widget: CardWidget, duration: int | None = None,
                  callback=None):
        """Animate card flip with 3D rotation."""
        if not self._animations_enabled:
            card_widget.face_up = not card_widget.face_up
            if callback:
                callback()
            return

        dur = duration if duration is not None else self._animation_duration
        card_widget.flip_card(duration=dur, callback=callback)

    def reveal_community_cards(self, card_widgets: list[CardWidget],
                              card_strings: list[str], callback=None):
        """Animate community cards being revealed one by one."""
        if not self._animations_enabled:
            for i, (card_widget, card_str) in enumerate(zip(card_widgets, card_strings)):
                card_widget.set_card(card_str, face_up=True)
            if callback:
                callback()
            return

        group = QSequentialAnimationGroup()

        for i, (card_widget, card_str) in enumerate(zip(card_widgets, card_strings)):
            # Set card first
            card_widget.set_card(card_str, face_up=False)

            # Delay between cards
            delay_anim = self._create_delay(i * 150)
            group.addAnimation(delay_anim)

            # Flip animation
            def create_flip(idx, cw):
                def on_delay_done():
                    cw.flip_card(duration=300)
                return on_delay_done

            QTimer.singleShot(i * 150, create_flip(i, card_widgets[i]))

        if callback:
            total_delay = len(card_strings) * 150 + 300
            QTimer.singleShot(total_delay, callback)

    def fold_cards(self, card_widgets: list[CardWidget], callback=None):
        """Animate cards folding (gray out and fade out)."""
        if not self._animations_enabled:
            for card_widget in card_widgets:
                card_widget.hide()
            if callback:
                callback()
            return

        group = QParallelAnimationGroup()

        for card_widget in card_widgets:
            # Fade out
            fade_anim = QPropertyAnimation(card_widget, b"opacity")
            fade_anim.setDuration(300)
            fade_anim.setStartValue(1.0)
            fade_anim.setEndValue(0.0)
            fade_anim.setEasingCurve(QEasingCurve.Type.InCubic)

            group.addAnimation(fade_anim)

        group.start()

        if callback:
            group.finished.connect(callback)

    def _create_delay(self, duration: int) -> QPropertyAnimation:
        """Create a delay animation."""
        anim = QPropertyAnimation(self._table_surface, b"")
        anim.setDuration(duration)
        return anim