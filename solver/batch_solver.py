"""Batch solver: parallel precomputation with progress tracking, validation, and indexing.

Runs all scenarios through the solver and saves results to disk.
Supports: parallel execution, retry, validation pass, directory structure,
index.json generation, and rich progress display.
"""
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field

from solver.scenario_generator import Scenario
from solver.postflop_scenario_generator import PostflopScenario
from solver.solver_runner import (
    solve_preflop_open, solve_preflop_vs_raise, solve_preflop_vs_3bet,
    solve_preflop_4bet, solve_preflop_squeeze, solve_postflop,
)
from solver.strategy_validator import StrategyValidator
from strategy.format import StrategyResult


@dataclass
class BatchProgress:
    """Track batch solving progress."""
    total: int = 0
    completed: int = 0
    failed: int = 0
    skipped: int = 0
    retried: int = 0
    validated_ok: int = 0
    validated_fail: int = 0
    start_time: float = 0.0
    current_id: str = ""
    errors: list[str] = field(default_factory=list)

    def elapsed(self) -> float:
        return time.time() - self.start_time if self.start_time else 0

    def eta_seconds(self) -> float:
        if self.completed == 0:
            return 0
        done = self.completed + self.failed + self.skipped
        remaining = self.total - done
        if remaining <= 0:
            return 0
        rate = done / self.elapsed()
        return remaining / rate if rate > 0 else 0

    def pct(self) -> float:
        if self.total == 0:
            return 0
        done = self.completed + self.failed + self.skipped
        return done / self.total * 100

    def summary(self) -> str:
        return (f"预计算进度: {self.completed + self.failed + self.skipped}/{self.total} "
                f"({self.pct():.1f}%) | "
                f"成功: {self.completed} | 失败: {self.failed} | 跳过: {self.skipped} | "
                f"ETA: {_format_time(self.eta_seconds())}")

    def short_summary(self) -> str:
        done = self.completed + self.failed + self.skipped
        return f"[{done}/{self.total}] ok={self.completed} fail={self.failed} skip={self.skipped}"


def _format_time(seconds: float) -> str:
    if seconds <= 0:
        return "-"
    if seconds < 60:
        return f"{seconds:.0f}s"
    if seconds < 3600:
        return f"{seconds/60:.1f}m"
    return f"{seconds/3600:.1f}h"


def _output_path(scenario, output_dir: str) -> str:
    """Get the output file path with subdirectory structure."""
    subdir = scenario.output_subdir()
    return os.path.join(output_dir, scenario.stack_depth, subdir, f"{scenario.id}.json")


