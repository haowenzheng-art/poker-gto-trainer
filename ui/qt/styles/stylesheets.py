"""
Modern QSS stylesheets for Poker GTO Trainer.

This module provides comprehensive styling for all UI components
using QSS (Qt Style Sheets) for a modern, professional look.
"""


def get_main_stylesheet() -> str:
    """Get the main application stylesheet.

    Returns:
        QSS stylesheet string
    """
    return """
    /* --- Main Window --- */
    QMainWindow {
        background-color: #0f172a;
        color: #f1f5f9;
    }

    /* --- Base Widget --- */
    QWidget {
        background-color: #0f172a;
        color: #f1f5f9;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        font-size: 13px;
    }

    /* --- Menu Bar --- */
    QMenuBar {
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                          stop:0 #1e293b, stop:1 #0f172a);
        color: #f1f5f9;
        border-bottom: 1px solid #334155;
        padding: 2px 5px;
        font-size: 13px;
    }

    QMenuBar::item {
        background-color: transparent;
        padding: 4px 12px;
        border-radius: 4px;
    }

    QMenuBar::item:selected {
        background-color: #334155;
        color: #fbbf24;
    }

    QMenuBar::item:pressed {
        background-color: #475569;
    }

    /* --- Menu --- */
    QMenu {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        padding: 4px;
        border-radius: 6px;
    }

    QMenu::item {
        padding: 6px 24px;
        border-radius: 4px;
    }

    QMenu::item:selected {
        background-color: #334155;
        color: #fbbf24;
    }

    QMenu::separator {
        height: 1px;
        background-color: #475569;
        margin: 4px 8px;
    }

    /* --- Status Bar --- */
    QStatusBar {
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                          stop:0 #1e293b, stop:1 #0f172a);
        color: #94a3b8;
        border-top: 1px solid #334155;
        padding: 4px 10px;
        font-size: 11px;
    }

    QStatusBar::item {
        border: none;
    }

    /* --- Combo Box --- */
    QComboBox {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        border-radius: 5px;
        padding: 5px 10px;
        min-width: 70px;
    }

    QComboBox:hover {
        border-color: #64748b;
    }

    QComboBox:focus {
        border-color: #3b82f6;
    }

    QComboBox::drop-down {
        border: none;
        width: 20px;
    }

    QComboBox::down-arrow {
        image: none;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid #94a3b8;
        margin-right: 4px;
    }

    QComboBox QAbstractItemView {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        selection-background-color: #3b82f6;
        selection-color: #ffffff;
        padding: 4px;
        border-radius: 5px;
    }

    QComboBox QAbstractItemView::item {
        padding: 6px 10px;
        border-radius: 3px;
    }

    /* --- Label --- */
    QLabel {
        color: #cbd5e1;
    }

    /* --- Button Base --- */
    QPushButton {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        border-radius: 6px;
        padding: 8px 16px;
        font-weight: 600;
        font-size: 13px;
        min-width: 60px;
    }

    QPushButton:hover {
        background-color: #334155;
        border-color: #64748b;
    }

    QPushButton:pressed {
        background-color: #1e293b;
        border-color: #94a3b8;
    }

    QPushButton:disabled {
        background-color: #1e293b;
        color: #64748b;
        border-color: #334155;
    }

    /* --- Action Buttons --- */
    QPushButton[action-type="fold"] {
        background-color: #dc2626;
        border-color: #b91c1c;
        color: #ffffff;
    }

    QPushButton[action-type="fold"]:hover {
        background-color: #ef4444;
        border-color: #dc2626;
    }

    QPushButton[action-type="check"] {
        background-color: #64748b;
        border-color: #475569;
        color: #ffffff;
    }

    QPushButton[action-type="check"]:hover {
        background-color: #94a3b8;
        border-color: #64748b;
    }

    QPushButton[action-type="call"] {
        background-color: #059669;
        border-color: #047857;
        color: #ffffff;
    }

    QPushButton[action-type="call"]:hover {
        background-color: #10b981;
        border-color: #059669;
    }

    QPushButton[action-type="raise"] {
        background-color: #d97706;
        border-color: #b45309;
        color: #ffffff;
    }

    QPushButton[action-type="raise"]:hover {
        background-color: #f59e0b;
        border-color: #d97706;
    }

    QPushButton[action-type="all-in"] {
        background-color: #7c3aed;
        border-color: #6d28d9;
        color: #ffffff;
    }

    QPushButton[action-type="all-in"]:hover {
        background-color: #8b5cf6;
        border-color: #7c3aed;
    }

    QPushButton[action-type="next-hand"] {
        background-color: #2563eb;
        border-color: #1d4ed8;
        color: #ffffff;
        font-weight: bold;
    }

    QPushButton[action-type="next-hand"]:hover {
        background-color: #3b82f6;
        border-color: #2563eb;
    }

    /* --- Slider --- */
    QSlider::groove:horizontal {
        height: 6px;
        background: #334155;
        border-radius: 3px;
    }

    QSlider::handle:horizontal {
        width: 16px;
        height: 16px;
        background: #3b82f6;
        border-radius: 8px;
        margin: -5px 0;
    }

    QSlider::handle:horizontal:hover {
        background: #60a5fa;
    }

    /* --- Scroll Bar --- */
    QScrollBar:vertical {
        background-color: #1e293b;
        width: 10px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical {
        background-color: #475569;
        min-height: 30px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical:hover {
        background-color: #64748b;
    }

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }

    QScrollBar:horizontal {
        background-color: #1e293b;
        height: 10px;
        border-radius: 5px;
    }

    QScrollBar::handle:horizontal {
        background-color: #475569;
        min-width: 30px;
        border-radius: 5px;
    }

    QScrollBar::handle:horizontal:hover {
        background-color: #64748b;
    }

    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
        width: 0px;
    }

    /* --- Line Edit --- */
    QLineEdit {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        border-radius: 5px;
        padding: 6px 10px;
        font-size: 13px;
    }

    QLineEdit:hover {
        border-color: #64748b;
    }

    QLineEdit:focus {
        border-color: #3b82f6;
    }

    /* --- Spin Box --- */
    QSpinBox {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        border-radius: 5px;
        padding: 5px 10px;
    }

    QSpinBox:hover {
        border-color: #64748b;
    }

    QSpinBox:focus {
        border-color: #3b82f6;
    }

    QSpinBox::up-button, QSpinBox::down-button {
        background-color: #334155;
        border: none;
        width: 16px;
    }

    QSpinBox::up-button:hover, QSpinBox::down-button:hover {
        background-color: #475569;
    }

    QSpinBox::up-arrow {
        image: none;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-bottom: 5px solid #f1f5f9;
    }

    QSpinBox::down-arrow {
        image: none;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid #f1f5f9;
    }

    /* --- Check Box --- */
    QCheckBox {
        color: #cbd5e1;
        spacing: 6px;
    }

    QCheckBox::indicator {
        width: 18px;
        height: 18px;
        background-color: #1e293b;
        border: 2px solid #475569;
        border-radius: 4px;
    }

    QCheckBox::indicator:hover {
        border-color: #64748b;
    }

    QCheckBox::indicator:checked {
        background-color: #3b82f6;
        border-color: #3b82f6;
    }

    QCheckBox::indicator:checked:hover {
        background-color: #60a5fa;
    }

    /* --- Radio Button --- */
    QRadioButton {
        color: #cbd5e1;
        spacing: 6px;
    }

    QRadioButton::indicator {
        width: 18px;
        height: 18px;
        background-color: #1e293b;
        border: 2px solid #475569;
        border-radius: 9px;
    }

    QRadioButton::indicator:hover {
        border-color: #64748b;
    }

    QRadioButton::indicator:checked {
        background-color: #1e293b;
        border-color: #3b82f6;
    }

    QRadioButton::indicator:checked::after {
        width: 8px;
        height: 8px;
        background-color: #3b82f6;
        border-radius: 4px;
    }

    /* --- Group Box --- */
    QGroupBox {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        border-radius: 6px;
        margin-top: 10px;
        padding: 10px;
        font-weight: 600;
    }

    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 6px;
        color: #cbd5e1;
    }

    /* --- Table Widget --- */
    QTableWidget {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        border-radius: 6px;
        gridline-color: #334155;
    }

    QTableWidget::item {
        padding: 6px;
    }

    QTableWidget::item:selected {
        background-color: #3b82f6;
        color: #ffffff;
    }

    QTableWidget::item:hover {
        background-color: #334155;
    }

    QHeaderView::section {
        background-color: #1e293b;
        color: #cbd5e1;
        border: 1px solid #475569;
        padding: 6px;
        font-weight: 600;
    }

    QHeaderView::section:hover {
        background-color: #334155;
    }

    /* --- Text Edit --- */
    QTextEdit {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        border-radius: 5px;
        padding: 8px;
    }

    QTextEdit:focus {
        border-color: #3b82f6;
    }

    /* --- Dialog --- */
    QDialog {
        background-color: #0f172a;
        color: #f1f5f9;
    }

    /* --- Frame --- */
    QFrame {
        background-color: #1e293b;
        border: 1px solid #475569;
        border-radius: 6px;
    }

    QFrame[frameShape="0"] {
        border: none;
    }

    /* --- Tab Widget --- */
    QTabWidget::pane {
        border: 1px solid #475569;
        background-color: #1e293b;
        border-radius: 6px;
    }

    QTabBar::tab {
        background-color: #1e293b;
        color: #94a3b8;
        border: 1px solid #475569;
        border-bottom: none;
        padding: 8px 16px;
        margin-right: 2px;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
    }

    QTabBar::tab:selected {
        background-color: #1e293b;
        color: #f1f5f9;
        border-bottom: 2px solid #3b82f6;
    }

    QTabBar::tab:hover {
        background-color: #334155;
        color: #f1f5f9;
    }

    /* --- Tool Tip --- */
    QToolTip {
        background-color: #1e293b;
        color: #f1f5f9;
        border: 1px solid #475569;
        border-radius: 4px;
        padding: 6px 10px;
        font-size: 12px;
    }

    /* --- Progress Bar --- */
    QProgressBar {
        background-color: #334155;
        border: none;
        border-radius: 3px;
        text-align: center;
        color: #f1f5f9;
    }

    QProgressBar::chunk {
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                          stop:0 #3b82f6, stop:1 #60a5fa);
        border-radius: 3px;
    }
    """


