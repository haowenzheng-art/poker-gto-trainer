"""Animation manager: central coordinator for all game animations.

Provides unified interface for:
- Card dealing and flipping
- Chip movements
- Player action highlights
- Fold and win effects
"""
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import QPointF, QTimer

from .card_animations import CardAnimations, AnimatedCardWidget
from .chip_animations import ChipAnimations, AnimatedChipStackWidget
from .seat_animations import SeatAnimations, AnimatedSeatWidget


class AnimationManager:
    """Central animation manager for the poker table.

    Coordinates all animations across cards, chips, and seats.
    Provides unified configuration and control.
    """

    def __init__(self, table_surface: QWidget):
        """Initialize animation manager with table surface.

        Args:
            table_surface: The TableSurface widget containing all game elements
        """
        self._table_surface = table_surface
        self._enabled = False  # deal animations broken (cards stuck at 30% size)
        self._duration = 350  # milliseconds (200-500 recommended)

        # Initialize sub-managers
        self._card_animations = CardAnimations(table_surface)
        self._chip_animations = ChipAnimations(table_surface)
        self._seat_animations = SeatAnimations(table_surface)

        # Track deck position for dealing animations
        self._deck_position = None

    # ===== Configuration =====

    def set_enabled(self, enabled: bool):
        """Enable or disable all animations.

        Args:
            enabled: True to enable animations, False to disable
        """
        self._enabled = enabled
        self._card_animations.set_enabled(enabled)
        self._chip_animations.set_enabled(enabled)
        self._seat_animations.set_enabled(enabled)

    def set_duration(self, duration: int):
        """Set animation duration for all animations.

        Args:
            duration: Duration in milliseconds (200-500 recommended)
        """
        self._duration = max(200, min(500, duration))
        self._card_animations.set_duration(self._duration)
        self._chip_animations.set_duration(self._duration)
        self._seat_animations.set_duration(self._duration)

    def set_deck_position(self, position: QPointF):
        """Set the deck position for dealing animations.

        Args:
            position: QPointF representing deck center position
        """
        self._deck_position = position

    def update_pot_center(self, center: QPointF):
        """Update pot center position for chip movements.

        Args:
            center: QPointF representing pot center position
        """
        self._chip_animations.update_pot_center(center)

    # ===== Card Animations =====

    def deal_card(self, seat: int, card_index: int, card_str: str,
                  callback=None):
        """Animate card being dealt to a player.

        Args:
            seat: Player seat number (0-indexed)
            card_index: 0 for first card, 1 for second card
            card_str: Card string (e.g., "As", "Kh")
            callback: Optional callback when animation completes
        """
        if not self._enabled:
            self._deal_card_immediate(seat, card_index, card_str, callback)
            return

        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            return

        seat_widget = seats[seat]

        # Get target card widget
        card_widget = seat_widget._card1 if card_index == 0 else seat_widget._card2

        # Set card face down initially
        card_widget.set_card(card_str, face_up=False)

        # Animate dealing
        self._card_animations.deal_card(
            card_widget, seat, self._deck_position, callback
        )

    def _deal_card_immediate(self, seat: int, card_index: int, card_str: str,
                            callback=None):
        """Deal card without animation."""
        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]
        card_widget = seat_widget._card1 if card_index == 0 else seat_widget._card2
        card_widget.set_card(card_str, face_up=False)

        if callback:
            QTimer.singleShot(50, callback)

    def flip_card(self, seat: int, card_index: int, callback=None):
        """Flip a card to reveal it.

        Args:
            seat: Player seat number
            card_index: 0 for first card, 1 for second card
            callback: Optional callback when animation completes
        """
        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]
        card_widget = seat_widget._card1 if card_index == 0 else seat_widget._card2

        self._card_animations.flip_card(card_widget, callback=callback)

    def reveal_community_cards(self, card_strings: list[str], callback=None):
        """Reveal community cards (flop, turn, river) with animations.

        Args:
            card_strings: List of card strings to reveal
            callback: Optional callback when all animations complete
        """
        board = getattr(self._table_surface, '_board', None)
        if not board:
            if callback:
                callback()
            return

        card_widgets = board._cards
        self._card_animations.reveal_community_cards(
            card_widgets, card_strings, callback
        )

    def fold_cards(self, seat: int, callback=None):
        """Animate player folding - cards gray out and fade.

        Args:
            seat: Player seat number
            callback: Optional callback when animation completes
        """
        if not self._enabled:
            self._fold_cards_immediate(seat, callback)
            return

        self._seat_animations.animate_fold(seat, callback)

    def _fold_cards_immediate(self, seat: int, callback=None):
        """Fold cards without animation."""
        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]
        seat_widget.set_folded(True)

        if callback:
            QTimer.singleShot(50, callback)

    # ===== Chip Animations =====

    def show_bet_chips(self, seat: int, amount: int, action_type: str,
                      callback=None):
        """Show chips being bet by a player.

        Args:
            seat: Player seat number
            amount: Amount bet
            action_type: Type of action ("bet", "raise", "call", "all-in")
            callback: Optional callback when animation completes
        """
        if not self._enabled:
            self._show_bet_chips_immediate(seat, amount, action_type, callback)
            return

        chip_widgets = getattr(self._table_surface, '_chip_widgets', {})
        if seat not in chip_widgets:
            if callback:
                callback()
            return

        chip_widget = chip_widgets[seat]
        chip_widget.set_amount(amount)
        chip_widget.show()

        self._chip_animations.show_bet_chips(chip_widget, amount, callback)

    def _show_bet_chips_immediate(self, seat: int, amount: int, action_type: str,
                                  callback=None):
        """Show bet chips without animation."""
        seats = getattr(self._table_surface, '_seats', [])
        if seat >= len(seats):
            if callback:
                callback()
            return

        seat_widget = seats[seat]
        seat_widget.show_chips(amount, action_type)

        if callback:
            QTimer.singleShot(50, callback)

    def move_chips_to_pot(self, callback=None):
        """Animate chips moving from all seats to the pot.

        Args:
            callback: Optional callback when animation completes
        """
        if not self._enabled:
            self._move_chips_to_pot_immediate(callback)
            return

        chip_widgets = list(getattr(self._table_surface, '_chip_widgets', {}).values())

        # Also clear chips from seat labels
        seats = getattr(self._table_surface, '_seats', [])
        for seat_widget in seats:
            seat_widget.clear_chips()

        self._chip_animations.move_chips_to_pot(chip_widgets, callback=callback)

    def _move_chips_to_pot_immediate(self, callback=None):
        """Move chips to pot without animation."""
        seats = getattr(self._table_surface, '_seats', [])
        for seat_widget in seats:
            seat_widget.clear_chips()

        chip_widgets = getattr(self._table_surface, '_chip_widgets', {})
        for chip_widget in chip_widgets.values():
            chip_widget.hide()

        if callback:
            QTimer.singleShot(50, callback)

    def collect_chips_by_winner(self, winner_seat: int, amount: int,
                               callback=None):
        """Animate chips being collected by the winner.

        Args:
            winner_seat: Seat number of the winner
            amount: Amount collected
            callback: Optional callback when animation completes
        """
        if not self._enabled:
            self._collect_chips_immediate(winner_seat, amount, callback)
            return

        chip_widgets = getattr(self._table_surface, '_chip_widgets', {})
        self._chip_animations.collect_chips_by_winner(
            winner_seat, chip_widgets, amount, callback
        )

    def _collect_chips_immediate(self, winner_seat: int, amount: int,
                                callback=None):
        """Collect chips without animation."""
        seats = getattr(self._table_surface, '_seats', [])
        if winner_seat < len(seats):
            seats[winner_seat].show_win_animation(f"+${amount}")

        chip_widgets = getattr(self._table_surface, '_chip_widgets', {})
        for chip_widget in chip_widgets.values():
            chip_widget.hide()

        if callback:
            QTimer.singleShot(50, callback)

    # ===== Seat Animations =====

    def highlight_current_player(self, seat: int, callback=None):
        """Highlight the current player with glowing border.

        Args:
            seat: Seat number of current player
            callback: Optional callback when animation completes
        """
        self._seat_animations.highlight_current_player(seat, callback)

    def clear_all_highlights(self, callback=None):
        """Clear all player highlights.

        Args:
            callback: Optional callback when operation completes
        """
        self._seat_animations.clear_all_highlights(callback)

    def animate_win(self, seat: int, amount: int, callback=None):
        """Animate player winning with trophy display.

        Args:
            seat: Seat number of winner
            amount: Amount won
            callback: Optional callback when animation completes
        """
        self._seat_animations.animate_win(seat, amount, callback)

    def animate_action(self, seat: int, action_type: str, amount: int = 0,
                      callback=None):
        """Animate player action display.

        Args:
            seat: Seat number of acting player
            action_type: Type of action
            amount: Amount (if applicable)
            callback: Optional callback when animation completes
        """
        self._seat_animations.animate_action(seat, action_type, amount, callback)

    def animate_stack_update(self, seat: int, old_stack: int, new_stack: int,
                            callback=None):
        """Animate stack amount change.

        Args:
            seat: Seat number of player
            old_stack: Previous stack amount
            new_stack: New stack amount
            callback: Optional callback when animation completes
        """
        self._seat_animations.animate_stack_update(
            seat, old_stack, new_stack, callback
        )

    # ===== Utility =====

    @property
    def enabled(self) -> bool:
        """Whether animations are enabled."""
        return self._enabled

    @property
    def duration(self) -> int:
        """Current animation duration in milliseconds."""
        return self._duration

    def pause(self):
        """Pause all animations."""
        self._enabled = False

    def resume(self):
        """Resume animations."""
        self._enabled = True