# Screenshot Gallery — verification

## Files in this directory

| File | Size (px) | Bytes | Theme sampled |
|------|-----------|-------|---------------|
| `01_main_6player_empty.png` | 1280×800 | 70,726 | green felt table, dark menu (RGB 26,87,69 center / 22,33,62 corner) |
| `02_main_in_game_preflop.png` | 1280×800 | 85,029 | with dealt cards & GTO panel active |
| `03_main_9player.png` | 1280×800 | 85,925 | 9-Max ring-game layout |
| `04_main_hero_active.png` | 1280×800 | 85,501 | hero's turn mid-hand with full GTO panel |

All screenshots are rendered by `scripts/capture_screenshots.py` using PyQt6's
**offscreen platform** — runs headless, no display required, suitable for CI.

## Live verification

All 4 files return HTTP 200 from the GitHub raw CDN:

```
$ python scripts/verify_assets.py
STATUS   SIZE         FILENAME
------------------------------------------------------------
200      70726        docs/screenshots/01_main_6player_empty.png
200      85029        docs/screenshots/02_main_in_game_preflop.png
200      85925        docs/screenshots/03_main_9player.png
200      85501        docs/screenshots/04_main_hero_active.png
```

## Re-capture locally

```bash
python scripts/capture_screenshots.py   # writes fresh PNGs here
python scripts/verify_assets.py         # verify they render correctly
```
