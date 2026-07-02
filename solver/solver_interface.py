"""High-level solver interface.

This is the public API for the rest of the system. It abstracts over
TexasSolver (CFR) and the Python fallback solver, choosing automatically.

Usage:
    solver = SolverInterface()
    result = solver.solve_preflop(position="CO", num_players=6, stack_bb=100)
    action = result.get_action("AKs")  # "raise"
"""
import os
from solver.solver_runner import (
    find_texas_solver,
    run_texas_solver,
    solve_preflop_open,
    solve_preflop_vs_raise,
    solve_postflop,
)
from strategy.format import StrategyResult, StrategyMetadata
from strategy.cache import StrategyCache


class SolverInterface:
    """Unified solver interface with caching and auto-detection."""

    def __init__(self, solver_path: str | None = None,
                 cache_dir: str = "data/solver_cache",
                 use_cache: bool = True,
                 fallback_simulations: int = 50):
        # Try to find TexasSolver binary
        if solver_path:
            self.solver_path = solver_path
        else:
            self.solver_path = find_texas_solver()

        self.use_cfr = self.solver_path is not None
        self.fallback_simulations = fallback_simulations

        # Cache
        self.cache = StrategyCache(max_entries=100, disk_dir=cache_dir) if use_cache else None

    def is_cfr_available(self) -> bool:
        return self.use_cfr

    def solver_name(self) -> str:
        return "TexasSolver" if self.use_cfr else "fallback"

    def solve_preflop(self, position: str, num_players: int = 6,
                       stack_bb: int = 100, scenario: str = "open_raise",
                       **kwargs) -> StrategyResult:
        """Solve a preflop scenario.

        Args:
            position: Hero's position (UTG, CO, BTN, etc.)
            num_players: Number of players at the table
            stack_bb: Stack depth in big blinds
            scenario: "open_raise" or "vs_raise"
            **kwargs: Additional args for vs_raise (raiser_position, raise_size_bb)

        Returns:
            StrategyResult with strategy for all 169 hand types
        """
        cache_key = f"preflop_{scenario}_{position}_{num_players}p_{stack_bb}bb"

        # Check cache
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached:
                return cached

        # Solve
        if self.use_cfr:
            result = self._solve_cfr_preflop(position, num_players, stack_bb,
                                               scenario, **kwargs)
        else:
            result = self._solve_fallback_preflop(position, num_players, stack_bb,
                                                    scenario, **kwargs)

        # Cache result
        if self.cache:
            self.cache.put(cache_key, result)

        return result

    def solve_postflop(self, board: list[str], pot: int, effective_stack: int,
                        **kwargs) -> StrategyResult:
        """Solve a postflop scenario.

        Args:
            board: List of board cards (e.g. ["As", "Kd", "7s"])
            pot: Current pot size
            effective_stack: Effective stack remaining
        """
        board_str = "".join(board)
        cache_key = f"postflop_{board_str}_{pot}_{effective_stack}"

        if self.cache:
            cached = self.cache.get(cache_key)
            if cached:
                return cached

        if self.use_cfr:
            result = self._solve_cfr_postflop(board, pot, effective_stack, **kwargs)
        else:
            result = solve_postflop(board, pot, effective_stack, **kwargs)

        if self.cache:
            self.cache.put(cache_key, result)

        return result

    def _solve_cfr_preflop(self, position, num_players, stack_bb, scenario, **kwargs):
        """Run TexasSolver for a preflop scenario."""
        bb = 10
        effective_stack = stack_bb * bb

        # Build TexasSolver config
        # For preflop, we need to construct ranges and action sequences
        # This is a simplified version - full implementation would need
        # proper range construction
        config = {
            "game_type": "holdem",
            "pot": bb + bb // 2,  # SB + BB
            "effective_stack": effective_stack,
            "board": [],
            "range_ip": [],  # Would need proper range construction
            "range_oop": [],
            "bet_sizes_ip": ["0.5pot", "1.0pot"],
            "raise_sizes_ip": ["0.5pot", "1.0pot"],
            "bet_sizes_oop": ["0.5pot", "1.0pot"],
            "raise_sizes_oop": ["0.5pot", "1.0pot"],
            "donk_sizes_ip": [],
            "donk_sizes_oop": [],
            "iterations": 1000,
            "accuracy": 0.005,
        }

        try:
            raw = run_texas_solver(config, self.solver_path)
            # Parse TexasSolver output into our format
            # (Implementation depends on TexasSolver's actual output format)
            return self._parse_texas_solver_output(raw, position, num_players,
                                                     stack_bb, scenario)
        except Exception:
            # Fall back to Python solver if TexasSolver fails
            return self._solve_fallback_preflop(position, num_players, stack_bb,
                                                  scenario, **kwargs)

    def _solve_cfr_postflop(self, board, pot, effective_stack, **kwargs):
        """Run TexasSolver for a postflop scenario."""
        config = {
            "game_type": "holdem",
            "pot": pot,
            "effective_stack": effective_stack,
            "board": board,
            "range_ip": kwargs.get("ip_range", []),
            "range_oop": kwargs.get("oop_range", []),
            "bet_sizes_ip": kwargs.get("bet_sizes", ["0.5pot", "0.75pot", "1.0pot"]),
            "raise_sizes_ip": kwargs.get("raise_sizes", ["0.5pot", "1.0pot"]),
            "bet_sizes_oop": kwargs.get("bet_sizes", ["0.5pot", "0.75pot", "1.0pot"]),
            "raise_sizes_oop": kwargs.get("raise_sizes", ["0.5pot", "1.0pot"]),
            "donk_sizes_ip": [],
            "donk_sizes_oop": [],
            "iterations": kwargs.get("iterations", 2000),
            "accuracy": kwargs.get("accuracy", 0.003),
        }

        try:
            raw = run_texas_solver(config, self.solver_path)
            return self._parse_texas_solver_output(raw, "N/A", 0, 0, "postflop")
        except Exception:
            return solve_postflop(board, pot, effective_stack, **kwargs)

    def _solve_fallback_preflop(self, position, num_players, stack_bb,
                                  scenario, **kwargs):
        """Run the Python fallback solver."""
        if scenario == "vs_raise":
            return solve_preflop_vs_raise(
                position=position,
                num_players=num_players,
                stack_bb=stack_bb,
                raiser_position=kwargs.get("raiser_position", "UTG"),
                raise_size_bb=kwargs.get("raise_size_bb", 3.0),
                simulations=self.fallback_simulations,
            )
        else:
            return solve_preflop_open(
                position=position,
                num_players=num_players,
                stack_bb=stack_bb,
                simulations=self.fallback_simulations,
            )

    def _parse_texas_solver_output(self, raw: dict, position, num_players,
                                     stack_bb, scenario) -> StrategyResult:
        """Parse TexasSolver JSON output into StrategyResult.

        This is a placeholder - actual parsing depends on TexasSolver's
        output format. Will be updated when TexasSolver is integrated.
        """
        # Fallback: if we can't parse, use the Python solver
        return self._solve_fallback_preflop(position, num_players, stack_bb, scenario)