def _solve_one(scenario, simulations: int = 300) -> StrategyResult:
    """Solve a single scenario (preflop or postflop)."""
    # Postflop scenario
    if isinstance(scenario, PostflopScenario):
        return solve_postflop(
            board=scenario.board,
            pot=scenario.pot_size,
            effective_stack=scenario.effective_stack,
            pot_type=scenario.pot_type,
            is_ip=scenario.is_ip,
            is_aggressor=scenario.is_aggressor,
            position_ip=scenario.position_ip,
            position_oop=scenario.position_oop,
            spr_category=scenario.spr_category,
            stack_depth=scenario.stack_depth,
            simulations=simulations,
        )

    # Preflop scenario
    stack_bb = int(scenario.stack_depth.replace("bb", ""))
    bb = scenario.bb

    if scenario.scenario_type == "open_raise":
        return solve_preflop_open(
            position=scenario.position, num_players=scenario.num_players,
            stack_bb=stack_bb, bb=bb, simulations=simulations,
        )
    elif scenario.scenario_type == "vs_raise":
        return solve_preflop_vs_raise(
            position=scenario.position, num_players=scenario.num_players,
            stack_bb=stack_bb, raiser_position=scenario.raiser_position,
            raise_size_bb=scenario.raise_size_bb, bb=bb, simulations=simulations,
        )
    elif scenario.scenario_type == "vs_3bet":
        return solve_preflop_vs_3bet(
            position=scenario.position, num_players=scenario.num_players,
            stack_bb=stack_bb, three_bet_position=scenario.three_bet_position,
            three_bet_size_bb=scenario.three_bet_size_bb, bb=bb, simulations=simulations,
        )
    elif scenario.scenario_type == "4bet":
        return solve_preflop_4bet(
            position=scenario.position, num_players=scenario.num_players,
            stack_bb=stack_bb, opener_position=scenario.opener_position,
            four_bet_size_bb=scenario.four_bet_size_bb,
            three_bet_size_bb=scenario.three_bet_size_bb,
            bb=bb, simulations=simulations,
        )
    elif scenario.scenario_type == "squeeze":
        return solve_preflop_squeeze(
            position=scenario.position, num_players=scenario.num_players,
            stack_bb=stack_bb, opener_position=scenario.opener_position,
            caller_position="", bb=bb, simulations=simulations,
        )
    elif scenario.scenario_type in ("bb_defense", "sb_defense"):
        if scenario.raiser_position:
            return solve_preflop_vs_raise(
                position=scenario.position, num_players=scenario.num_players,
                stack_bb=stack_bb, raiser_position=scenario.raiser_position,
                raise_size_bb=scenario.raise_size_bb, bb=bb, simulations=simulations,
            )
        else:
            return solve_preflop_open(
                position=scenario.position, num_players=scenario.num_players,
                stack_bb=stack_bb, bb=bb, simulations=simulations,
            )
    elif scenario.scenario_type in ("cold_4bet",):
        # Treat as vs_3bet (similar structure: facing a strong raise)
        return solve_preflop_vs_3bet(
            position=scenario.position, num_players=scenario.num_players,
            stack_bb=stack_bb, three_bet_position=scenario.three_bet_position,
            three_bet_size_bb=scenario.three_bet_size_bb, bb=bb, simulations=simulations,
        )
    elif scenario.scenario_type == "iso_raise":
        return solve_preflop_open(
            position=scenario.position, num_players=scenario.num_players,
            stack_bb=stack_bb, bb=bb, simulations=simulations,
        )
    else:
        raise ValueError(f"Unknown scenario type: {scenario.scenario_type}")


def _solve_one_with_retry(scenario, simulations: int = 300,
                           max_retries: int = 3) -> StrategyResult:
    """Solve with retry on failure."""
    last_error = None
    for attempt in range(max_retries):
        try:
            return _solve_one(scenario, simulations)
        except Exception as e:
            last_error = e
    raise last_error


