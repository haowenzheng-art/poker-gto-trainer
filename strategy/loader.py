"""Strategy loader: queries precomputed strategies by game state.

Provides the interface that the bot uses to look up GTO actions.
Supports lazy loading and caching.
"""
import json
import os
from strategy.format import StrategyResult, HandStrategy
from strategy.cache import StrategyCache
from solver.solver_interface import SolverInterface


class StrategyLoader:
    """Load and query strategies by position, depth, and scenario.

    Supports shared instances: pass a shared StrategyLoader to multiple
    GTOBot instances so they benefit from the same cache.
    """

    # Shared default instance for cross-bot cache sharing
    _default_instance: 'StrategyLoader | None' = None

    def __init__(self, data_dir: str = "data/preflop",
                 postflop_dir: str = "data/postflop",
                 use_solver: bool = True,
                 cache_size: int = 200):
        self.data_dir = data_dir
        self.postflop_dir = postflop_dir
        self.cache = StrategyCache(max_entries=cache_size)
        self._solver: SolverInterface | None = None
        self._use_solver = use_solver

    @classmethod
    def get_shared(cls) -> 'StrategyLoader':
        """Get or create a shared default StrategyLoader instance."""
        if cls._default_instance is None:
            cls._default_instance = cls(cache_size=200)
        return cls._default_instance

    @property
    def solver(self) -> SolverInterface:
        if self._solver is None and self._use_solver:
            self._solver = SolverInterface()
        return self._solver

    def get_preflop_strategy(self, position: str, num_players: int = 6,
                              stack_depth: str = "100bb",
                              scenario: str = "open_raise",
                              raiser_position: str = "",
                              raise_size_bb: float = 3.0) -> StrategyResult | None:
        """Get the preflop strategy for a specific scenario.

        Tries: cache -> disk -> solver (in that order).
        """
        # Build cache key
        if scenario == "vs_raise" and raiser_position:
            cache_key = f"preflop_vs_raise_{position}_vs_{raiser_position}_{num_players}p_{stack_depth}"
        else:
            cache_key = f"preflop_{scenario}_{position}_{num_players}p_{stack_depth}"

        # 1. Check memory cache
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        # 2. Check disk
        disk_result = self._load_from_disk(position, num_players, stack_depth,
                                            scenario, raiser_position)
        if disk_result:
            self.cache.put(cache_key, disk_result)
            return disk_result

        # 3. Compute on-demand via solver
        if self._use_solver:
            stack_bb = int(stack_depth.replace("bb", ""))
            if scenario == "vs_raise" and raiser_position:
                result = self.solver.solve_preflop(
                    position=position,
                    num_players=num_players,
                    stack_bb=stack_bb,
                    scenario="vs_raise",
                    raiser_position=raiser_position,
                    raise_size_bb=raise_size_bb,
                )
            else:
                result = self.solver.solve_preflop(
                    position=position,
                    num_players=num_players,
                    stack_bb=stack_bb,
                    scenario=scenario,
                )
            self.cache.put(cache_key, result)
            return result

        return None

    def warmup(self, num_players: int = 6, stack_depth: str = "100bb"):
        """Pre-populate cache with common preflop strategies.

        Call this before starting a game session to avoid first-decision latency.
        """
        positions = ["UTG", "CO", "BTN", "SB", "BB"]
        if num_players <= 2:
            positions = ["BTN/SB", "BB"]
        elif num_players <= 4:
            positions = ["HJ", "CO", "BTN", "SB", "BB"]

        for pos in positions:
            self.get_preflop_strategy(
                position=pos, num_players=num_players,
                stack_depth=stack_depth, scenario="open_raise",
            )

    def query_action(self, hand_name: str, position: str,
                      num_players: int = 6, stack_depth: str = "100bb",
                      scenario: str = "open_raise",
                      raiser_position: str = "",
                      raise_size_bb: float = 3.0) -> dict:
        """Query the best action for a hand in a specific scenario.

        Tries cache -> disk -> fast single-hand equity (skips full solver
        to keep decision latency low). Use get_preflop_strategy() if you
        need the full 169-hand strategy table (slower, for offline use).

        Returns: {"action": "raise", "frequency": 0.85, "ev": 0.62, "all_actions": {...}}
        """
        # 1. Try cache
        if scenario == "vs_raise" and raiser_position:
            cache_key = f"preflop_vs_raise_{position}_vs_{raiser_position}_{num_players}p_{stack_depth}"
        else:
            cache_key = f"preflop_{scenario}_{position}_{num_players}p_{stack_depth}"

        cached = self.cache.get(cache_key)
        if cached:
            hs = cached.get_hand(hand_name)
            if hs:
                return {
                    "action": hs.dominant_action(),
                    "frequency": max(hs.actions.values()),
                    "ev": hs.ev,
                    "all_actions": dict(hs.actions),
                    "raise_size": cached.raise_size.default,
                }

        # 2. Try disk
        disk_result = self._load_from_disk(position, num_players, stack_depth,
                                            scenario, raiser_position)
        if disk_result:
            self.cache.put(cache_key, disk_result)
            hs = disk_result.get_hand(hand_name)
            if hs:
                return {
                    "action": hs.dominant_action(),
                    "frequency": max(hs.actions.values()),
                    "ev": hs.ev,
                    "all_actions": dict(hs.actions),
                    "raise_size": disk_result.raise_size.default,
                }

        # 3. Fast single-hand equity (avoids full 169-hand solver)
        return self._fast_preflop_lookup(hand_name, position, scenario)

    def _fast_preflop_lookup(self, hand_name: str, position: str,
                              scenario: str, bet_ratio: float = 0.0) -> dict:
        """Compute a single hand's preflop action using equity estimation.

        Much faster than solve_preflop (which computes all 169 hands)
        and used for on-demand decisions when no cached strategy exists.
        """
        from solver.solver_runner import _estimate_preflop_equity
        from bot.fallback import basic_preflop_rules

        eq = _estimate_preflop_equity(hand_name, num_opponents=1, simulations=50)
        facing_raise = scenario in ("vs_raise", "vs_3bet", "4bet", "allin")
        actions = basic_preflop_rules(hand_name, position, facing_raise, bet_ratio)

        dominant = max(actions, key=actions.get)
        return {
            "action": dominant,
            "frequency": max(actions.values()),
            "ev": eq,
            "all_actions": actions,
        }

    def _load_from_disk(self, position: str, num_players: int,
                         stack_depth: str, scenario: str,
                         raiser_position: str = "") -> StrategyResult | None:
        """Try to load a strategy from disk."""
        # Try various filename patterns
        candidates = []

        if scenario == "vs_raise" and raiser_position:
            candidates.append(
                os.path.join(self.data_dir, stack_depth,
                             f"vs_raise_{position.lower()}_vs_{raiser_position.lower()}_{stack_depth}_{num_players}p.json")
            )
            # Also try shorter naming
            candidates.append(
                os.path.join(self.data_dir, stack_depth,
                             f"vs_raise_{position.lower()}_vs_{raiser_position.lower()}_{stack_depth}_{num_players}p.json")
            )

        candidates.append(
            os.path.join(self.data_dir, stack_depth,
                         f"open_{position.lower()}_{stack_depth}_{num_players}p.json")
        )
        candidates.append(
            os.path.join(self.data_dir, stack_depth,
                         f"{scenario}_{position.lower()}_{stack_depth}_{num_players}p.json")
        )

        # Generic: try all files in the depth directory
        depth_dir = os.path.join(self.data_dir, stack_depth)
        if os.path.isdir(depth_dir):
            for fname in os.listdir(depth_dir):
                if fname.endswith('.json'):
                    fpath = os.path.join(depth_dir, fname)
                    try:
                        with open(fpath) as f:
                            result = StrategyResult.from_dict(json.load(f))
                        if (result.metadata.position == position and
                            result.metadata.scenario == scenario and
                            result.metadata.num_players == num_players):
                            return result
                    except (json.JSONDecodeError, KeyError):
                        continue

        return None

    def list_available_strategies(self) -> list[dict]:
        """List all strategy files on disk with their metadata.

        Uses index.json files for fast metadata loading when available,
        falls back to scanning individual JSON files.
        """
        results = []

        # Fast path: load from postflop index files
        for depth_dir_name in ["100bb", "250bb", "400bb"]:
            index_path = os.path.join(self.postflop_dir, depth_dir_name, "index.json")
            if os.path.isfile(index_path):
                try:
                    with open(index_path) as f:
                        index = json.load(f)
                    for s in index.get("strategies", []):
                        results.append({
                            "file": os.path.join(self.postflop_dir, depth_dir_name, s["file"]),
                            "position": s.get("position", ""),
                            "scenario": s.get("scenario", "postflop"),
                            "stack_depth": s.get("stack_depth", depth_dir_name),
                            "num_players": s.get("num_players", 0),
                            "solver": s.get("solver", "fallback"),
                            "hand_count": s.get("hand_count", 0),
                            "street": s.get("street", ""),
                            "pot_type": s.get("pot_type", ""),
                            "board_texture": s.get("board_texture", ""),
                        })
                except (json.JSONDecodeError, KeyError):
                    continue

        # Also load preflop strategies from index files (fast)
        for depth_dir_name in ["100bb", "250bb", "400bb"]:
            index_path = os.path.join(self.data_dir, depth_dir_name, "index.json")
            if os.path.isfile(index_path):
                try:
                    with open(index_path) as f:
                        index = json.load(f)
                    for s in index.get("strategies", []):
                        results.append({
                            "file": os.path.join(self.data_dir, depth_dir_name, s["file"]),
                            "position": s.get("position", ""),
                            "scenario": s.get("scenario", ""),
                            "stack_depth": s.get("stack_depth", depth_dir_name),
                            "num_players": s.get("num_players", 0),
                            "solver": s.get("solver", "fallback"),
                            "hand_count": s.get("hand_count", 0),
                        })
                except (json.JSONDecodeError, KeyError):
                    continue

        return results

    def precompute_all(self, num_players: int = 6,
                        stack_depths: list[str] | None = None,
                        on_progress=None) -> dict:
        """Run full precomputation of all preflop scenarios.

        Returns summary of the batch run.
        """
        from solver.scenario_generator import generate_all_scenarios
        from solver.batch_solver import BatchSolver

        scenarios = generate_all_scenarios(num_players, stack_depths)

        batch = BatchSolver(
            output_dir=self.data_dir,
            max_workers=1,
            simulations=300,
            skip_existing=True,
            on_progress=on_progress,
        )

        progress = batch.run(scenarios)

        return {
            "total_scenarios": len(scenarios),
            "completed": progress.completed,
            "failed": progress.failed,
            "skipped": progress.skipped,
            "elapsed_seconds": progress.elapsed(),
            "errors": progress.errors,
        }

    def get_postflop_strategy(self, board: list[str], pot_type: str = "srp",
                               stack_depth: str = "100bb",
                               is_ip: bool = True) -> StrategyResult | None:
        """Get postflop strategy. Tries: cache -> disk -> solver."""
        from solver.board_texture import analyze_board
        texture = analyze_board(board)
        street = {3: "flop", 4: "turn", 5: "river"}.get(len(board), "flop")
        ip_str = "ip" if is_ip else "oop"

        cache_key = f"postflop_{street}_{pot_type}_{texture.texture_category}_{stack_depth}_{ip_str}"

        # 1. Memory cache
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        # 2. Disk - scan postflop directory for matching metadata
        disk_result = self._load_postflop_from_disk(board, pot_type, stack_depth, is_ip)
        if disk_result:
            self.cache.put(cache_key, disk_result)
            return disk_result

        # 3. On-demand solver
        if self._use_solver:
            stack_bb = int(stack_depth.replace("bb", ""))
            bb = 10
            from solver.postflop_scenario_generator import POT_SIZING, _spr_category
            sizing = POT_SIZING.get(pot_type, POT_SIZING["srp"])
            pot = int(sizing["pot_bb"] * bb)
            invested = int(sizing["invested_bb"] * bb)
            eff_stack = stack_bb * bb - invested
            spr = eff_stack / pot if pot > 0 else 0

            from solver.solver_runner import solve_postflop
            result = solve_postflop(
                board=board, pot=pot, effective_stack=eff_stack,
                pot_type=pot_type, is_ip=is_ip,
                stack_depth=stack_depth, spr_category=_spr_category(spr),
                simulations=50,
            )
            self.cache.put(cache_key, result)
            return result

        return None

    def query_postflop_action(self, hand_name: str, board: list[str],
                               pot_type: str = "srp",
                               stack_depth: str = "100bb",
                               is_ip: bool = True) -> dict:
        """Query the best action for a hand in a postflop scenario.

        Tries cache -> disk -> fast single-hand equity (skips full solver
        to keep decision latency low). Use get_postflop_strategy() if you
        need the full 169-hand strategy table (slower, for offline use).
        """
        # 1. Try cache (via get_postflop_strategy which checks cache first)
        from solver.board_texture import analyze_board
        texture = analyze_board(board)
        street = {3: "flop", 4: "turn", 5: "river"}.get(len(board), "flop")
        ip_str = "ip" if is_ip else "oop"
        cache_key = f"postflop_{street}_{pot_type}_{texture.texture_category}_{stack_depth}_{ip_str}"

        cached = self.cache.get(cache_key)
        if cached:
            hs = cached.get_hand(hand_name)
            if hs:
                return {
                    "action": hs.dominant_action(),
                    "frequency": max(hs.actions.values()),
                    "ev": hs.ev,
                    "all_actions": dict(hs.actions),
                    "raise_size": cached.raise_size.default,
                    "bet_sizes": cached.raise_size.bet_sizes,
                    "combo_count": hs.combo_count,
                }

        # 2. Try disk
        disk_result = self._load_postflop_from_disk(board, pot_type, stack_depth, is_ip)
        if disk_result:
            self.cache.put(cache_key, disk_result)
            hs = disk_result.get_hand(hand_name)
            if hs:
                return {
                    "action": hs.dominant_action(),
                    "frequency": max(hs.actions.values()),
                    "ev": hs.ev,
                    "all_actions": dict(hs.actions),
                    "raise_size": disk_result.raise_size.default,
                    "bet_sizes": disk_result.raise_size.bet_sizes,
                    "combo_count": hs.combo_count,
                }

        # 3. Fast single-hand equity (avoids full 169-hand solver)
        return self._fast_postflop_lookup(hand_name, board, pot_type, is_ip)

    def _fast_postflop_lookup(self, hand_name: str, board: list[str],
                               pot_type: str, is_ip: bool) -> dict:
        """Compute a single hand's postflop action using equity estimation.

        Much faster than solve_postflop (which computes all 169 hands)
        and used for on-demand decisions when no cached strategy exists.
        """
        from treys import Card
        from solver.solver_runner import _hand_from_name
        from engine.evaluator import equity_montecarlo
        from solver.board_texture import analyze_board

        hand = _hand_from_name(hand_name)
        if hand is None:
            return {"action": "check", "frequency": 1.0, "ev": 0.0,
                    "all_actions": {"check": 1.0}}

        board_cards = [Card.new(c) for c in board] if board else []
        board_card_set = set(board_cards)
        if any(hc in board_card_set for hc in hand):
            return {"action": "check", "frequency": 1.0, "ev": 0.0,
                    "all_actions": {"check": 1.0}}

        eq = equity_montecarlo(hand, board_cards, num_opponents=1, simulations=50)
        texture = analyze_board(board)

        if is_ip:
            from solver.solver_runner import _ip_strategy
            actions = _ip_strategy(eq, texture, 30, [0.33, 0.5, 0.75, 1.0], "mid")
        else:
            from solver.solver_runner import _oop_strategy
            actions = _oop_strategy(eq, texture, 30, [0.33, 0.5, 0.75, 1.0], "mid")

        dominant = max(actions, key=actions.get)
        return {
            "action": dominant,
            "frequency": max(actions.values()),
            "ev": eq,
            "all_actions": actions,
        }

    def _load_postflop_from_disk(self, board: list[str], pot_type: str,
                                  stack_depth: str, is_ip: bool) -> StrategyResult | None:
        """Try to load a postflop strategy from disk using structured path lookup.

        Directory layout: data/postflop/{stack_depth}/{street}/{pot_type}/{texture}/
                          {street}_{pot_type}_{board_id}_{stack_depth}_{ip_str}.json
        Falls back to full scan only if structured path fails.
        """
        depth_dir = os.path.join(self.postflop_dir, stack_depth)
        if not os.path.isdir(depth_dir):
            return None

        from solver.board_texture import analyze_board, board_short_id
        texture = analyze_board(board)
        street = {3: "flop", 4: "turn", 5: "river"}.get(len(board), "flop")
        ip_str = "ip" if is_ip else "oop"
        board_id = board_short_id(board)

        # Structured path: data/postflop/100bb/flop/srp/dry/flop_srp_AK7s_100bb_ip.json
        structured_path = os.path.join(
            depth_dir, street, pot_type, texture.texture_category,
            f"{street}_{pot_type}_{board_id}_{stack_depth}_{ip_str}.json",
        )
        if os.path.isfile(structured_path):
            try:
                with open(structured_path) as f:
                    result = StrategyResult.from_dict(json.load(f))
                if result.metadata.pot_type == pot_type and result.metadata.is_ip == is_ip:
                    return result
            except (json.JSONDecodeError, KeyError):
                pass

        # Fallback: scan only the relevant subdirectory
        subdir = os.path.join(depth_dir, street, pot_type, texture.texture_category)
        if os.path.isdir(subdir):
            for fname in os.listdir(subdir):
                if not fname.endswith('.json'):
                    continue
                fpath = os.path.join(subdir, fname)
                try:
                    with open(fpath) as f:
                        result = StrategyResult.from_dict(json.load(f))
                    meta = result.metadata
                    if (meta.board == board and
                        meta.pot_type == pot_type and
                        meta.is_ip == is_ip):
                        return result
                except (json.JSONDecodeError, KeyError):
                    continue
                except (json.JSONDecodeError, KeyError):
                    continue

        return None
