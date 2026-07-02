"""Verify that all image / link refs in the rendered README actually resolve."""
import urllib.request
import urllib.error

BASE = "https://raw.githubusercontent.com/haowenzheng-art/poker-gto-trainer/main/"

# Image refs in README
imgs = [
    "docs/screenshots/01_main_6player_empty.png",
    "docs/screenshots/02_main_in_game_preflop.png",
    "docs/screenshots/03_main_9player.png",
    "docs/screenshots/04_main_hero_active.png",
]

print(f"{'STATUS':<8} {'SIZE':<12} FILENAME")
print("-" * 60)
for rel in imgs:
    url = BASE + rel
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=10) as r:
            print(f"{r.status:<8} {r.headers.get('Content-Length', '?'):<12} {rel}")
    except urllib.error.HTTPError as e:
        print(f"{e.code:<8} {'?':<12} {rel}  (HTTP error)")
    except Exception as e:
        print(f"ERR      {type(e).__name__:<12} {rel}")