class BatchSolver:
    """Run a batch of scenarios through the solver with validation and indexing."""

    def __init__(self, output_dir: str = "data/preflop",
                 max_workers: int = 1,
                 simulations: int = 300,
                 skip_existing: bool = True,
                 max_retries: int = 3,
                 validate: bool = True,
                 on_progress=None):
        self.output_dir = output_dir
        self.max_workers = max_workers
        self.simulations = simulations
        self.skip_existing = skip_existing
        self.max_retries = max_retries
        self.validate = validate
        self.on_progress = on_progress
        self.validator = StrategyValidator() if validate else None

    def run(self, scenarios) -> BatchProgress:
        """Solve all scenarios and save results."""
        progress = BatchProgress(total=len(scenarios), start_time=time.time())

        # Filter already-solved
        to_solve = []
        for s in scenarios:
            out_path = _output_path(s, self.output_dir)
            if self.skip_existing and os.path.exists(out_path):
                progress.skipped += 1
            else:
                to_solve.append(s)

        self._report(progress)

        if not to_solve:
            self._generate_indexes()
            return progress

        if self.max_workers <= 1:
            self._run_sequential(to_solve, progress)
        else:
            self._run_parallel(to_solve, progress)

        # Validation pass
        if self.validate:
            self._validate_solved(scenarios, progress)

        # Generate index files
        self._generate_indexes()

        return progress

    def _run_sequential(self, scenarios, progress: BatchProgress):
        for scenario in scenarios:
            progress.current_id = scenario.id
            try:
                result = _solve_one_with_retry(scenario, self.simulations, self.max_retries)
                self._save_result(scenario, result)
                progress.completed += 1
            except Exception as e:
                progress.failed += 1
                progress.errors.append(f"{scenario.id}: {str(e)}")
            self._report(progress)

    def _run_parallel(self, scenarios, progress: BatchProgress):
        with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(_solve_one_with_retry, s, self.simulations, self.max_retries): s
                for s in scenarios
            }
            for future in as_completed(futures):
                scenario = futures[future]
                progress.current_id = scenario.id
                try:
                    result = future.result()
                    self._save_result(scenario, result)
                    progress.completed += 1
                except Exception as e:
                    progress.failed += 1
                    progress.errors.append(f"{scenario.id}: {str(e)}")
                self._report(progress)

    def _save_result(self, scenario, result: StrategyResult):
        out_path = _output_path(scenario, self.output_dir)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, 'w') as f:
            json.dump(result.to_dict(), f)

    def _validate_solved(self, scenarios, progress: BatchProgress):
        """Validate all solved strategy files."""
        for scenario in scenarios:
            out_path = _output_path(scenario, self.output_dir)
            if not os.path.exists(out_path):
                continue
            try:
                report = self.validator.validate_file(out_path)
                if report.is_valid:
                    progress.validated_ok += 1
                else:
                    progress.validated_fail += 1
                    # Re-solve failed validations
                    try:
                        result = _solve_one_with_retry(scenario, self.simulations, 1)
                        self._save_result(scenario, result)
                    except Exception:
                        pass
            except Exception:
                pass

    def _generate_indexes(self):
        """Generate index.json for each depth directory."""
        base = self.output_dir
        if not os.path.isdir(base):
            return

        for depth_dir in os.listdir(base):
            depth_path = os.path.join(base, depth_dir)
            if not os.path.isdir(depth_path):
                continue

            index = {
                "stack_depth": depth_dir,
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "strategies": [],
            }

            for root, dirs, files in os.walk(depth_path):
                for fname in sorted(files):
                    if not fname.endswith('.json') or fname == 'index.json':
                        continue
                    fpath = os.path.join(root, fname)
                    try:
                        with open(fpath) as f:
                            data = json.load(f)
                        meta = data.get("metadata", {})
                        rel_path = os.path.relpath(fpath, depth_path).replace("\\", "/")
                        index["strategies"].append({
                            "file": rel_path,
                            "position": meta.get("position", ""),
                            "scenario": meta.get("scenario", ""),
                            "solver": meta.get("solver", ""),
                            "hand_count": len(data.get("strategy", {})),
                            "street": meta.get("street", ""),
                            "board": meta.get("board", []),
                            "pot_type": meta.get("pot_type", ""),
                            "board_texture": meta.get("board_texture", ""),
                        })
                    except (json.JSONDecodeError, KeyError):
                        continue

            index["total_strategies"] = len(index["strategies"])
            index_path = os.path.join(depth_path, "index.json")
            with open(index_path, 'w') as f:
                json.dump(index, f, indent=2)

    def _report(self, progress: BatchProgress):
        if self.on_progress:
            self.on_progress(progress)


def generate_report(progress: BatchProgress, output_path: str):
    """Generate a detailed precompute report."""
    report = {
        "summary": {
            "total_scenarios": progress.total,
            "completed": progress.completed,
            "failed": progress.failed,
            "skipped": progress.skipped,
            "validated_ok": progress.validated_ok,
            "validated_fail": progress.validated_fail,
            "elapsed_seconds": round(progress.elapsed(), 1),
            "elapsed_formatted": _format_time(progress.elapsed()),
        },
        "errors": progress.errors[:50],  # cap at 50
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2)
