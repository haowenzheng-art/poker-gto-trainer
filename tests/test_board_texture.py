"""Tests for board texture analyzer (Phase 4)."""
import pytest

from solver.board_texture import analyze_board, board_short_id


class TestAnalyzeBoard:
    def test_dry_high_board(self):
        t = analyze_board(["As", "Kd", "2c"])
        assert t.is_rainbow
        assert not t.is_monotone
        assert not t.is_two_tone
        assert not t.is_paired
        assert t.high_card_rank == 12  # A
        assert t.board_strength == "high"
        assert t.wetness_score < 0.4
        assert t.texture_category == "dry"

    def test_dry_low_board(self):
        t = analyze_board(["8s", "5d", "2c"])
        assert t.is_rainbow
        assert t.board_strength == "low"
        assert t.texture_category == "dry"

    def test_monotone_board(self):
        t = analyze_board(["As", "Ks", "Qs"])
        assert t.is_monotone
        assert not t.is_rainbow
        assert not t.is_two_tone
        assert t.wetness_score > 0.5
        assert t.texture_category == "wet"

    def test_two_tone_board(self):
        t = analyze_board(["As", "Ks", "7d"])
        assert t.is_two_tone
        assert not t.is_monotone
        assert not t.is_rainbow
        assert 0.15 <= t.wetness_score <= 0.7

    def test_paired_board(self):
        t = analyze_board(["As", "Ad", "5c"])
        assert t.is_paired
        assert not t.is_trip
        assert t.board_strength == "high"

    def test_trip_board(self):
        t = analyze_board(["As", "Ad", "Ac"])
        assert t.is_trip
        assert not t.is_paired  # trips are a separate category

    def test_wet_connected_board(self):
        t = analyze_board(["Js", "Ts", "9s"])
        assert t.is_monotone
        assert t.wetness_score > 0.5
        assert t.texture_category == "wet"

    def test_semi_wet_board(self):
        t = analyze_board(["Qs", "Js", "5d"])
        assert t.is_two_tone
        assert 0.2 <= t.wetness_score <= 0.7

    def test_mid_strength_board(self):
        t = analyze_board(["Qs", "Jd", "4c"])
        assert t.board_strength == "mid"

    def test_turn_board(self):
        t = analyze_board(["As", "Kd", "7s", "2c"])
        assert t.street == "turn"
        assert t.is_two_tone

    def test_river_board(self):
        t = analyze_board(["As", "Kd", "7c", "2h", "5d"])
        assert t.street == "river"
        assert t.is_two_tone  # 5 cards, 4 suits: at least one duplicate


class TestBoardShortId:
    def test_rainbow(self):
        assert board_short_id(["As", "Kd", "2c"]) == "AK2"

    def test_monotone(self):
        assert board_short_id(["As", "Ks", "Qs"]) == "AKQs"

    def test_two_tone(self):
        assert board_short_id(["As", "Ks", "7d"]) == "AK7s"
