"""Simple JSON-based configuration manager."""
import json
from pathlib import Path

CONFIG_PATH = Path("config/settings.json")

_DEFAULTS = {
    "num_players": 6,
    "stack_bb": 100,
    "sb_amount": 5,
    "bb_amount": 10,
    "gto_hints_enabled": True,
}


def load_settings() -> dict:
    """Load settings from JSON file, falling back to defaults."""
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
            merged = {**_DEFAULTS, **saved}
            return merged
        except (json.JSONDecodeError, OSError):
            pass
    return dict(_DEFAULTS)


def save_settings(settings: dict):
    """Save settings to JSON file."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def get_default(key: str):
    return _DEFAULTS.get(key)
