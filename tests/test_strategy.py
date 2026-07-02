"""Tests for Phase 2+3 strategy format, cache, and loader."""
import json
import os
import tempfile
import pytest

from strategy.format import (
    StrategyResult, StrategyMetadata, HandStrategy, RaiseSize,
    ALL_HANDS, RANKS,
)
from strategy.cache import StrategyCache


class TestAllHands:
    def test_169_hands(self):
        assert len(ALL_HANDS) == 169

    def test_13_pairs(self):
        pairs = [h for h in ALL_HANDS if len(h) == 2]
        assert len(pairs) == 13

    def test_78_suited(self):
        suited = [h for h in ALL_HANDS if h.endswith('s') and len(h) == 3]
        assert len(suited) == 78

    def test_78_offsuit(self):
        offsuit = [h for h in ALL_HANDS if h.endswith('o') and len(h) == 3]
        assert len(offsuit) == 78

    def test_no_duplicates(self):
        assert len(set(ALL_HANDS)) == 169

    def test_contains_key_hands(self):
        assert "AA" in ALL_HANDS
        assert "AKs" in ALL_HANDS
        assert "AKo" in ALL_HANDS
        assert "72o" in ALL_HANDS
        assert "32o" in ALL_HANDS


class TestHandStrategy:
    def test_dominant_action(self):
        hs = HandStrategy(actions={"raise": 0.8, "call": 0.2, "fold": 0.0})
        assert hs.dominant_action() == "raise"

    def test_dominant_fold(self):
        hs = HandStrategy(actions={"raise": 0.0, "call": 0.0, "fold": 1.0})
        assert hs.dominant_action() == "fold"

    def test_validate_ok(self):
        hs = HandStrategy(actions={"raise": 0.7, "call": 0.3, "fold": 0.0})
        assert hs.validate() == []

    def test_validate_bad_sum(self):
        hs = HandStrategy(actions={"raise": 0.5, "call": 0.3, "fold": 0.0})
        errors = hs.validate()
        assert any("sum" in e for e in errors)

    def test_validate_negative(self):
        hs = HandStrategy(actions={"raise": -0.1, "call": 1.1, "fold": 0.0})
        errors = hs.validate()
        assert len(errors) > 0

    def test_is_mixed(self):
        hs = HandStrategy(actions={"raise": 0.6, "call": 0.4, "fold": 0.0}, is_mixed=True)
        assert hs.is_mixed


class TestStrategyResult:
    def _make_result(self) -> StrategyResult:
        return StrategyResult(
            metadata=StrategyMetadata(
                stack_depth="100bb", num_players=6, position="CO",
                scenario="open_raise", solver="fallback",
            ),
            strategy={
                "AA": HandStrategy(actions={"raise": 1.0, "call": 0.0, "fold": 0.0}, ev=0.85),
                "AKs": HandStrategy(actions={"raise": 0.85, "call": 0.15, "fold": 0.0}, ev=0.65, is_mixed=True),
                "72o": HandStrategy(actions={"raise": 0.0, "call": 0.0, "fold": 1.0}, ev=0.15),
            },
            raise_size=RaiseSize(min=20, max=40, default=25),
        )

    def test_get_hand(self):
        r = self._make_result()
        assert r.get_hand("AA") is not None
        assert r.get_hand("XX") is None

    def test_get_action(self):
        r = self._make_result()
        assert r.get_action("AA") == "raise"
        assert r.get_action("72o") == "fold"
        assert r.get_action("XX") == "fold"

    def test_get_action_freq(self):
        r = self._make_result()
        assert r.get_action_freq("AKs", "raise") == 0.85
        assert r.get_action_freq("AKs", "fold") == 0.0
        assert r.get_action_freq("XX", "raise") == 0.0

    def test_to_dict_roundtrip(self):
        r = self._make_result()
        d = r.to_dict()
        r2 = StrategyResult.from_dict(d)
        assert r2.metadata.position == "CO"
        assert r2.metadata.stack_depth == "100bb"
        assert r2.get_action("AA") == "raise"
        assert r2.raise_size.default == 25

    def test_json_roundtrip(self):
        r = self._make_result()
        d = r.to_dict()
        s = json.dumps(d)
        r2 = StrategyResult.from_dict(json.loads(s))
        assert r2.get_action("72o") == "fold"

    def test_hand_count(self):
        r = self._make_result()
        assert r.hand_count() == 3


