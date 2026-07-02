"""Tests for scenario generator (Phase 2+3)."""
import json
import os
import tempfile
import pytest

from solver.scenario_generator import (
    generate_open_raise_scenarios,
    generate_vs_raise_scenarios,
    generate_bb_defense_scenarios,
    generate_sb_defense_scenarios,
    generate_vs_3bet_scenarios,
    generate_4bet_scenarios,
    generate_squeeze_scenarios,
    generate_cold_4bet_scenarios,
    generate_iso_raise_scenarios,
    generate_all_scenarios,
    export_scenarios,
    load_scenarios,
    scenario_summary,
    Scenario,
)


class TestOpenRaise:
    def test_6max(self):
        scenarios = generate_open_raise_scenarios(num_players=6)
        assert len(scenarios) == 15  # 5 positions x 3 depths

    def test_2max(self):
        scenarios = generate_open_raise_scenarios(num_players=2)
        assert len(scenarios) == 3  # BTN x 3 depths

    def test_no_bb(self):
        scenarios = generate_open_raise_scenarios(num_players=6, stack_depths=["100bb"])
        assert all(s.position != "BB" for s in scenarios)

    def test_priority(self):
        scenarios = generate_open_raise_scenarios(num_players=6, stack_depths=["100bb"])
        assert all(s.priority == 10 for s in scenarios)

    def test_output_subdir(self):
        scenarios = generate_open_raise_scenarios(num_players=6, stack_depths=["100bb"])
        for s in scenarios:
            assert s.output_subdir() == "open"


class TestVsRaise:
    def test_6max(self):
        scenarios = generate_vs_raise_scenarios(num_players=6)
        assert len(scenarios) > 0

    def test_position_order(self):
        scenarios = generate_vs_raise_scenarios(num_players=6, stack_depths=["100bb"])
        for s in scenarios:
            assert s.position != s.raiser_position


class TestVs3bet:
    def test_100bb(self):
        scenarios = generate_vs_3bet_scenarios(num_players=6, stack_depths=["100bb"])
        assert len(scenarios) > 0
        for s in scenarios:
            assert s.scenario_type == "vs_3bet"
            assert s.three_bet_position != ""
            assert s.three_bet_size_bb > 0

    def test_100bb_has_multiple_sizes(self):
        scenarios = generate_vs_3bet_scenarios(num_players=6, stack_depths=["100bb"])
        sizes = set(s.three_bet_size_bb for s in scenarios)
        assert len(sizes) > 1  # should have 3x, 3.5x, 4x

    def test_250bb_fewer_sizes(self):
        scenarios_100 = generate_vs_3bet_scenarios(num_players=6, stack_depths=["100bb"])
        scenarios_250 = generate_vs_3bet_scenarios(num_players=6, stack_depths=["250bb"])
        assert len(scenarios_250) < len(scenarios_100)

    def test_output_subdir(self):
        scenarios = generate_vs_3bet_scenarios(num_players=6, stack_depths=["100bb"])
        for s in scenarios:
            assert s.output_subdir() == "vs_3bet"


class Test4bet:
    def test_100bb(self):
        scenarios = generate_4bet_scenarios(num_players=6, stack_depths=["100bb"])
        assert len(scenarios) > 0
        for s in scenarios:
            assert s.scenario_type == "4bet"
            assert s.four_bet_position != ""
            assert s.four_bet_size_bb > 0

    def test_output_subdir(self):
        scenarios = generate_4bet_scenarios(num_players=6, stack_depths=["100bb"])
        for s in scenarios:
            assert s.output_subdir() == "4bet"


class TestSqueeze:
    def test_100bb(self):
        scenarios = generate_squeeze_scenarios(num_players=6, stack_depths=["100bb"])
        assert len(scenarios) > 0
        for s in scenarios:
            assert s.scenario_type == "squeeze"
            assert s.opener_position != ""

    def test_output_subdir(self):
        scenarios = generate_squeeze_scenarios(num_players=6, stack_depths=["100bb"])
        for s in scenarios:
            assert s.output_subdir() == "special"


class TestCold4bet:
    def test_100bb_only(self):
        scenarios = generate_cold_4bet_scenarios(num_players=6)
        assert len(scenarios) > 0
        for s in scenarios:
            assert s.stack_depth == "100bb"
            assert s.scenario_type == "cold_4bet"


class TestBBDefense:
    def test_varying_sizes_100bb(self):
        scenarios = generate_bb_defense_scenarios(stack_depths=["100bb"])
        sizes = set(s.raise_size_bb for s in scenarios)
        assert len(sizes) > 1  # should have 2.0, 2.5, 3.0, 3.5, 4.0

    def test_250bb_fewer_sizes(self):
        scenarios_100 = generate_bb_defense_scenarios(stack_depths=["100bb"])
        scenarios_250 = generate_bb_defense_scenarios(stack_depths=["250bb"])
        sizes_100 = set(s.raise_size_bb for s in scenarios_100)
        sizes_250 = set(s.raise_size_bb for s in scenarios_250)
        assert len(sizes_250) < len(sizes_100)


class TestSBDefense:
    def test_includes_complete(self):
        scenarios = generate_sb_defense_scenarios(stack_depths=["100bb"])
        complete = [s for s in scenarios if s.raiser_position == ""]
        assert len(complete) > 0

    def test_varying_sizes(self):
        scenarios = generate_sb_defense_scenarios(stack_depths=["100bb"])
        sizes = set(s.raise_size_bb for s in scenarios if s.raiser_position)
        assert len(sizes) > 1


class TestIsoRaise:
    def test_100bb(self):
        scenarios = generate_iso_raise_scenarios(num_players=6)
        assert len(scenarios) > 0


class TestAllScenarios:
    def test_total_count(self):
        scenarios = generate_all_scenarios(num_players=6)
        assert len(scenarios) > 200  # Phase 3 target

    def test_sorted_by_priority(self):
        scenarios = generate_all_scenarios(num_players=6, stack_depths=["100bb"])
        for i in range(len(scenarios) - 1):
            assert scenarios[i].priority >= scenarios[i + 1].priority

    def test_all_types_present(self):
        scenarios = generate_all_scenarios(num_players=6, stack_depths=["100bb"])
        types = {s.scenario_type for s in scenarios}
        assert "open_raise" in types
        assert "vs_raise" in types
        assert "vs_3bet" in types
        assert "4bet" in types
        assert "bb_defense" in types
        assert "sb_defense" in types

    def test_export_and_load(self):
        scenarios = generate_all_scenarios(num_players=6, stack_depths=["100bb"])
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "scenarios.json")
            export_scenarios(scenarios, filepath)
            loaded = load_scenarios(filepath)
            assert len(loaded) == len(scenarios)

    def test_scenario_summary(self):
        scenarios = generate_all_scenarios(num_players=6)
        summary = scenario_summary(scenarios)
        assert summary["total"] > 0
        assert len(summary["by_type"]) > 5

    def test_100bb_count(self):
        scenarios_6p = generate_all_scenarios(num_players=6, stack_depths=["100bb"])
        scenarios_9p = generate_all_scenarios(num_players=9, stack_depths=["100bb"])
        # 6max has fewer positions, so fewer combos
        assert len(scenarios_6p) >= 100
        # 9max should hit 200+
        assert len(scenarios_9p) >= 200

    def test_250bb_count(self):
        scenarios_250 = generate_all_scenarios(num_players=6, stack_depths=["250bb"])
        assert len(scenarios_250) >= 50

    def test_400bb_count(self):
        scenarios_400 = generate_all_scenarios(num_players=6, stack_depths=["400bb"])
        assert len(scenarios_400) >= 30