def get_action_button_stylesheet(action_type: str) -> str:
    """Get stylesheet for a specific action button.

    Args:
        action_type: Type of action (fold, check, call, raise, all-in, next-hand)

    Returns:
        QSS stylesheet string
    """
    base = """
        QPushButton {{
            border: none;
            border-radius: 8px;
            padding: 12px 24px;
            font-weight: 700;
            font-size: 14px;
            min-width: 80px;
        }}
        QPushButton:hover {{
            filter: brightness(1.1);
        }}
        QPushButton:pressed {{
            filter: brightness(0.9);
        }}
        QPushButton:disabled {{
            opacity: 0.5;
        }}
    """

    colors = {
        "fold": "background-color: #dc2626; color: white;",
        "check": "background-color: #64748b; color: white;",
        "call": "background-color: #059669; color: white;",
        "raise": "background-color: #d97706; color: white;",
        "all-in": "background-color: #7c3aed; color: white;",
        "next-hand": "background-color: #2563eb; color: white;",
    }

    color_style = colors.get(action_type.lower(), colors["check"])
    return base.replace("QPushButton {", f"QPushButton {{{color_style}")


def get_panel_stylesheet() -> str:
    """Get stylesheet for side panels (GTO, Stats).

    Returns:
        QSS stylesheet string
    """
    return """
    QWidget[class="panel"] {
        background-color: #1e293b;
        border-left: 1px solid #334155;
    }

    QWidget[class="panel-header"] {
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                          stop:0 #334155, stop:1 #1e293b);
        padding: 10px 15px;
        border-bottom: 1px solid #475569;
    }

    QWidget[class="panel-header"] QLabel {
        font-size: 14px;
        font-weight: 700;
        color: #f1f5f9;
    }

    QWidget[class="panel-content"] {
        padding: 10px;
    }
    """


