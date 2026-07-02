"""Bot Decision Dialog: shows a summary of all bot decisions after a hand ends.

Displays a table of bot actions with expandable details per bot including
hand cards, GTO recommendations, actual decisions, and decision source.
"""
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
                              QTableWidgetItem, QHeaderView, QLabel, QPushButton,
                              QTextEdit, QGroupBox, QApplication)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

# Source display names and colors
SOURCE_LABELS = {
    "lookup": ("Lookup", "#2ecc71"),
    "closest": ("Closest", "#f39c12"),
    "fallback": ("Fallback", "#e74c3c"),
    "hero": ("Hero", "#3498db"),
    "cache": ("Cache", "#9b59b6"),
}

# Action display colors
ACTION_COLORS = {
    "fold": "#e74c3c",
    "check": "#95a5a6",
    "call": "#2ecc71",
    "raise": "#f39c12",
    "bet": "#f39c12",
    "all_in": "#9b59b6",
}


def _source_display(source: str) -> tuple[str, str]:
    for key, (label, color) in SOURCE_LABELS.items():
        if source and key in source.lower():
            return label, color
    return source or "Unknown", "#7f8c8d"


def _action_color(action: str) -> str:
    for key, color in ACTION_COLORS.items():
        if action.startswith(key):
            return color
    return "#3498db"


