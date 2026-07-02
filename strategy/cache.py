"""Strategy cache with LRU eviction and disk persistence."""
import json
import os
import time
from strategy.format import StrategyResult


class StrategyCache:
    """In-memory LRU cache with optional disk backing."""

    def __init__(self, max_entries: int = 50, disk_dir: str | None = None):
        self.max_entries = max_entries
        self.disk_dir = disk_dir
        self._cache: dict[str, tuple[StrategyResult, float]] = {}  # key -> (result, access_time)

    def get(self, key: str) -> StrategyResult | None:
        if key in self._cache:
            result, _ = self._cache[key]
            self._cache[key] = (result, time.time())
            return result

        # Try disk
        if self.disk_dir:
            disk_result = self._load_from_disk(key)
            if disk_result:
                self._put(key, disk_result)
                return disk_result

        return None

    def put(self, key: str, result: StrategyResult):
        self._put(key, result)
        # Write to disk
        if self.disk_dir:
            self._save_to_disk(key, result)

    def _put(self, key: str, result: StrategyResult):
        self._cache[key] = (result, time.time())
        if len(self._cache) > self.max_entries:
            self._evict()

    def _evict(self):
        # Remove oldest entry
        oldest_key = min(self._cache, key=lambda k: self._cache[k][1])
        del self._cache[oldest_key]

    def clear(self):
        self._cache.clear()

    def size(self) -> int:
        return len(self._cache)

    def _disk_path(self, key: str) -> str:
        safe_key = key.replace("/", "_").replace("\\", "_")
        return os.path.join(self.disk_dir, f"{safe_key}.json")

    def _save_to_disk(self, key: str, result: StrategyResult):
        os.makedirs(self.disk_dir, exist_ok=True)
        path = self._disk_path(key)
        with open(path, 'w') as f:
            json.dump(result.to_dict(), f)

    def _load_from_disk(self, key: str) -> StrategyResult | None:
        path = self._disk_path(key)
        if os.path.exists(path):
            try:
                with open(path) as f:
                    return StrategyResult.from_dict(json.load(f))
            except (json.JSONDecodeError, KeyError):
                return None
        return None

    def preload_directory(self, directory: str):
        """Load all strategy JSON files from a directory into cache."""
        if not os.path.isdir(directory):
            return
        for fname in os.listdir(directory):
            if fname.endswith('.json'):
                path = os.path.join(directory, fname)
                try:
                    with open(path) as f:
                        result = StrategyResult.from_dict(json.load(f))
                    key = fname.replace('.json', '')
                    self._put(key, result)
                except (json.JSONDecodeError, KeyError):
                    continue

    def stats(self) -> dict:
        """Return cache statistics."""
        return {
            "size": len(self._cache),
            "max_entries": self.max_entries,
        }
