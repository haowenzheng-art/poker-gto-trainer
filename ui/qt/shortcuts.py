"""Keyboard shortcuts: maps keys to poker actions.

F=Fold, C=Call/Check, R=Raise, A=All-In, 1-6=bet presets, H=GTO toggle.
"""
from PyQt6.QtCore import Qt, QObject
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QWidget


class ShortcutHandler(QObject):
    """Translates key presses into game actions via ActionButtons and GTOPanel."""

    KEY_MAP = {
        Qt.Key.Key_F: "fold",
        Qt.Key.Key_C: "check_call",
        Qt.Key.Key_R: "raise",
        Qt.Key.Key_A: "all_in",
        Qt.Key.Key_H: "gto_toggle",
        Qt.Key.Key_1: "preset_0",
        Qt.Key.Key_2: "preset_1",
        Qt.Key.Key_3: "preset_2",
        Qt.Key.Key_4: "preset_3",
        Qt.Key.Key_5: "preset_4",
        Qt.Key.Key_6: "preset_5",
        Qt.Key.Key_N: "next_hand",
    }

    def __init__(self, action_buttons, gto_panel, next_hand_fn, gto_toggle_fn=None,
                 parent: QObject | None = None):
        super().__init__(parent)
        self._action_buttons = action_buttons
        self._gto_panel = gto_panel
        self._next_hand_fn = next_hand_fn
        self._gto_toggle_fn = gto_toggle_fn

    def handle_key(self, key: Qt.Key) -> bool:
        """Process a key press. Returns True if the key was handled."""
        action = self.KEY_MAP.get(key)
        if not action:
            return False

        if action == "fold":
            self._action_buttons.action_fold()
        elif action == "check_call":
            self._action_buttons.action_check_call()
        elif action == "raise":
            self._action_buttons.action_raise()
        elif action == "all_in":
            self._action_buttons.action_all_in()
        elif action == "gto_toggle":
            if self._gto_toggle_fn:
                self._gto_toggle_fn()
            else:
                self._gto_panel.toggle_visibility()
        elif action.startswith("preset_"):
            idx = int(action.split("_")[1])
            self._action_buttons.action_bet_preset(idx)
        elif action == "next_hand":
            self._next_hand_fn()
        else:
            return False
        return True

    def install(self, widget: QWidget):
        """Install shortcut handling on a widget by overriding keyPressEvent."""
        original = widget.keyPressEvent

        handler = self

        def keyPressEvent(event: QKeyEvent):
            if not event.isAutoRepeat():
                if handler.handle_key(event.key()):
                    return
            original(event)

        widget.keyPressEvent = keyPressEvent