class BotDecisionDialog(QDialog):
    """Dialog showing bot decision details after a hand."""

    def __init__(self, hand_info: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bot Decisions — Hand Review")
        self.setMinimumSize(650, 450)
        self.resize(750, 550)
        self._hand_info = hand_info
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)

        # Header
        winner = self._hand_info.get("winner", "?")
        pot = self._hand_info.get("pot_size", 0)
        hero_change = self._hand_info.get("hero_stack_change", 0)
        header_text = f"Winner: {winner}  |  Pot: ${pot}  |  Your change: ${hero_change:+d}"
        header = QLabel(header_text)
        header.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        color = "#2ecc71" if hero_change >= 0 else "#e74c3c"
        header.setStyleSheet(f"color: {color};")
        layout.addWidget(header)

        # Summary table
        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(["Bot", "Hand", "Actions", "Source", "EV"])
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setAlternatingRowColors(True)
        self._table.setStyleSheet("""
            QTableWidget { background-color: #1a1a2e; color: #ecf0f1;
                           gridline-color: #2c3e50; border: 1px solid #2c3e50; }
            QTableWidget::item:alternate { background-color: #16213e; }
            QHeaderView::section { background-color: #2c3e50; color: #ecf0f1;
                                    padding: 4px; border: 1px solid #34495e; }
        """)
        layout.addWidget(self._table, stretch=1)

        # Detail panel (shown when a bot row is clicked)
        self._detail_group = QGroupBox("Decision Details")
        self._detail_group.setStyleSheet("""
            QGroupBox { color: #f1c40f; font-weight: bold; border: 1px solid #2c3e50;
                        border-radius: 4px; margin-top: 8px; padding-top: 16px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; }
        """)
        detail_layout = QVBoxLayout(self._detail_group)
        self._detail_text = QTextEdit()
        self._detail_text.setReadOnly(True)
        self._detail_text.setMaximumHeight(150)
        self._detail_text.setStyleSheet(
            "QTextEdit { background-color: #16213e; color: #ecf0f1; "
            "border: 1px solid #2c3e50; border-radius: 3px; }"
        )
        detail_layout.addWidget(self._detail_text)
        self._detail_group.setVisible(False)
        layout.addWidget(self._detail_group)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        copy_btn = QPushButton("Copy to Clipboard")
        copy_btn.setFixedWidth(140)
        copy_btn.setStyleSheet(self._btn_style())
        copy_btn.clicked.connect(self._copy_to_clipboard)
        btn_row.addWidget(copy_btn)

        close_btn = QPushButton("Close")
        close_btn.setFixedWidth(80)
        close_btn.setStyleSheet(self._btn_style())
        close_btn.clicked.connect(self.close)
        close_btn.setDefault(True)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        self._populate_table()
        self._table.cellClicked.connect(self._on_row_clicked)

    def _populate_table(self):
        decisions = self._hand_info.get("decisions", [])
        bot_cards = self._hand_info.get("bot_cards", {})

        # Group decisions by seat
        by_seat: dict[int, list[dict]] = {}
        for d in decisions:
            seat = d["seat"]
            by_seat.setdefault(seat, []).append(d)

        bot_rows = []
        for seat, decs in by_seat.items():
            if decs[0].get("is_human"):
                continue
            name = decs[0].get("name", f"Bot{seat}")
            hand = bot_cards.get(seat, decs[0].get("hand", "??"))
            actions_list = []
            sources = set()
            for d in decs:
                act = d["action"]
                amt = d["amount"]
                actions_list.append(f"{act}${amt}" if amt > 0 else act)
                sources.add(d.get("source", ""))
            actions = ", ".join(actions_list)
            src_label, src_color = _source_display("/".join(s for s in sources if s))
            bot_rows.append({
                "name": name, "hand": hand, "actions": actions,
                "source": src_label, "source_color": src_color,
                "seat": seat, "decisions": decs,
            })

        self._table.setRowCount(len(bot_rows))
        for row, bot in enumerate(bot_rows):
            # Bot name
            name_item = QTableWidgetItem(bot["name"])
            name_item.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            name_item.setForeground(QColor("#ecf0f1"))
            self._table.setItem(row, 0, name_item)

            # Hand
            hand = bot["hand"]
            hand_str = " ".join(hand) if isinstance(hand, (list, tuple)) else str(hand)
            hand_item = QTableWidgetItem(hand_str)
            hand_item.setFont(QFont("Consolas", 10))
            hand_item.setForeground(QColor("#f1c40f"))
            self._table.setItem(row, 1, hand_item)

            # Actions
            act_item = QTableWidgetItem(bot["actions"])
            act_item.setFont(QFont("Segoe UI", 9))
            first_action = bot["decisions"][0]["action"] if bot["decisions"] else ""
            act_item.setForeground(QColor(_action_color(first_action)))
            self._table.setItem(row, 2, act_item)

            # Source
            src_item = QTableWidgetItem(bot["source"])
            src_item.setFont(QFont("Segoe UI", 9))
            src_item.setForeground(QColor(bot["source_color"]))
            self._table.setItem(row, 3, src_item)

            # EV (placeholder)
            ev_item = QTableWidgetItem("—")
            ev_item.setFont(QFont("Segoe UI", 9))
            ev_item.setForeground(QColor("#7f8c8d"))
            self._table.setItem(row, 4, ev_item)

            # Store full data for detail view
            name_item.setData(Qt.ItemDataRole.UserRole, bot)

    def _on_row_clicked(self, row: int, _col: int):
        item = self._table.item(row, 0)
        if not item:
            return
        bot = item.data(Qt.ItemDataRole.UserRole)
        if not bot:
            return
        self._show_detail(bot)

    def _show_detail(self, bot: dict):
        self._detail_group.setVisible(True)
        lines = [f"<b>{bot['name']}</b>  |  Hand: <b>{' '.join(bot['hand']) if isinstance(bot['hand'], (list, tuple)) else bot['hand']}</b><hr>"]

        for i, d in enumerate(bot["decisions"]):
            street = d.get("street", "?")
            action = d.get("action", "?")
            amount = d.get("amount", 0)
            source = d.get("source", "?")
            src_label, src_color = _source_display(source)
            act_str = f"{action} ${amount}" if amount > 0 else action
            act_color = _action_color(action)
            lines.append(
                f"<b>{street}</b>: "
                f"<span style='color:{act_color}'>{act_str}</span> "
                f"<span style='color:#7f8c8d'>(pot: ${d.get('pot', 0)})</span> "
                f"— <span style='color:{src_color}'>{src_label}</span>"
            )

        self._detail_text.setHtml("<br>".join(lines))

    def _copy_to_clipboard(self):
        decisions = self._hand_info.get("decisions", [])
        lines = ["Bot\tHand\tStreet\tAction\tAmount\tSource\tPot"]
        for d in decisions:
            if d.get("is_human"):
                continue
            hand = d.get("hand", "??")
            lines.append(
                f"{d.get('name', '')}\t{hand}\t{d.get('street', '')}\t"
                f"{d.get('action', '')}\t{d.get('amount', 0)}\t"
                f"{d.get('source', '')}\t{d.get('pot', 0)}"
            )
        QApplication.clipboard().setText("\n".join(lines))

    @staticmethod
    def _btn_style():
        return (
            "QPushButton { background-color: #2c3e50; color: #ecf0f1; "
            "border: 1px solid #555; border-radius: 4px; padding: 6px 12px; }"
            "QPushButton:hover { background-color: #34495e; }"
        )
