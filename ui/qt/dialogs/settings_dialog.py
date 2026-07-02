"""Settings Dialog: configure game options and preferences."""
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                              QComboBox, QSpinBox, QCheckBox, QPushButton,
                              QGroupBox, QFormLayout)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from config.settings import load_settings, save_settings, get_default


class SettingsDialog(QDialog):
    """Dialog for configuring game settings."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(320)
        self.setFixedHeight(280)
        self._settings = load_settings()
        self._setup_ui()
        self._load_values()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # General settings
        general_group = QGroupBox("Game Settings")
        general_group.setStyleSheet("""
            QGroupBox { color: #ecf0f1; font-weight: bold; border: 1px solid #2c3e50;
                        border-radius: 4px; margin-top: 8px; padding-top: 12px; }
        """)
        form = QFormLayout(general_group)
        form.setSpacing(8)

        # Players
        self._players_combo = QComboBox()
        self._players_combo.addItems([str(i) for i in range(2, 10)])
        self._players_combo.setFixedWidth(100)
        self._players_combo.setStyleSheet(
            "QComboBox { background-color: #2c3e50; color: #ecf0f1; "
            "border: 1px solid #555; border-radius: 3px; padding: 4px; }"
        )
        form.addRow("Players:", self._players_combo)

        # Stack depth
        self._stack_combo = QComboBox()
        self._stack_combo.addItems(["100bb", "250bb", "400bb", "20bb"])
        self._stack_combo.setFixedWidth(100)
        self._stack_combo.setStyleSheet(
            "QComboBox { background-color: #2c3e50; color: #ecf0f1; "
            "border: 1px solid #555; border-radius: 3px; padding: 4px; }"
        )
        form.addRow("Stack Depth:", self._stack_combo)

        # Blinds
        blind_row = QHBoxLayout()
        blind_row.setSpacing(8)
        self._sb_spin = QSpinBox()
        self._sb_spin.setRange(1, 50)
        self._sb_spin.setSuffix(" $")
        self._sb_spin.setFixedWidth(80)
        self._sb_spin.setStyleSheet(
            "QSpinBox { background-color: #2c3e50; color: #ecf0f1; "
            "border: 1px solid #555; border-radius: 3px; padding: 4px; }"
        )
        blind_row.addWidget(self._sb_spin)

        blind_row.addWidget(QLabel("/"))

        self._bb_spin = QSpinBox()
        self._bb_spin.setRange(2, 100)
        self._bb_spin.setSuffix(" $")
        self._bb_spin.setFixedWidth(80)
        self._bb_spin.setStyleSheet(
            "QSpinBox { background-color: #2c3e50; color: #ecf0f1; "
            "border: 1px solid #555; border-radius: 3px; padding: 4px; }"
        )
        blind_row.addWidget(self._bb_spin)
        form.addRow("Blinds:", blind_row)

        layout.addWidget(general_group)

        # Training settings
        train_group = QGroupBox("Training")
        train_group.setStyleSheet("""
            QGroupBox { color: #ecf0f1; font-weight: bold; border: 1px solid #2c3e50;
                        border-radius: 4px; margin-top: 8px; padding-top: 12px; }
        """)
        train_layout = QVBoxLayout(train_group)
        train_layout.setSpacing(4)

        self._gto_hints_check = QCheckBox("Enable GTO Hints")
        self._gto_hints_check.setStyleSheet(
            "QCheckBox { color: #ecf0f1; spacing: 6px; }"
            "QCheckBox::indicator { width: 18px; height: 18px; }"
        )
        train_layout.addWidget(self._gto_hints_check)

        hint_label = QLabel("When enabled, GTO strategy suggestions are shown on your turn.")
        hint_label.setWordWrap(True)
        hint_label.setStyleSheet("color: #7f8c8d; font-size: 10px;")
        train_layout.addWidget(hint_label)

        layout.addWidget(train_group)

        layout.addStretch()

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        ok_btn = QPushButton("OK")
        ok_btn.setFixedWidth(80)
        ok_btn.setStyleSheet(self._ok_btn_style())
        ok_btn.clicked.connect(self._on_ok)
        ok_btn.setDefault(True)
        btn_row.addWidget(ok_btn)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedWidth(80)
        cancel_btn.setStyleSheet(self._cancel_btn_style())
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        layout.addLayout(btn_row)

    def _load_values(self):
        """Load current settings into the form."""
        self._players_combo.setCurrentText(str(self._settings.get("num_players", 6)))
        self._stack_combo.setCurrentText(f'{self._settings.get("stack_bb", 100)}bb')
        self._sb_spin.setValue(self._settings.get("sb_amount", 5))
        self._bb_spin.setValue(self._settings.get("bb_amount", 10))
        self._gto_hints_check.setChecked(self._settings.get("gto_hints_enabled", True))

    def _on_ok(self):
        """Save settings and close dialog."""
        # Validate inputs
        sb = self._sb_spin.value()
        bb = self._bb_spin.value()
        if bb <= sb:
            # Auto-correct
            self._bb_spin.setValue(sb * 2)
            bb = sb * 2

        # Update settings
        self._settings["num_players"] = int(self._players_combo.currentText())
        self._settings["stack_bb"] = int(self._stack_combo.currentText().replace("bb", ""))
        self._settings["sb_amount"] = sb
        self._settings["bb_amount"] = bb
        self._settings["gto_hints_enabled"] = self._gto_hints_check.isChecked()

        save_settings(self._settings)
        self.accept()

    def get_settings(self) -> dict:
        return dict(self._settings)

    @staticmethod
    def _ok_btn_style():
        return (
            "QPushButton { background-color: #2ecc71; color: white; border: none; "
            "border-radius: 4px; padding: 8px 16px; font-weight: bold; }"
            "QPushButton:hover { background-color: #27ae60; }"
            "QPushButton:pressed { background-color: #1e8449; }"
        )

    @staticmethod
    def _cancel_btn_style():
        return (
            "QPushButton { background-color: #2c3e50; color: #ecf0f1; border: none; "
            "border-radius: 4px; padding: 8px 16px; }"
            "QPushButton:hover { background-color: #34495e; }"
            "QPushButton:pressed { background-color: #1a1a2e; }"
        )
