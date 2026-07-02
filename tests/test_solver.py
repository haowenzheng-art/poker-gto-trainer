"""Tests for solver runner, interface, export, validator, and batch solver (Phase 2+3+4)."""
import json
import os
import tempfile
import pytest
import random

from solver.solver_runner import (
    solve_preflop_open, solve_preflop_vs_raise, solve_preflop_vs_3bet,
    solve_preflop_4bet, solve_preflop_squeeze, solve_postflop,
    find_texas_solver, _hand_from_name, _combo_count,
)
from solver.solver_interface import SolverInterface
from solver.strategy_export import export_json, import_json, export_csv, export_summary
from solver.strategy_validator import StrategyValidator
from solver.batch_solver import BatchSolver, _output_path, _format_time
from strategy.format import (
    StrategyResult, StrategyMetadata, HandStrategy, RaiseSize, ALL_HANDS,
)
from solver.scenario_generator import Scenario
from solver.postflop_scenario_generator import (
    PostflopScenario, generate_postflop_scenarios,
    postflop_scenario_summary,
)


class TestSolverRunner:
    def test_hand_from_name_pair(self):
        hand = _hand_from_name("AA")
        assert hand is not None
        assert len(hand) == 2

    def test_hand_from_name_suited(self):
        hand = _hand_from_name("AKs")
        assert hand is not None

    def test_hand_from_name_offsuit(self):
        hand = _hand_from_name("AKo")
        assert hand is not None

    def test_solve_preflop_open(self):
        random.seed(42)
        result = solve_preflop_open("CO", num_players=6, stack_bb=100, simulations=50)
        assert isinstance(result, StrategyResult)
        assert result.metadata.position == "CO"
        assert result.metadata.scenario == "open_raise"
        assert result.hand_count() > 0

    def test_solve_preflop_aa_always_raises(self):
        random.seed(42)
        result = solve_preflop_open("CO", num_players=6, stack_bb=100, simulations=50)
        aa = result.get_hand("AA")
        assert aa is not None
        assert aa.dominant_action() == "raise"

    def test_solve_preflop_72o_folds(self):
        random.seed(42)
        result = solve_preflop_open("UTG", num_players=9, stack_bb=100, simulations=50)
        hand = result.get_hand("72o")
        assert hand is not None
        assert hand.dominant_action() == "fold"

    def test_solve_preflop_vs_raise(self):
        random.seed(42)
        result = solve_preflop_vs_raise(
            "BTN", num_players=6, stack_bb=100,
            raiser_position="CO", raise_size_bb=3.0,
            simulations=50,
        )
        assert result.metadata.scenario == "vs_raise"

    def test_solve_preflop_vs_3bet(self):
        random.seed(42)
        result = solve_preflop_vs_3bet(
            "CO", num_players=6, stack_bb=100,
            three_bet_position="BTN", three_bet_size_bb=10.5,
            simulations=50,
        )
        assert result.metadata.scenario == "vs_3bet"
        assert result.hand_count() > 0
        # AA should 4bet or call, never fold
        aa = result.get_hand("AA")
        assert aa is not None
        assert aa.actions.get("fold", 0.0) < 0.01

    def test_solve_preflop_4bet(self):
        random.seed(42)
        result = solve_preflop_4bet(
            "BTN", num_players=6, stack_bb=100,
            opener_position="CO", four_bet_size_bb=25.0,
            three_bet_size_bb=10.5, simulations=50,
        )
        assert result.metadata.scenario == "4bet"
        assert result.hand_count() > 0
        # AA should 5bet
        aa = result.get_hand("AA")
        assert aa is not None
        assert aa.dominant_action() == "5bet"

    def test_solve_preflop_squeeze(self):
        random.seed(42)
        result = solve_preflop_squeeze(
            "BTN", num_players=6, stack_bb=100,
            opener_position="LJ", caller_position="CO",
            simulations=50,
        )
        assert result.metadata.scenario == "squeeze"
        assert result.hand_count() > 0

    def test_solve_postflop(self):
        random.seed(42)
        result = solve_postflop(
            board=["As", "Kd", "7s"], pot=100, effective_stack=900,
            simulations=50,
        )
        assert result.metadata.street == "flop"

    def test_raise_size_default(self):
        random.seed(42)
        result = solve_preflop_open("CO", num_players=6, stack_bb=100, simulations=50)
        assert result.raise_size.default > 0

    def test_stack_depths(self):
        random.seed(42)
        for stack_bb in [100, 250, 400]:
            result = solve_preflop_open("CO", num_players=6, stack_bb=stack_bb, simulations=50)
            assert f"{stack_bb}bb" == result.metadata.stack_depth


