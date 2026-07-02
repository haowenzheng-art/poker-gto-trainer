"""SVG icon rendering utility for Qt.

Provides functions to convert SVG strings to QPixmap/QIcon for use in Qt widgets.
"""
from PyQt6.QtGui import QPixmap, QIcon, QPainter, QColor, QFont
from PyQt6.QtCore import QSize, Qt, QByteArray, QBuffer
from PyQt6.QtSvgWidgets import QSvgWidget
from xml.etree import ElementTree as ET
from typing import Optional

from ui.qt.styles.icons import get_icon


def render_svg_to_pixmap(svg: str, size: QSize) -> QPixmap:
    """Render an SVG string to a QPixmap.

    Args:
        svg: SVG string
        size: Desired size for the pixmap

    Returns:
        QPixmap containing the rendered SVG
    """
    # Create a QSvgWidget with the SVG
    svg_widget = QSvgWidget()
    svg_widget.load(QByteArray(svg.encode()))

    # Create pixmap with the desired size
    pixmap = QPixmap(size)
    pixmap.fill(Qt.GlobalColor.transparent)

    # Render SVG to pixmap
    painter = QPainter(pixmap)
    svg_widget.renderer().render(painter)
    painter.end()

    return pixmap


def render_svg_to_icon(svg: str, size: Optional[int] = None) -> QIcon:
    """Render an SVG string to a QIcon.

    Args:
        svg: SVG string
        size: Size for the icon (square). If None, uses 24x24.

    Returns:
        QIcon containing the rendered SVG
    """
    if size is None:
        size = 24

    pixmap = render_svg_to_pixmap(svg, QSize(size, size))
    return QIcon(pixmap)


def get_icon_pixmap(name: str, size: Optional[int] = None) -> QPixmap:
    """Get a QPixmap for an icon by name.

    Args:
        name: Name of the icon
        size: Size for the pixmap (square). If None, uses 24x24.

    Returns:
        QPixmap containing the icon
    """
    if size is None:
        size = 24

    svg = get_icon(name)
    if not svg:
        # Return empty pixmap if icon not found
        return QPixmap()

    return render_svg_to_pixmap(svg, QSize(size, size))


def get_icon_qicon(name: str, size: Optional[int] = None) -> QIcon:
    """Get a QIcon for an icon by name.

    Args:
        name: Name of the icon
        size: Size for the icon (square). If None, uses 24x24.

    Returns:
        QIcon containing the icon
    """
    if size is None:
        size = 24

    svg = get_icon(name)
    if not svg:
        return QIcon()

    return render_svg_to_icon(svg, size)


def get_action_button_icon(action_type: str, size: int = 20) -> QIcon:
    """Get icon for an action button.

    Args:
        action_type: Type of action (fold, check, call, raise, all-in)
        size: Size for the icon

    Returns:
        QIcon for the action button
    """
    # Map action types to icon names
    icon_map = {
        "fold": "fold",
        "check": "check",
        "call": "call",
        "raise": "raise",
        "all-in": "all-in",
        "all_in": "all-in",
    }

    icon_name = icon_map.get(action_type.lower())
    if icon_name:
        return get_icon_qicon(icon_name, size)

    return get_icon_qicon("check", size)


def create_text_icon(text: str, size: int = 20, color: str = "#ffffff",
                     bg_color: str = "#3b82f6", border_radius: int = 4) -> QIcon:
    """Create a text-based icon.

    Args:
        text: Text to display in the icon
        size: Size for the icon
        color: Text color
        bg_color: Background color
        border_radius: Border radius for rounded corners

    Returns:
        QIcon with the text
    """
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Draw background
    painter.setBrush(QColor(bg_color))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(0, 0, size, size, border_radius, border_radius)

    # Draw text
    painter.setPen(QColor(color))
    font = QFont("Arial", int(size * 0.4))
    font.setBold(True)
    painter.setFont(font)

    rect = pixmap.rect()
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    painter.end()

    return QIcon(pixmap)


def create_chip_icon(amount: int, size: int = 32) -> QIcon:
    """Create a chip icon for a specific amount.

    Args:
        amount: Chip amount
        size: Size for the icon

    Returns:
        QIcon for the chip
    """
    # Determine icon name based on amount
    if amount >= 500:
        icon_name = "chip-500"
    elif amount >= 100:
        icon_name = "chip-100"
    elif amount >= 25:
        icon_name = "chip-25"
    elif amount >= 10:
        icon_name = "chip-10"
    else:
        icon_name = "chip-5"

    return get_icon_qicon(icon_name, size)


def create_suit_icon(suit: str, size: int = 24) -> QIcon:
    """Create a suit icon.

    Args:
        suit: Suit name (spades, hearts, diamonds, clubs)
        size: Size for the icon

    Returns:
        QIcon for the suit
    """
    icon_map = {
        "s": "spades",
        "spades": "spades",
        "h": "hearts",
        "hearts": "hearts",
        "d": "diamonds",
        "diamonds": "diamonds",
        "c": "clubs",
        "clubs": "clubs",
    }

    icon_name = icon_map.get(suit.lower(), "spades")
    return get_icon_qicon(icon_name, size)