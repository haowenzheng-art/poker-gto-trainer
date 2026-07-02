# Screenshots & UI Walkthrough

All screenshots below are captured automatically by `scripts/capture_screenshots.py`
using PyQt6's offscreen platform — no display server required, so the same script
runs in CI on every release.

Source files: `docs/screenshots/*.png`

---

## 1. `01_main_6player_empty.png` — Landing view, 6-Max table

The first thing users see on launch:

- **Top bar**: menu (`File · Settings · View`) + table selector (`6-Max / 9-Max`) + stack-depth combobox.
- **Center**: green felt table with six seats arranged in an ellipse.
  - Hero (you) is at the bottom — labelled "Hero" in the seat card.
  - Five bot seats in clockwise order, named by position (UTG / MP / CO / BTN / SB / BB depending on rotation).
- **Right side**: GTO hints panel — empty until first decision.
- **Bottom**: action row with `Fold / Check / Call / Raise / All-In` buttons + bet-size slider.
- **Status bar**: "Ready" — turns green to "Game in progress" on `Ctrl+N`.

![Empty 6-Max table](screenshots/01_main_6player_empty.png)

---

## 2. `02_main_in_game_preflop.png` — In-game, preflop

A hand has just started:

- **Hole cards** appear next to your seat (white cards with red/black suits depending on rank).
- **Bot seats** receive their cards staggered — animated by `_deal_next_card` QTimer.
- **GTO hints panel** shows the recommended action with mixed-% bars (e.g. `Raise 70% / Call 30%`).
- **EV comparison** shows the GTO play EV and a placeholder for the user's EV once they act.
- **Action buttons** are enabled; shortcut keys `F C R A 1 2 3 4 5 6` light up tooltips.
- **Status bar**: "Game in progress" in green.

![In-game preflop](screenshots/02_main_in_game_preflop.png)

---

## 3. `03_main_9player.png` — 9-Max ring game

Same application, just one toggle away:

- Nine seats around a slightly more elliptical table (more vertical space).
- Eight bot seats + Hero, all positioned clockwise from the button.
- Same GTO hints panel and action row — UI scales automatically via `TableSurface._update_layout`.

![9-Max table](screenshots/03_main_9player.png)

---

## 4. `04_main_hero_active.png` — Hero's turn mid-hand

The most teaching-critical moment:

- **Hero's cards** are face-up in the seat card.
- **Public board** is empty (still preflop) but the seat faces are highlighted.
- **GTO panel** is fully populated with the recommended action, the hand tier ("AKo — big slick"), and an EV comparison slider.
- **Bet-size slider** has 6 quick-pick chips (1/2 pot · 2/3 pot · pot · 1.5× pot · 2× pot · custom).
- **Recent decision log** shows what the bots have already done this street (fold icons + chip amounts).

![Hero active](screenshots/04_main_hero_active.png)

---

## How these were captured

```bash
# Install dependencies
pip install -r requirements.txt

# Generates docs/screenshots/*.png using Qt's offscreen platform
python scripts/capture_screenshots.py
```

The script:

1. Sets `QT_QPA_PLATFORM=offscreen` so Qt paints to memory, not a display.
2. Creates a `MainWindow` and forces a hand in progress.
3. Switches between 6-Max and 9-Max.
4. Calls `widget.grab()` on each state and writes a 1280×800 PNG.

This is run in CI as a regression check — if the UI breaks, no PNG is produced.

---

## What's *not* shown in static screenshots

The following are interactive and animate in the live app:

- Card deal animation (cards fly from deck to seats over ~150ms each)
- Chip-bet animation (chip stacks shift toward pot)
- Winner-highlight glow on the seat that took the pot
- Fold animation (cards slide to muck, seat dims)
- Sound effects (deal, chip place, call, raise, all-in, win, lose, etc.) on the relevant actions
- Mouse-driven card flip / hover state

For an animated demo, run `python main.py` locally.
