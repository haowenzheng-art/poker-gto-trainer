#!/usr/bin/env python3
"""Headless screenshot capture for Poker GTO Trainer GUI.

Renders the PyQt6 MainWindow in offscreen mode at multiple game states
and saves PNG screenshots to docs/screenshots/.
"""
import os
import sys
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from ui.qt.main_window import MainWindow

OUT_DIR = ROOT / "docs" / "screenshots"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def grab(widget, name: str, app: QApplication):
    widget.update()
    app.processEvents()
    app.processEvents()
    if hasattr(widget, "repaint"):
        widget.repaint()
        app.processEvents()
    app.processEvents()
    pix = widget.grab()
    out = OUT_DIR / f"{name}.png"
    pix.save(str(out), "PNG")
    sz = out.stat().st_size / 1024
    print(f"[OK] {name}.png ({pix.width()}x{pix.height()}, {sz:.1f} KB)")


def settle(app, secs=1.0):
    end = time.time() + secs
    while time.time() < end:
        app.processEvents()
        time.sleep(0.02)


def capture(window: MainWindow, app: QApplication):
    window.show()
    window.resize(1280, 800)
    settle(app, 1.5)

    # 1. Initial 6-player empty table
    grab(window, "01_main_6player_empty", app)

    # 2. Start a hand
    try:
        window._on_new_game()
        settle(app, 3.0)
        grab(window, "02_main_in_game_preflop", app)
    except Exception as e:
        print(f"[WARN] new_game: {e}")

    # 3. Switch to 9-player
    try:
        window._switch_table(9)
        settle(app, 1.0)
        grab(window, "03_main_9player", app)
    except Exception as e:
        print(f"[WARN] switch table: {e}")

    # Back to 6 with a hand in progress for the main hero view
    try:
        window._switch_table(6)
        window._on_new_game()
        settle(app, 3.0)
        grab(window, "04_main_hero_active", app)
    except Exception as e:
        print(f"[WARN] back to 6: {e}")

    print(f"\n[INFO] Screenshots saved to: {OUT_DIR.relative_to(ROOT)}/")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = MainWindow()
    window.resize(1280, 800)
    capture(window, app)

    window.close()
    app.quit()


if __name__ == "__main__":
    main()
