"""Stats Panel: displays real-time player statistics.

Shows VPIP, PFR, AF, win rate, position-based stats, and hand category stats.
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                              QScrollArea, QFrame, QTabWidget, QDialog)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


class StatsPanel(QWidget):
    """Side panel showing player statistics."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        self.setFixedWidth(200)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(8, 8, 8, 8)

        # Header
        header = QLabel("Statistics")
        header.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        header.setStyleSheet("color: #f1c40f;")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header)

        # Separator
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #555;")
        layout.addWidget(line)

        # Scroll area for stats
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { border: none; }")

        content = QWidget()
        self._content_layout = QVBoxLayout(content)
        self._content_layout.setSpacing(6)
        self._content_layout.setContentsMargins(0, 0, 0, 0)

        # Key stats
        self._vpip_label = self._create_stat_row("VPIP", "0%")
        self._pfr_label = self._create_stat_row("PFR", "0%")
        self._af_label = self._create_stat_row("AF", "0.0")
        self._win_rate_label = self._create_stat_row("Win Rate", "0 bb/100")
        self._hands_label = self._create_stat_row("Hands", "0")

        self._content_layout.addStretch()

        scroll.setWidget(content)
        layout.addWidget(scroll, stretch=1)

    def _create_stat_row(self, label: str, value: str) -> QLabel:
        row = QLabel(f"{label}: {value}")
        row.setFont(QFont("Segoe UI", 9))
        row.setStyleSheet("color: #bdc3c7;")
        self._content_layout.addWidget(row)
        return row

    def update_stats(self, stats: dict):
        """Update panel with new statistics.

        Args:
            stats: Dict from StatsCalculator.calculate_all_stats()
        """
        vpip_pfr = stats.get("vpip_pfr", {})
        af = stats.get("af", {})
        win_rate = stats.get("win_rate", {})

        self._vpip_label.setText(f"VPIP: {vpip_pfr.get('vpip', 0)}%")
        self._pfr_label.setText(f"PFR: {vpip_pfr.get('pfr', 0)}%")
        self._af_label.setText(f"AF: {af.get('af', 0)}")
        self._win_rate_label.setText(
            f"Win Rate: {win_rate.get('win_rate_bb_per_100', 0)} bb/100"
        )
        self._hands_label.setText(f"Hands: {vpip_pfr.get('sample', 0)}")

        # Color code win rate
        wr = win_rate.get("win_rate_bb_per_100", 0)
        if wr > 0:
            self._win_rate_label.setStyleSheet("color: #2ecc71;")
        elif wr < 0:
            self._win_rate_label.setStyleSheet("color: #e74c3c;")
        else:
            self._win_rate_label.setStyleSheet("color: #95a5a6;")

    def reset(self):
        """Reset all stats to default."""
        self._vpip_label.setText("VPIP: 0%")
        self._pfr_label.setText("PFR: 0%")
        self._af_label.setText("AF: 0.0")
        self._win_rate_label.setText("Win Rate: 0 bb/100")
        self._hands_label.setText("Hands: 0")
        self._win_rate_label.setStyleSheet("color: #95a5a6;")


class DetailedStatsDialog(QDialog):
    """Dialog showing detailed statistics with tabs."""

    def __init__(self, stats: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Detailed Statistics")
        self.setMinimumSize(500, 400)
        self._stats = stats
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        tabs = QTabWidget()

        # Main stats tab
        main_tab = QWidget()
        main_layout = QVBoxLayout(main_tab)
        main_layout.addWidget(QLabel(self._format_main_stats()))
        tabs.addTab(main_tab, "Main Stats")

        # Position stats tab
        pos_tab = QWidget()
        pos_layout = QVBoxLayout(pos_tab)
        pos_layout.addWidget(QLabel(self._format_position_stats()))
        tabs.addTab(pos_tab, "Position")

        # Hand category tab
        hand_tab = QWidget()
        hand_layout = QVBoxLayout(hand_tab)
        hand_layout.addWidget(QLabel(self._format_hand_stats()))
        tabs.addTab(hand_tab, "Hands")

        layout.addWidget(tabs, stretch=1)

    def _format_main_stats(self) -> str:
        vpip_pfr = self._stats.get("vpip_pfr", {})
        af = self._stats.get("af", {})
        win_rate = self._stats.get("win_rate", {})

        lines = [
            f"<b>VPIP:</b> {vpip_pfr.get('vpip', 0)}% (sample: {vpip_pfr.get('sample', 0)})",
            f"<b>PFR:</b> {vpip_pfr.get('pfr', 0)}%",
            f"<b>AF:</b> {af.get('af', 0)} (bets: {af.get('bets', 0)}, "
            f"raises: {af.get('raises', 0)}, calls: {af.get('calls', 0)})",
            f"<b>Win Rate:</b> {win_rate.get('win_rate_bb_per_100', 0)} bb/100",
            f"<b>Total Profit:</b> ${win_rate.get('total_profit', 0)}",
            f"<b>Hands:</b> {win_rate.get('hands', 0)}",
        ]
        return "<br>".join(lines)

    def _format_position_stats(self) -> str:
        pos_stats = self._stats.get("position_stats", {})
        lines = ["<b>Statistics by Position:</b>"]
        lines.append("<br>")
        for pos, stats in pos_stats.items():
            lines.append(
                f"<b>{pos}:</b> {stats.get('hands', 0)} hands, "
                f"VPIP {stats.get('vpip', 0)}%, "
                f"PFR {stats.get('pfr', 0)}%, "
                f"${stats.get('profit_per_hand', 0)}/hand"
            )
        return "<br>".join(lines)

    def _format_hand_stats(self) -> str:
        hand_stats = self._stats.get("hand_category_stats", {})
        lines = ["<b>Statistics by Hand:</b>"]
        lines.append("<br>")

        # Group by category
        by_cat: dict[str, list[tuple]] = {}
        for hand, stats in hand_stats.items():
            cat = stats.get("category", "other")
            by_cat.setdefault(cat, []).append((hand, stats))

        for cat in ["premium", "strong", "medium", "weak", "other"]:
            if cat not in by_cat:
                continue
            lines.append(f"<b>{cat.upper()}:</b>")
            for hand, stats in by_cat[cat]:
                lines.append(
                    f"  {hand}: {stats.get('hands', 0)} hands, "
                    f"win rate {stats.get('win_rate', 0)}%, "
                    f"${stats.get('profit_per_hand', 0)}/hand"
                )
            lines.append("<br>")

        return "<br>".join(lines)