def get_dialog_stylesheet() -> str:
    """Get stylesheet for dialog windows.

    Returns:
        QSS stylesheet string
    """
    return """
    QDialog {
        background-color: #0f172a;
    }

    QDialog QLabel[title="true"] {
        font-size: 18px;
        font-weight: 700;
        color: #f1f5f9;
        padding-bottom: 10px;
    }

    QDialog QLabel[subtitle="true"] {
        font-size: 13px;
        color: #94a3b8;
        padding-bottom: 20px;
    }

    QDialog QWidget[class="dialog-button-row"] {
        margin-top: 20px;
    }

    QDialog QPushButton[button-type="primary"] {
        background-color: #3b82f6;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 10px 20px;
        font-weight: 600;
        min-width: 80px;
    }

    QDialog QPushButton[button-type="primary"]:hover {
        background-color: #2563eb;
    }

    QDialog QPushButton[button-type="secondary"] {
        background-color: #64748b;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 10px 20px;
        font-weight: 600;
        min-width: 80px;
    }

    QDialog QPushButton[button-type="secondary"]:hover {
        background-color: #475569;
    }
    """


def get_table_surface_stylesheet() -> str:
    """Get stylesheet for the poker table surface.

    Returns:
        QSS stylesheet string
    """
    return """
    TableSurface {
        background-color: #0f172a;
    }

    BoardWidget {
        background-color: transparent;
    }

    SeatWidget {
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                          stop:0 #1e3a5f, stop:1 #0f172a);
        border: 2px solid #475569;
        border-radius: 12px;
    }

    SeatWidget[current="true"] {
        border: 3px solid #fbbf24;
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                          stop:0 #1e4a6f, stop:1 #0f172a);
    }

    SeatWidget[hero="true"] {
        border: 2px solid #3b82f6;
    }

    SeatWidget[inactive="true"] {
        opacity: 0.5;
        border-color: #64748b;
    }

    CardWidget {
        background-color: #f8fafc;
        border-radius: 6px;
    }

    ChipStackWidget {
        background-color: transparent;
    }
    """