class TestStrategyCache:
    def test_put_and_get(self):
        cache = StrategyCache(max_entries=10)
        r = StrategyResult(
            metadata=StrategyMetadata(position="CO"),
            strategy={"AA": HandStrategy(actions={"raise": 1.0})},
        )
        cache.put("test_key", r)
        assert cache.get("test_key") is not None
        assert cache.get("test_key").get_action("AA") == "raise"

    def test_miss(self):
        cache = StrategyCache()
        assert cache.get("nonexistent") is None

    def test_eviction(self):
        cache = StrategyCache(max_entries=2)
        cache.put("a", StrategyResult())
        cache.put("b", StrategyResult())
        cache.put("c", StrategyResult())
        assert cache.size() <= 2

    def test_disk_persistence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = StrategyCache(max_entries=10, disk_dir=tmpdir)
            r = StrategyResult(
                metadata=StrategyMetadata(position="BTN"),
                strategy={"KK": HandStrategy(actions={"raise": 1.0})},
            )
            cache.put("disk_test", r)

            cache2 = StrategyCache(max_entries=10, disk_dir=tmpdir)
            result = cache2.get("disk_test")
            assert result is not None
            assert result.get_action("KK") == "raise"

    def test_clear(self):
        cache = StrategyCache()
        cache.put("a", StrategyResult())
        cache.clear()
        assert cache.size() == 0


class TestPostflopFormat:
    def test_postflop_metadata_roundtrip(self):
        r = StrategyResult(
            metadata=StrategyMetadata(
                stack_depth="100bb", street="flop",
                board=["As", "Kd", "7s"], scenario="postflop",
                pot_type="srp", is_ip=True,
                position_ip="BTN", position_oop="BB",
                spr_category="mid", board_texture="semi_wet",
                range_advantage=0.58, nut_advantage=0.62,
            ),
            strategy={
                "AA": HandStrategy(actions={"check": 0.10, "bet_75": 0.60, "bet_100": 0.30}, ev=0.92, combo_count=3),
            },
            raise_size=RaiseSize(min=18, max=55, default=27, bet_sizes=[0.33, 0.5, 0.75, 1.0]),
        )
        d = r.to_dict()
        r2 = StrategyResult.from_dict(d)
        assert r2.metadata.pot_type == "srp"
        assert r2.metadata.is_ip is True
        assert r2.metadata.range_advantage == 0.58
        assert r2.metadata.nut_advantage == 0.62
        assert r2.metadata.board_texture == "semi_wet"
        assert r2.get_action("AA") == "bet_75"
        assert r2.strategy["AA"].combo_count == 3
        assert r2.raise_size.bet_sizes == [0.33, 0.5, 0.75, 1.0]

    def test_preflop_backward_compat(self):
        """Existing preflop files deserialize correctly with new fields."""
        r = StrategyResult(
            metadata=StrategyMetadata(position="CO", scenario="open_raise"),
            strategy={
                "AA": HandStrategy(actions={"raise": 1.0}, ev=0.85),
            },
            raise_size=RaiseSize(min=20, max=40, default=25),
        )
        d = r.to_dict()
        r2 = StrategyResult.from_dict(d)
        assert r2.metadata.pot_type == ""
        assert r2.metadata.is_ip is None
        assert r2.metadata.range_advantage == 0.0
        assert r2.strategy["AA"].combo_count == 0
        assert r2.raise_size.bet_sizes == []

    def test_combo_count_in_serialization(self):
        hs = HandStrategy(actions={"check": 0.5, "bet_50": 0.5}, ev=0.6, combo_count=6)
        r = StrategyResult(
            metadata=StrategyMetadata(street="flop", board=["8s", "5d", "2c"]),
            strategy={"AA": hs},
        )
        d = r.to_dict()
        assert d["strategy"]["AA"]["combo_count"] == 6
        r2 = StrategyResult.from_dict(d)
        assert r2.strategy["AA"].combo_count == 6