class TestSolverInterface:
    def test_interface_uses_fallback(self):
        solver = SolverInterface(use_cache=False)
        assert solver.solver_name() == "fallback"

    def test_solve_preflop_via_interface(self):
        random.seed(42)
        solver = SolverInterface(use_cache=False, fallback_simulations=50)
        result = solver.solve_preflop("CO", num_players=6, stack_bb=100)
        assert result.hand_count() > 0


class TestStrategyExport:
    def _make_result(self) -> StrategyResult:
        return StrategyResult(
            metadata=StrategyMetadata(position="CO", scenario="open_raise",
                                       stack_depth="100bb", num_players=6),
            strategy={
                "AA": HandStrategy(actions={"raise": 1.0, "call": 0.0, "fold": 0.0}, ev=0.85),
                "AKs": HandStrategy(actions={"raise": 0.85, "call": 0.15, "fold": 0.0}, ev=0.65),
                "72o": HandStrategy(actions={"raise": 0.0, "call": 0.0, "fold": 1.0}, ev=0.15),
            },
            raise_size=RaiseSize(min=20, max=40, default=25),
        )

    def test_json_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = self._make_result()
            path = os.path.join(tmpdir, "test.json")
            export_json(result, path)
            loaded = import_json(path)
            assert loaded.get_action("AA") == "raise"

    def test_csv_export(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = self._make_result()
            path = os.path.join(tmpdir, "test.csv")
            export_csv(result, path)
            assert os.path.exists(path)


class TestStrategyValidator:
    def _make_valid_result(self) -> StrategyResult:
        return StrategyResult(
            metadata=StrategyMetadata(position="CO", scenario="open_raise",
                                       stack_depth="100bb"),
            strategy={
                "AA": HandStrategy(actions={"raise": 1.0, "call": 0.0, "fold": 0.0}, ev=0.85),
                "AKs": HandStrategy(actions={"raise": 0.85, "call": 0.15, "fold": 0.0}, ev=0.65),
                "72o": HandStrategy(actions={"raise": 0.0, "call": 0.0, "fold": 1.0}, ev=0.15),
                "KK": HandStrategy(actions={"raise": 1.0, "call": 0.0, "fold": 0.0}, ev=0.82),
                "QQ": HandStrategy(actions={"raise": 1.0, "call": 0.0, "fold": 0.0}, ev=0.78),
                "JJ": HandStrategy(actions={"raise": 0.9, "call": 0.1, "fold": 0.0}, ev=0.72),
                "TT": HandStrategy(actions={"raise": 0.8, "call": 0.2, "fold": 0.0}, ev=0.68),
                "AKo": HandStrategy(actions={"raise": 0.9, "call": 0.1, "fold": 0.0}, ev=0.62),
            },
        )

    def test_valid_strategy_passes(self):
        result = self._make_valid_result()
        validator = StrategyValidator()
        report = validator.validate(result)
        assert report.is_valid or len(report.errors()) == 0

    def test_bad_probability_sum_fails(self):
        result = StrategyResult(
            metadata=StrategyMetadata(scenario="open_raise", position="CO"),
            strategy={
                "AA": HandStrategy(actions={"raise": 0.5, "call": 0.2, "fold": 0.0}, ev=0.85),
            },
        )
        validator = StrategyValidator()
        report = validator.validate(result)
        assert any("sum" in i.message for i in report.issues if i.severity == "error")

    def test_aa_folding_is_error(self):
        result = StrategyResult(
            metadata=StrategyMetadata(scenario="open_raise", position="CO"),
            strategy={
                "AA": HandStrategy(actions={"raise": 0.0, "call": 0.0, "fold": 1.0}, ev=0.85),
                "KK": HandStrategy(actions={"raise": 1.0, "fold": 0.0}, ev=0.82),
                "QQ": HandStrategy(actions={"raise": 1.0, "fold": 0.0}, ev=0.78),
                "JJ": HandStrategy(actions={"raise": 0.9, "call": 0.1, "fold": 0.0}, ev=0.72),
                "TT": HandStrategy(actions={"raise": 0.8, "call": 0.2, "fold": 0.0}, ev=0.68),
                "AKs": HandStrategy(actions={"raise": 1.0, "fold": 0.0}, ev=0.65),
                "AKo": HandStrategy(actions={"raise": 0.9, "call": 0.1, "fold": 0.0}, ev=0.62),
            },
        )
        validator = StrategyValidator()
        report = validator.validate(result)
        assert len(report.errors()) > 0

    def test_validate_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = self._make_valid_result()
            path = os.path.join(tmpdir, "test.json")
            export_json(result, path)
            validator = StrategyValidator()
            report = validator.validate_file(path)
            assert report.strategy_id != ""

    def test_validate_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = self._make_valid_result()
            path = os.path.join(tmpdir, "test.json")
            export_json(result, path)
            validator = StrategyValidator()
            reports = validator.validate_directory(tmpdir)
            assert len(reports) >= 1

    def test_vs_3bet_validator(self):
        """vs_3bet scenario should also not fold AA."""
        result = StrategyResult(
            metadata=StrategyMetadata(scenario="vs_3bet", position="CO"),
            strategy={
                "AA": HandStrategy(actions={"4bet": 0.8, "call": 0.2, "fold": 0.0}, ev=0.85),
            },
        )
        validator = StrategyValidator()
        report = validator.validate(result)
        # Should not have fold errors for AA
        aa_fold_errors = [i for i in report.issues if i.hand == "AA" and "fold" in i.message.lower()]
        assert len(aa_fold_errors) == 0


class TestBatchSolver:
    def test_output_path_with_subdir(self):
        scenario = Scenario(
            id="vs_3bet_co_vs_btn_105bb_100bb_6p",
            scenario_type="vs_3bet",
            stack_depth="100bb", position="CO", num_players=6,
        )
        path = _output_path(scenario, "data/preflop")
        assert "100bb" in path
        assert "vs_3bet" in path
        assert path.endswith(".json")

    def test_sequential_batch(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = Scenario(
                id="open_co_100bb_6p", scenario_type="open_raise",
                stack_depth="100bb", position="CO", num_players=6,
            )
            batch = BatchSolver(
                output_dir=tmpdir, max_workers=1, simulations=50,
                skip_existing=False, validate=False,
            )
            progress = batch.run([scenario])
            assert progress.completed == 1
            assert progress.failed == 0

    def test_skip_existing(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = Scenario(
                id="open_co_100bb_6p", scenario_type="open_raise",
                stack_depth="100bb", position="CO", num_players=6,
            )
            batch = BatchSolver(output_dir=tmpdir, simulations=50, skip_existing=True, validate=False)
            batch.run([scenario])

            batch2 = BatchSolver(output_dir=tmpdir, simulations=50, skip_existing=True, validate=False)
            progress2 = batch2.run([scenario])
            assert progress2.skipped == 1
            assert progress2.completed == 0

    def test_validation_pass(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = Scenario(
                id="open_co_100bb_6p", scenario_type="open_raise",
                stack_depth="100bb", position="CO", num_players=6,
            )
            batch = BatchSolver(
                output_dir=tmpdir, simulations=100, skip_existing=False, validate=True,
            )
            progress = batch.run([scenario])
            assert progress.validated_ok + progress.validated_fail > 0

    def test_index_generation(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = Scenario(
                id="open_co_100bb_6p", scenario_type="open_raise",
                stack_depth="100bb", position="CO", num_players=6,
            )
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50, skip_existing=False, validate=False,
            )
            batch.run([scenario])

            index_path = os.path.join(tmpdir, "100bb", "index.json")
            assert os.path.exists(index_path)
            with open(index_path) as f:
                index = json.load(f)
            assert index["total_strategies"] >= 1

    def test_multiple_scenario_types(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenarios = [
                Scenario(id="open_co_100bb_6p", scenario_type="open_raise",
                         stack_depth="100bb", position="CO", num_players=6),
                Scenario(id="vs_3bet_co_vs_btn_105bb_100bb_6p", scenario_type="vs_3bet",
                         stack_depth="100bb", position="CO", num_players=6,
                         three_bet_position="BTN", three_bet_size_bb=10.5),
                Scenario(id="4bet_btn_vs_co_25bb_100bb_6p", scenario_type="4bet",
                         stack_depth="100bb", position="BTN", num_players=6,
                         opener_position="CO", four_bet_size_bb=25.0,
                         three_bet_size_bb=10.5),
            ]
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50, skip_existing=False, validate=False,
            )
            progress = batch.run(scenarios)
            assert progress.completed == 3
            assert progress.failed == 0

    def test_format_time(self):
        assert _format_time(0) == "-"
        assert _format_time(30) == "30s"
        assert _format_time(90) == "1.5m"
        assert _format_time(7200) == "2.0h"


class TestBatchSolverWithNewTypes:
    def test_vs_3bet_batch(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = Scenario(
                id="vs_3bet_co_vs_btn_105bb_100bb_6p",
                scenario_type="vs_3bet",
                stack_depth="100bb", position="CO", num_players=6,
                three_bet_position="BTN", three_bet_size_bb=10.5,
            )
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50, skip_existing=False, validate=False,
            )
            progress = batch.run([scenario])
            assert progress.completed == 1

            # Verify output
            out_path = _output_path(scenario, tmpdir)
            result = import_json(out_path)
            assert result.metadata.scenario == "vs_3bet"

    def test_4bet_batch(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = Scenario(
                id="4bet_btn_vs_co_25bb_100bb_6p",
                scenario_type="4bet",
                stack_depth="100bb", position="BTN", num_players=6,
                opener_position="CO", four_bet_size_bb=25.0,
                three_bet_size_bb=10.5,
            )
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50, skip_existing=False, validate=False,
            )
            progress = batch.run([scenario])
            assert progress.completed == 1

    def test_squeeze_batch(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = Scenario(
                id="squeeze_btn_vs_lj_co_100bb_6p",
                scenario_type="squeeze",
                stack_depth="100bb", position="BTN", num_players=6,
                opener_position="LJ",
            )
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50, skip_existing=False, validate=False,
            )
            progress = batch.run([scenario])
            assert progress.completed == 1

    def test_cold_4bet_batch(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = Scenario(
                id="cold_4bet_bb_vs_lj_btn_100bb_6p",
                scenario_type="cold_4bet",
                stack_depth="100bb", position="BB", num_players=6,
                three_bet_position="BTN", three_bet_size_bb=10.5,
            )
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50, skip_existing=False, validate=False,
            )
            progress = batch.run([scenario])
            assert progress.completed == 1

    def test_bb_defense_varying_sizes(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenarios = [
                Scenario(id="bb_def_vs_lj_25bb_100bb_6p",
                         scenario_type="bb_defense",
                         stack_depth="100bb", position="BB", num_players=6,
                         raiser_position="LJ", raise_size_bb=2.5),
                Scenario(id="bb_def_vs_lj_35bb_100bb_6p",
                         scenario_type="bb_defense",
                         stack_depth="100bb", position="BB", num_players=6,
                         raiser_position="LJ", raise_size_bb=3.5),
            ]
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50, skip_existing=False, validate=False,
            )
            progress = batch.run(scenarios)
            assert progress.completed == 2


class TestPostflopSolver:
    def test_solve_postflop_ip(self):
        random.seed(42)
        result = solve_postflop(
            board=["As", "Kd", "7s"], pot=55, effective_stack=975,
            pot_type="srp", is_ip=True, simulations=50,
        )
        assert result.metadata.street == "flop"
        assert result.metadata.pot_type == "srp"
        assert result.metadata.is_ip is True
        assert result.hand_count() > 0
        # Check multi-size bet actions
        has_bet = any(
            any(k.startswith("bet_") for k in hs.actions)
            for hs in result.strategy.values()
        )
        assert has_bet

    def test_solve_postflop_oop(self):
        random.seed(42)
        result = solve_postflop(
            board=["As", "Kd", "7s"], pot=55, effective_stack=975,
            pot_type="srp", is_ip=False, simulations=50,
        )
        assert result.metadata.is_ip is False
        assert result.metadata.position == "BB"  # OOP

    def test_ip_oop_different_strategies(self):
        random.seed(42)
        ip = solve_postflop(
            board=["Qs", "Jd", "4c"], pot=55, effective_stack=975,
            is_ip=True, simulations=50,
        )
        random.seed(42)
        oop = solve_postflop(
            board=["Qs", "Jd", "4c"], pot=55, effective_stack=975,
            is_ip=False, simulations=50,
        )
        # IP and OOP should have different actions
        ip_actions = set()
        for hs in ip.strategy.values():
            ip_actions.update(hs.actions.keys())
        oop_actions = set()
        for hs in oop.strategy.values():
            oop_actions.update(hs.actions.keys())
        assert ip_actions != oop_actions

    def test_combo_count(self):
        # On AsKd7s board, AKs has 1 combo (As blocked, Ks free but only 1 remaining Ks for suited)
        board_set = set()
        from treys import Card
        for c in ["As", "Kd", "7s"]:
            board_set.add(Card.new(c))
        count = _combo_count("AKs", board_set)
        assert count < 4  # should be reduced

    def test_range_advantage(self):
        random.seed(42)
        result = solve_postflop(
            board=["As", "Kd", "7s"], pot=55, effective_stack=975,
            simulations=50,
        )
        assert 0.1 <= result.metadata.range_advantage <= 0.9
        assert 0.1 <= result.metadata.nut_advantage <= 0.9

    def test_board_texture_metadata(self):
        random.seed(42)
        result = solve_postflop(
            board=["As", "Kd", "2c"], pot=55, effective_stack=975,
            simulations=50,
        )
        assert result.metadata.board_texture in ("dry", "semi_wet", "wet")

    def test_premium_hand_protection_flop(self):
        random.seed(42)
        result = solve_postflop(
            board=["8s", "5d", "2c"], pot=55, effective_stack=975,
            simulations=50,
        )
        aa = result.get_hand("AA")
        assert aa is not None
        assert aa.actions.get("fold", 0.0) < 0.01

    def test_turn_street(self):
        random.seed(42)
        result = solve_postflop(
            board=["As", "Kd", "7s", "2c"], pot=80, effective_stack=920,
            simulations=50,
        )
        assert result.metadata.street == "turn"

    def test_bet_sizes_in_raise_size(self):
        random.seed(42)
        result = solve_postflop(
            board=["As", "Kd", "7s"], pot=55, effective_stack=975,
            simulations=50,
        )
        assert len(result.raise_size.bet_sizes) > 0


class TestPostflopValidator:
    def _make_valid_postflop(self) -> StrategyResult:
        return StrategyResult(
            metadata=StrategyMetadata(
                stack_depth="100bb", street="flop",
                board=["8s", "5d", "2c"], scenario="postflop",
                pot_type="srp", is_ip=True,
                position_ip="BTN", position_oop="BB",
                board_texture="dry",
                range_advantage=0.55, nut_advantage=0.58,
            ),
            strategy={
                "AA": HandStrategy(actions={"check": 0.10, "bet_75": 0.50, "bet_100": 0.40}, ev=0.92, combo_count=6),
                "QQ": HandStrategy(actions={"check": 0.30, "bet_50": 0.50, "bet_75": 0.20}, ev=0.72, combo_count=6),
                "JJ": HandStrategy(actions={"check": 0.45, "bet_33": 0.30, "bet_50": 0.25}, ev=0.62, combo_count=6),
                "TT": HandStrategy(actions={"check": 0.60, "bet_50": 0.30, "bet_75": 0.10}, ev=0.68, combo_count=6),
                "T9s": HandStrategy(actions={"check": 0.50, "bet_33": 0.35, "bet_50": 0.15}, ev=0.52, is_mixed=True, combo_count=4),
                "43o": HandStrategy(actions={"check": 0.85, "bet_33": 0.15}, ev=0.18, combo_count=12),
            },
            raise_size=RaiseSize(min=18, max=55, default=27, bet_sizes=[0.33, 0.5, 0.75, 1.0]),
        )

    def test_valid_postflop_passes(self):
        result = self._make_valid_postflop()
        validator = StrategyValidator()
        report = validator.validate(result)
        assert report.is_valid or len(report.errors()) == 0

    def test_aa_folding_on_flop_is_error(self):
        result = StrategyResult(
            metadata=StrategyMetadata(
                street="flop", board=["8s", "5d", "2c"], scenario="postflop",
            ),
            strategy={
                "AA": HandStrategy(actions={"check": 0.0, "fold": 1.0}, ev=0.9, combo_count=6),
            },
        )
        validator = StrategyValidator()
        report = validator.validate(result)
        assert len(report.errors()) > 0

    def test_range_advantage_out_of_range(self):
        result = self._make_valid_postflop()
        result.metadata.range_advantage = 0.95
        validator = StrategyValidator()
        report = validator.validate(result)
        assert any("range" in i.message.lower() for i in report.issues)


class TestPostflopScenarioGenerator:
    def test_total_count(self):
        scenarios = generate_postflop_scenarios(stack_depths=["100bb", "250bb", "400bb"])
        assert len(scenarios) >= 530

    def test_100bb_count(self):
        scenarios = generate_postflop_scenarios(stack_depths=["100bb"])
        assert len(scenarios) >= 300

    def test_250bb_count(self):
        scenarios = generate_postflop_scenarios(stack_depths=["250bb"])
        assert len(scenarios) >= 150

    def test_400bb_count(self):
        scenarios = generate_postflop_scenarios(stack_depths=["400bb"])
        assert len(scenarios) >= 80

    def test_output_subdir_format(self):
        scenarios = generate_postflop_scenarios(stack_depths=["100bb"])
        for s in scenarios:
            parts = s.output_subdir().split("/")
            assert len(parts) == 3  # street/pot_type/texture_strength

    def test_ip_and_oop_both_present(self):
        scenarios = generate_postflop_scenarios(stack_depths=["100bb"])
        ip = [s for s in scenarios if s.is_ip]
        oop = [s for s in scenarios if not s.is_ip]
        assert len(ip) > 0
        assert len(oop) > 0

    def test_sorted_by_priority(self):
        scenarios = generate_postflop_scenarios(stack_depths=["100bb"])
        for i in range(len(scenarios) - 1):
            assert scenarios[i].priority >= scenarios[i + 1].priority

    def test_scenario_summary(self):
        scenarios = generate_postflop_scenarios(stack_depths=["100bb"])
        summary = postflop_scenario_summary(scenarios)
        assert summary["total"] > 0
        assert "srp" in summary["by_pot_type"]
        assert "100bb" in summary["by_depth"]


class TestPostflopBatchSolver:
    def test_single_postflop_scenario(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario = PostflopScenario(
                id="flop_srp_AK2_100bb_ip_BTNBB",
                stack_depth="100bb", street="flop",
                board=["As", "Kd", "2c"],
                pot_type="srp", pot_size=55, effective_stack=975,
                spr_category="high", is_ip=True,
                position_ip="BTN", position_oop="BB",
                is_aggressor=True,
                board_texture="dry", board_strength="high",
            )
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50,
                skip_existing=False, validate=True,
            )
            progress = batch.run([scenario])
            assert progress.completed == 1
            assert progress.failed == 0

    def test_postflop_output_path(self):
        scenario = PostflopScenario(
            id="flop_srp_AK2_100bb_ip_BTNBB",
            stack_depth="100bb", street="flop",
            board=["As", "Kd", "2c"],
            pot_type="srp", pot_size=55, effective_stack=975,
            spr_category="high", is_ip=True,
            position_ip="BTN", position_oop="BB",
            is_aggressor=True,
            board_texture="dry", board_strength="high",
        )
        path = _output_path(scenario, "data/postflop")
        assert "flop" in path
        assert "srp" in path
        assert path.endswith(".json")

    def test_mixed_batch(self):
        random.seed(42)
        with tempfile.TemporaryDirectory() as tmpdir:
            scenarios = [
                Scenario(id="open_co_100bb_6p", scenario_type="open_raise",
                         stack_depth="100bb", position="CO", num_players=6),
                PostflopScenario(
                    id="flop_srp_AK2_100bb_ip_BTNBB",
                    stack_depth="100bb", street="flop",
                    board=["As", "Kd", "2c"],
                    pot_type="srp", pot_size=55, effective_stack=975,
                    spr_category="high", is_ip=True,
                    position_ip="BTN", position_oop="BB",
                    is_aggressor=True,
                    board_texture="dry", board_strength="high",
                ),
            ]
            batch = BatchSolver(
                output_dir=tmpdir, simulations=50,
                skip_existing=False, validate=False,
            )
            progress = batch.run(scenarios)
            assert progress.completed == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
