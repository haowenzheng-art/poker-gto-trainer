"""Hand History Dialog: display and analyze recent hands.

Shows the last 100 hands with complete decision process, including
player actions, GTO strategy comparisons, and results.
"""
import json
import csv
from datetime import datetime
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
                              QTableWidgetItem, QPushButton, QLabel,
                              QSplitter, QScrollArea, QFrame, QHeaderView,
                              QAbstractItemView, QWidget, QLineEdit, QComboBox,
                              QCheckBox, QDateEdit, QGroupBox, QFileDialog,
                              QMessageBox, QMenu)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont, QColor, QAction


class HandHistoryDialog(QDialog):
    """Dialog for viewing and analyzing hand history."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Hand History")
        self.setMinimumSize(1100, 750)
        self._hands_cache = []
        self._setup_ui()
        self._load_hands()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header = QFrame()
        header.setStyleSheet("""
            QFrame { background-color: #2c3e50; border-bottom: 1px solid #34495e; }
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 12, 16, 12)

        title = QLabel("Hand History")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #ecf0f1;")
        header_layout.addWidget(title)

        header_layout.addStretch()

        refresh_btn = QPushButton("Refresh")
        refresh_btn.setFixedWidth(80)
        refresh_btn.setStyleSheet(self._btn_style())
        refresh_btn.clicked.connect(self._load_hands)
        header_layout.addWidget(refresh_btn)

        export_btn = QPushButton("Export")
        export_btn.setFixedWidth(80)
        export_btn.setStyleSheet(self._btn_style())
        export_btn.clicked.connect(self._export_menu)
        header_layout.addWidget(export_btn)

        close_btn = QPushButton("Close")
        close_btn.setFixedWidth(80)
        close_btn.setStyleSheet(self._close_btn_style())
        close_btn.clicked.connect(self.accept)
        header_layout.addWidget(close_btn)

        layout.addWidget(header)

        # Filter bar
        filter_frame = QFrame()
        filter_frame.setStyleSheet("QFrame { background-color: #1a1a2e; border-bottom: 1px solid #2c3e50; }")
        filter_layout = QHBoxLayout(filter_frame)
        filter_layout.setContentsMargins(12, 8, 12, 8)
        filter_layout.setSpacing(10)

        # Date filter
        date_label = QLabel("Date:")
        date_label.setStyleSheet("color: #bdc3c7; font-size: 11px;")
        filter_layout.addWidget(date_label)

        self._date_from = QDateEdit()
        self._date_from.setCalendarPopup(True)
        self._date_from.setDate(QDate.currentDate().addDays(-30))
        self._date_from.setStyleSheet(self._date_edit_style())
        filter_layout.addWidget(self._date_from)

        self._date_to = QDateEdit()
        self._date_to.setCalendarPopup(True)
        self._date_to.setDate(QDate.currentDate())
        self._date_to.setStyleSheet(self._date_edit_style())
        filter_layout.addWidget(self._date_to)

        # Result filter
        result_label = QLabel("Result:")
        result_label.setStyleSheet("color: #bdc3c7; font-size: 11px;")
        filter_layout.addWidget(result_label)

        self._result_filter = QComboBox()
        self._result_filter.addItems(["All", "Win", "Loss", "Break Even"])
        self._result_filter.setFixedWidth(100)
        self._result_filter.setStyleSheet(self._combo_style())
        filter_layout.addWidget(self._result_filter)

        # Search
        search_label = QLabel("Search:")
        search_label.setStyleSheet("color: #bdc3c7; font-size: 11px;")
        filter_layout.addWidget(search_label)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Hand #, Winner, Position...")
        self._search_input.setFixedWidth(180)
        self._search_input.setStyleSheet(self._input_style())
        filter_layout.addWidget(self._search_input)

        filter_btn = QPushButton("Filter")
        filter_btn.setFixedWidth(70)
        filter_btn.setStyleSheet(self._filter_btn_style())
        filter_btn.clicked.connect(self._apply_filter)
        filter_layout.addWidget(filter_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.setFixedWidth(60)
        clear_btn.setStyleSheet(self._clear_btn_style())
        clear_btn.clicked.connect(self._clear_filter)
        filter_layout.addWidget(clear_btn)

        filter_layout.addStretch()

        # Stats label
        self._stats_label = QLabel("Loading...")
        self._stats_label.setStyleSheet("color: #95a5a6; font-size: 11px;")
        filter_layout.addWidget(self._stats_label)

        layout.addWidget(filter_frame)

        # Splitter for hand list and details
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background-color: #34495e; width: 2px; }")

        # Left side: Hand list
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(8, 8, 8, 8)

        self._hand_table = QTableWidget()
        self._hand_table.setColumnCount(8)
        self._hand_table.setHorizontalHeaderLabels([
            "#", "Time", "Hand", "Pos", "Winner", "Pot", "Result", "Actions"
        ])
        self._hand_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._hand_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._hand_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._hand_table.horizontalHeader().setStretchLastSection(True)
        self._hand_table.setStyleSheet("""
            QTableWidget {
                background-color: #1a1a2e;
                color: #ecf0f1;
                border: none;
                gridline-color: #2c3e50;
                selection-background-color: #2c3e50;
            }
            QTableWidget::item { padding: 6px; }
            QHeaderView::section {
                background-color: #2c3e50;
                color: #bdc3c7;
                padding: 8px;
                border: none;
                font-weight: bold;
            }
        """)
        self._hand_table.cellClicked.connect(self._on_hand_selected)

        left_layout.addWidget(self._hand_table)

        # Right side: Hand details
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(8, 8, 8, 8)

        self._detail_title = QLabel("Select a hand to view details")
        self._detail_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self._detail_title.setStyleSheet("color: #f1c40f; padding: 8px;")
        self._detail_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self._detail_title)

        detail_scroll = QScrollArea()
        detail_scroll.setWidgetResizable(True)
        detail_scroll.setFrameShape(QFrame.Shape.NoFrame)

        self._detail_widget = QWidget()
        self._detail_layout = QVBoxLayout(self._detail_widget)
        self._detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_scroll.setWidget(self._detail_widget)

        right_layout.addWidget(detail_scroll)

        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)

        layout.addWidget(splitter)

    def _load_hands(self, limit: int = 100):
        """Load recent hands from database."""
        from database.models import get_connection, query_hands, query_decisions_for_hand

        conn = get_connection()
        try:
            hands = query_hands(conn, limit=limit)
            # Load decisions for each hand
            for hand in hands:
                hand["decisions"] = query_decisions_for_hand(conn, hand["id"])

                # Get community cards from game_snapshot
                snapshot = conn.execute(
                    "SELECT community_cards FROM game_snapshot WHERE hand_id = ? LIMIT 1",
                    (hand["id"],)
                ).fetchone()
                hand["community_cards"] = json.loads(snapshot["community_cards"]) if snapshot and snapshot["community_cards"] else []

                # Get hero hand
                hero_decision = conn.execute(
                    "SELECT hand FROM decision_record WHERE hand_id = ? AND player_seat = 0 LIMIT 1",
                    (hand["id"],)
                ).fetchone()
                hand["hero_hand"] = hero_decision["hand"] if hero_decision else None

        finally:
            conn.close()

        self._hands_cache = hands
        self._apply_filter()

    def _apply_filter(self):
        """Apply filters to the hand list."""
        date_from = self._date_from.date().toString("yyyy-MM-dd")
        date_to = self._date_to.date().toString("yyyy-MM-dd")
        result_filter = self._result_filter.currentText().lower()
        search_text = self._search_input.text().lower()

        filtered_hands = []
        for hand in self._hands_cache:
            hand_date = hand["timestamp"][:10] if hand["timestamp"] else ""

            # Date filter
            if hand_date < date_from or hand_date > date_to:
                continue

            # Result filter
            hero_change = hand["hero_stack_change"]
            if result_filter == "win" and hero_change <= 0:
                continue
            elif result_filter == "loss" and hero_change >= 0:
                continue
            elif result_filter == "break even" and hero_change != 0:
                continue

            # Search filter
            if search_text:
                search_str = f"{hand['hand_number']} {hand['winner']} ".lower()
                # Also search in hero hand
                if hand.get("hero_hand"):
                    search_str += hand["hero_hand"].lower()
                if search_text not in search_str:
                    continue

            filtered_hands.append(hand)

        self._populate_table(filtered_hands)
        self._update_stats(filtered_hands)

    def _clear_filter(self):
        """Clear all filters."""
        self._date_from.setDate(QDate.currentDate().addDays(-30))
        self._date_to.setDate(QDate.currentDate())
        self._result_filter.setCurrentText("All")
        self._search_input.clear()
        self._apply_filter()

    def _populate_table(self, hands: list[dict]):
        """Populate the table with hands."""
        self._hand_table.setRowCount(len(hands))

        for row, hand in enumerate(hands):
            # Hand number
            self._hand_table.setItem(row, 0, QTableWidgetItem(str(hand["hand_number"])))

            # Time
            time_str = hand["timestamp"][:16] if hand["timestamp"] else ""
            self._hand_table.setItem(row, 1, QTableWidgetItem(time_str))

            # Hero hand
            hero_hand = hand.get("hero_hand") or "??"
            hand_item = QTableWidgetItem(hero_hand)
            hand_item.setFont(QFont("Consolas", 10))
            hand_item.setForeground(QColor("#9b59b6"))
            self._hand_table.setItem(row, 2, hand_item)

            # Position (get from first hero decision)
            pos = "??"
            for dec in hand.get("decisions", []):
                if dec["player_seat"] == 0:
                    pos = dec["position"]
                    break
            self._hand_table.setItem(row, 3, QTableWidgetItem(pos))

            # Winner
            winner = hand["winner"] or "-"
            self._hand_table.setItem(row, 4, QTableWidgetItem(winner))

            # Pot size
            pot_str = f"${hand['pot_size']}" if hand["pot_size"] > 0 else "-"
            self._hand_table.setItem(row, 5, QTableWidgetItem(pot_str))

            # Hero result
            result = hand["hero_stack_change"]
            result_item = QTableWidgetItem(f"${result:+d}")
            if result > 0:
                result_item.setForeground(QColor("#2ecc71"))
            elif result < 0:
                result_item.setForeground(QColor("#e74c3c"))
            else:
                result_item.setForeground(QColor("#95a5a6"))
            self._hand_table.setItem(row, 6, result_item)

            # Actions count
            actions_count = len(hand.get("decisions", []))
            actions_item = QTableWidgetItem(str(actions_count))
            actions_item.setForeground(QColor("#7f8c8d"))
            self._hand_table.setItem(row, 7, actions_item)

            # Store hand data for detail view
            self._hand_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, hand)

        # Resize columns
        for col in range(7):
            self._hand_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

    def _update_stats(self, hands: list[dict]):
        """Update statistics label."""
        total = len(hands)
        if total == 0:
            self._stats_label.setText("No hands found")
            return

        wins = sum(1 for h in hands if h["hero_stack_change"] > 0)
        losses = sum(1 for h in hands if h["hero_stack_change"] < 0)
        profit = sum(h["hero_stack_change"] for h in hands)
        avg_pot = sum(h["pot_size"] for h in hands if h["pot_size"] > 0) / len([h for h in hands if h["pot_size"] > 0])

        win_rate = (wins / total * 100) if total > 0 else 0
        profit_color = "#2ecc71" if profit > 0 else "#e74c3c" if profit < 0 else "#95a5a6"

        self._stats_label.setText(
            f"Total: {total} | Win: {wins} | Loss: {losses} | "
            f"Win Rate: {win_rate:.1f}% | Profit: <span style='color:{profit_color}'>${profit:+d}</span> | "
            f"Avg Pot: ${avg_pot:.0f}"
        )

    def _on_hand_selected(self, row: int, col: int):
        """Handle hand selection - show details."""
        item = self._hand_table.item(row, 0)
        if not item:
            return

        hand = item.data(Qt.ItemDataRole.UserRole)
        if not hand:
            return

        decisions = hand.get("decisions", [])
        community_cards = hand.get("community_cards", [])

        self._show_hand_details(hand, decisions, community_cards)

    def _show_hand_details(self, hand: dict, decisions: list[dict], community_cards: list):
        """Display detailed information about a hand."""
        # Clear previous details
        for i in reversed(range(self._detail_layout.count())):
            item = self._detail_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()

        # Header
        self._detail_title.setText(
            f"Hand #{hand['hand_number']} - {hand['num_players']}-Max ({hand['stack_depth']})"
        )

        # Summary box
        summary = self._create_summary_box(hand, community_cards)
        self._detail_layout.addWidget(summary)

        # Decision timeline
        if decisions:
            timeline = self._create_decision_timeline(decisions)
            self._detail_layout.addWidget(timeline)
        else:
            no_data = QLabel("No decision data available for this hand.")
            no_data.setStyleSheet("color: #95a5a6; padding: 20px;")
            self._detail_layout.addWidget(no_data)

        self._detail_layout.addStretch()

    def _create_summary_box(self, hand: dict, community_cards: list) -> QWidget:
        """Create summary box with hand result."""
        box = QFrame()
        box.setStyleSheet("""
            QFrame { background-color: #2c3e50; border-radius: 6px; padding: 12px; }
        """)
        layout = QVBoxLayout(box)
        layout.setSpacing(8)

        # Top row: Winner, Pot, Hero result
        top_row = QHBoxLayout()

        # Winner
        winner_label = QLabel(f"Winner: {hand['winner'] or 'N/A'}")
        winner_label.setStyleSheet("color: #f1c40f; font-weight: bold;")
        top_row.addWidget(winner_label)

        top_row.addStretch()

        # Pot
        pot_label = QLabel(f"Pot: ${hand['pot_size']}")
        pot_label.setStyleSheet("color: #2ecc71; font-weight: bold; font-size: 14px;")
        top_row.addWidget(pot_label)

        layout.addLayout(top_row)

        # Hero hand
        hero_hand = hand.get("hero_hand")
        if hero_hand:
            hand_box = QHBoxLayout()
            hand_label = QLabel("Your Hand:")
            hand_label.setStyleSheet("color: #bdc3c7; font-weight: bold;")
            hand_box.addWidget(hand_label)

            hand_value = QLabel(hero_hand)
            hand_value.setStyleSheet("color: #9b59b6; font-family: Consolas; font-size: 16px; font-weight: bold;")
            hand_value.setFont(QFont("Consolas", 16, QFont.Weight.Bold))
            hand_box.addWidget(hand_value)
            hand_box.addStretch()
            layout.addLayout(hand_box)

        # Community cards
        if community_cards:
            cards_box = QHBoxLayout()
            cards_label = QLabel("Board:")
            cards_label.setStyleSheet("color: #bdc3c7; font-weight: bold;")
            cards_box.addWidget(cards_label)

            cards_str = " ".join(community_cards)
            cards_value = QLabel(cards_str)
            cards_value.setStyleSheet("color: #e67e22; font-family: Consolas; font-size: 14px; font-weight: bold;")
            cards_value.setFont(QFont("Consolas", 14, QFont.Weight.Bold))
            cards_box.addWidget(cards_value)
            cards_box.addStretch()
            layout.addLayout(cards_box)

        # Hero result
        result = hand["hero_stack_change"]
        result_color = "#2ecc71" if result > 0 else "#e74c3c" if result < 0 else "#95a5a6"
        result_label = QLabel(f"Your Result: ${result:+d}")
        result_label.setStyleSheet(f"color: {result_color}; font-size: 16px; font-weight: bold; padding: 8px;")
        result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(result_label)

        return box

    def _create_decision_timeline(self, decisions: list[dict]) -> QWidget:
        """Create timeline view of all decisions in the hand."""
        container = QFrame()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 8, 0, 0)

        title = QLabel("Decision Process")
        title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        title.setStyleSheet("color: #bdc3c7;")
        layout.addWidget(title)

        # Group by street
        streets = ["preflop", "flop", "turn", "river"]
        for street in streets:
            street_decisions = [d for d in decisions if d["street"] == street]
            if not street_decisions:
                continue

            # Street header
            street_label = QLabel(street.upper())
            street_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            street_label.setStyleSheet(f"""
                color: #f39c12;
                background-color: #34495e;
                padding: 6px 12px;
                border-radius: 4px;
            """)
            layout.addWidget(street_label)

            # Decisions for this street
            for i, dec in enumerate(street_decisions):
                decision_widget = self._create_decision_item(dec, i == len(street_decisions) - 1)
                layout.addWidget(decision_widget)

        return container

    def _create_decision_item(self, dec: dict, is_last: bool) -> QWidget:
        """Create a single decision item."""
        widget = QFrame()
        is_hero = dec["player_seat"] == 0
        widget.setStyleSheet(f"""
            QFrame {{
                background-color: {"#1e2a38" if is_hero else "#1a1a2e"};
                border-left: 3px solid {"#2ecc71" if is_hero else "#3498db"};
                padding: 10px 12px;
                border-radius: 4px;
            }}
        """)
        layout = QVBoxLayout(widget)
        layout.setSpacing(6)

        # Player info
        player_line = QHBoxLayout()

        pos_label = QLabel(dec["position"])
        pos_label.setStyleSheet("color: #f1c40f; font-weight: bold;")
        player_line.addWidget(pos_label)

        seat_label = QLabel(f"Seat {dec['player_seat']}")
        seat_label.setStyleSheet("color: #95a5a6;")
        player_line.addWidget(seat_label)

        if is_hero:
            hero_badge = QLabel("YOU")
            hero_badge.setStyleSheet("color: #2ecc71; font-weight: bold; font-size: 10px;")
            player_line.addWidget(hero_badge)

        player_line.addStretch()

        # Action
        action_color = "#e74c3c" if dec["action_taken"] == "fold" else "#2ecc71"
        action_str = f"{dec['action_taken'].upper()}"
        if dec["action_amount"] > 0:
            action_str += f" ${dec['action_amount']}"
        action_label = QLabel(action_str)
        action_label.setStyleSheet(f"color: {action_color}; font-weight: bold;")
        player_line.addWidget(action_label)

        layout.addLayout(player_line)

        # Hand cards (if available)
        if dec["hand"]:
            hand_label = QLabel(f"Hand: {dec['hand']}")
            hand_label.setStyleSheet("color: #9b59b6; font-style: italic;")
            layout.addWidget(hand_label)

        # GTO strategy comparison (if available)
        if dec.get("gto_strategy"):
            gto_widget = self._create_gto_comparison(dec)
            layout.addWidget(gto_widget)

        return widget

    def _create_gto_comparison(self, dec: dict) -> QWidget:
        """Create GTO strategy comparison widget."""
        widget = QFrame()
        widget.setStyleSheet("""
            QFrame {
                background-color: #2c3e50;
                border-radius: 4px;
                padding: 8px;
            }
        """)
        layout = QVBoxLayout(widget)
        layout.setSpacing(4)

        # EV comparison
        ev_layout = QHBoxLayout()
        ev_label = QLabel("EV:")
        ev_label.setStyleSheet("color: #bdc3c7;")
        ev_layout.addWidget(ev_label)

        actual_ev = dec.get("actual_ev", 0)
        gto_ev = dec.get("gto_ev", 0)

        actual_label = QLabel(f"${actual_ev:+.2f}")
        actual_color = "#2ecc71" if actual_ev > 0 else "#e74c3c" if actual_ev < 0 else "#95a5a6"
        actual_label.setStyleSheet(f"color: {actual_color};")
        ev_layout.addWidget(actual_label)

        ev_layout.addWidget(QLabel("/"))

        gto_label = QLabel(f"Optimal: ${gto_ev:+.2f}")
        gto_label.setStyleSheet("color: #f1c40f;")
        ev_layout.addWidget(gto_label)

        ev_layout.addStretch()
        layout.addLayout(ev_layout)

        # Strategy distribution (if available)
        strategy = dec.get("gto_strategy", {})
        if strategy:
            dist_label = QLabel("GTO Strategy:")
            dist_label.setStyleSheet("color: #bdc3c7; font-size: 9px;")
            layout.addWidget(dist_label)

            # Top actions
            actions = sorted(strategy.items(), key=lambda x: x[1], reverse=True)[:5]
            for action, freq in actions:
                bar_layout = QHBoxLayout()
                bar_layout.setContentsMargins(0, 0, 0, 0)

                act_label = QLabel(action)
                act_label.setStyleSheet("color: #ecf0f1; font-size: 9px;")
                act_label.setFixedWidth(50)
                bar_layout.addWidget(act_label)

                # Progress bar
                progress = QFrame()
                progress.setFixedHeight(12)
                progress.setStyleSheet(f"""
                    QFrame {{
                        background-color: #34495e;
                        border-radius: 2px;
                    }}
                """)
                bar_layout.addWidget(progress, stretch=1)

                freq_label = QLabel(f"{freq:.1f}%")
                freq_label.setStyleSheet("color: #bdc3c7; font-size: 9px;")
                freq_label.setFixedWidth(40)
                bar_layout.addWidget(freq_label)

                layout.addLayout(bar_layout)

        return widget

    def _export_menu(self):
        """Show export format menu."""
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background-color: #2c3e50; color: #ecf0f1; }")

        csv_action = QAction("Export as CSV", self)
        csv_action.triggered.connect(lambda: self._export_hands("csv"))
        menu.addAction(csv_action)

        json_action = QAction("Export as JSON", self)
        json_action.triggered.connect(lambda: self._export_hands("json"))
        menu.addAction(json_action)

        txt_action = QAction("Export as Text", self)
        txt_action.triggered.connect(lambda: self._export_hands("txt"))
        menu.addAction(txt_action)

        menu.exec_(self.mapToGlobal(self.sender().geometry().bottomLeft()))

    def _export_hands(self, format_type: str):
        """Export hand history to file."""
        from database.models import get_connection, query_hands, query_decisions_for_hand

        # Get file path
        file_filter = {
            "csv": "CSV Files (*.csv);;All Files (*)",
            "json": "JSON Files (*.json);;All Files (*)",
            "txt": "Text Files (*.txt);;All Files (*)"
        }
        default_ext = {
            "csv": ".csv",
            "json": ".json",
            "txt": ".txt"
        }

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            f"Export Hand History ({format_type.upper()})",
            f"hand_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}{default_ext[format_type]}",
            file_filter[format_type]
        )

        if not file_path:
            return

        try:
            conn = get_connection()
            hands = query_hands(conn, limit=1000)

            if format_type == "csv":
                self._export_csv(hands, conn, file_path)
            elif format_type == "json":
                self._export_json(hands, conn, file_path)
            elif format_type == "txt":
                self._export_txt(hands, conn, file_path)

            conn.close()

            QMessageBox.information(
                self, "Export Complete",
                f"Successfully exported to {file_path}"
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Export Failed",
                f"Failed to export: {str(e)}"
            )

    def _export_csv(self, hands: list[dict], conn, file_path: str):
        """Export hands to CSV format."""
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # Header
            writer.writerow([
                "Hand #", "Time", "Players", "Stack", "Winner", "Pot", "Hero Result",
                "Hero Hand", "Community Cards", "Street", "Position", "Action", "Amount"
            ])

            for hand in hands:
                decisions = query_decisions_for_hand(conn, hand["id"])

                # Get hero hand
                hero_hand = None
                for dec in decisions:
                    if dec["player_seat"] == 0:
                        hero_hand = dec["hand"]
                        break

                # Get community cards
                snapshot = conn.execute(
                    "SELECT community_cards FROM game_snapshot WHERE hand_id = ? LIMIT 1",
                    (hand["id"],)
                ).fetchone()
                community_cards = json.loads(snapshot["community_cards"]) if snapshot and snapshot["community_cards"] else []
                cards_str = " ".join(community_cards)

                # Write each decision
                for dec in decisions:
                    writer.writerow([
                        hand["hand_number"],
                        hand["timestamp"],
                        hand["num_players"],
                        hand["stack_depth"],
                        hand["winner"],
                        hand["pot_size"],
                        hand["hero_stack_change"],
                        hero_hand or "",
                        cards_str,
                        dec["street"],
                        dec["position"],
                        dec["action_taken"],
                        dec["action_amount"]
                    ])

    def _export_json(self, hands: list[dict], conn, file_path: str):
        """Export hands to JSON format."""
        export_data = []

        for hand in hands:
            decisions = query_decisions_for_hand(conn, hand["id"])

            # Get community cards
            snapshot = conn.execute(
                "SELECT community_cards FROM game_snapshot WHERE hand_id = ? LIMIT 1",
                (hand["id"],)
            ).fetchone()
            community_cards = json.loads(snapshot["community_cards"]) if snapshot and snapshot["community_cards"] else []

            hand_data = {
                "hand_number": hand["hand_number"],
                "timestamp": hand["timestamp"],
                "num_players": hand["num_players"],
                "stack_depth": hand["stack_depth"],
                "winner": hand["winner"],
                "pot_size": hand["pot_size"],
                "hero_stack_change": hand["hero_stack_change"],
                "community_cards": community_cards,
                "decisions": []
            }

            for dec in decisions:
                dec_data = {
                    "player_seat": dec["player_seat"],
                    "position": dec["position"],
                    "street": dec["street"],
                    "hand": dec["hand"],
                    "action_taken": dec["action_taken"],
                    "action_amount": dec["action_amount"],
                    "gto_ev": dec["gto_ev"],
                    "actual_ev": dec["actual_ev"],
                    "decision_source": dec["decision_source"]
                }
                if dec.get("gto_strategy"):
                    dec_data["gto_strategy"] = json.loads(dec["gto_strategy"])
                hand_data["decisions"].append(dec_data)

            export_data.append(hand_data)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

    def _export_txt(self, hands: list[dict], conn, file_path: str):
        """Export hands to text format."""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("=== Poker GTO Trainer - Hand History Export ===\n")
            f.write(f"Export Time: {datetime.now().isoformat()}\n")
            f.write(f"Total Hands: {len(hands)}\n\n")
            f.write("=" * 70 + "\n\n")

            for hand in hands:
                decisions = query_decisions_for_hand(conn, hand["id"])

                # Get community cards
                snapshot = conn.execute(
                    "SELECT community_cards FROM game_snapshot WHERE hand_id = ? LIMIT 1",
                    (hand["id"],)
                ).fetchone()
                community_cards = json.loads(snapshot["community_cards"]) if snapshot and snapshot["community_cards"] else []

                # Get hero hand
                hero_hand = None
                for dec in decisions:
                    if dec["player_seat"] == 0:
                        hero_hand = dec["hand"]
                        break

                f.write(f"Hand #{hand['hand_number']}\n")
                f.write(f"Time: {hand['timestamp']}\n")
                f.write(f"Players: {hand['num_players']} | Stack: {hand['stack_depth']}\n")

                if hero_hand:
                    f.write(f"Your Hand: {hero_hand}\n")

                if community_cards:
                    f.write(f"Board: {' '.join(community_cards)}\n")

                f.write(f"Winner: {hand['winner']} | Pot: ${hand['pot_size']}\n")
                f.write(f"Hero Result: ${hand['hero_stack_change']:+d}\n")
                f.write(f"\nDecisions:\n")

                # Group by street
                streets = ["preflop", "flop", "turn", "river"]
                for street in streets:
                    street_decisions = [d for d in decisions if d["street"] == street]
                    if not street_decisions:
                        continue

                    f.write(f"  {street.upper()}:\n")
                    for dec in street_decisions:
                        seat_mark = "★" if dec["player_seat"] == 0 else " "
                        action_str = f"{dec['action_taken']}"
                        if dec["action_amount"] > 0:
                            action_str += f" ${dec['action_amount']}"
                        f.write(f"    {seat_mark} [{dec['position']:5s}] {action_str}")
                        if dec.get("hand"):
                            f.write(f"  ({dec['hand']})")
                        f.write("\n")

                f.write("\n" + "-" * 70 + "\n\n")

    # Styles
    @staticmethod
    def _btn_style():
        return (
            "QPushButton { background-color: #3498db; color: white; border: none; "
            "border-radius: 4px; padding: 8px 16px; font-weight: bold; }"
            "QPushButton:hover { background-color: #2980b9; }"
        )

    @staticmethod
    def _close_btn_style():
        return (
            "QPushButton { background-color: #e74c3c; color: white; border: none; "
            "border-radius: 4px; padding: 8px 16px; font-weight: bold; }"
            "QPushButton:hover { background-color: #c0392b; }"
        )

    @staticmethod
    def _filter_btn_style():
        return (
            "QPushButton { background-color: #2ecc71; color: white; border: none; "
            "border-radius: 4px; padding: 6px 12px; font-weight: bold; }"
            "QPushButton:hover { background-color: #27ae60; }"
        )

    @staticmethod
    def _clear_btn_style():
        return (
            "QPushButton { background-color: #95a5a6; color: white; border: none; "
            "border-radius: 4px; padding: 6px 12px; }"
            "QPushButton:hover { background-color: #7f8c8d; }"
        )

    @staticmethod
    def _combo_style():
        return (
            "QComboBox { background-color: #2c3e50; color: #ecf0f1; border: 1px solid #555; "
            "border-radius: 3px; padding: 4px; }"
            "QComboBox QAbstractItemView { background-color: #2c3e50; color: #ecf0f1; }"
        )

    @staticmethod
    def _input_style():
        return (
            "QLineEdit { background-color: #2c3e50; color: #ecf0f1; border: 1px solid #555; "
            "border-radius: 3px; padding: 4px; }"
        )

    @staticmethod
    def _date_edit_style():
        return (
            "QDateEdit { background-color: #2c3e50; color: #ecf0f1; border: 1px solid #555; "
            "border-radius: 3px; padding: 4px; }"
            "QDateEdit::drop-down { border: none; }"
            "QCalendarWidget { background-color: #2c3e50; color: #ecf0f1; }"
        )