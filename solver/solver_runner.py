"""Solver runner: calls TexasSolver binary or falls back to Python solver.

TexasSolver is a C++ CFR solver. When its binary is available, we call it
via subprocess and parse its JSON output. When not available, we use a
Python-based fallback solver that uses Monte Carlo equity estimation to
produce strategy tables in the exact same format.

This module is the ONLY place that knows about the solver implementation.
Everything else uses the solver_interface abstraction.
"""
import json
import os
import subprocess
import tempfile
import time
import random
import math
from treys import Card, Evaluator as TreysEvaluator

from strategy.format import (
    StrategyResult, StrategyMetadata, HandStrategy, RaiseSize,
    ALL_HANDS, RANKS,
)


_evaluator = TreysEvaluator()


# ============================================================
# TexasSolver binary runner
# ============================================================

def find_texas_solver() -> str | None:
    """Try to locate TexasSolver executable."""
    candidates = [
        "TexasSolver",
        "texassolver",
        os.path.join(os.path.dirname(__file__), "..", "bin", "TexasSolver"),
        os.path.join(os.path.dirname(__file__), "..", "bin", "TexasSolver.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
        # Check if on PATH
        try:
            result = subprocess.run(
                [path, "--help"], capture_output=True, timeout=5
            )
            if result.returncode == 0:
                return path
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return None


def run_texas_solver(config: dict, solver_path: str, timeout: int = 300) -> dict:
    """Run TexasSolver binary with a config dict, return parsed JSON output.

    Config format matches TexasSolver's expected input:
    {
        "game_type": "holdem",
        "pot": 150,
        "effective_stack": 950,
        "board": ["As", "Kd", "7s"],
        "range_ip": ["AA","KK","AKs",...],
        "range_oop": ["QQ","JJ","AQs",...],
        "bet_sizes_ip": ["0.5pot", "1pot"],
        "raise_sizes_ip": ["0.5pot"],
        "bet_sizes_oop": ["0.5pot", "0.75pot"],
        "raise_sizes_oop": ["0.5pot"],
        "donk_sizes_ip": [],
        "donk_sizes_oop": [],
        "iterations": 1000,
        "accuracy": 0.005
    }
    """
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config, f)
        config_path = f.name

    output_path = config_path.replace('.json', '_output.json')

    try:
        cmd = [
            solver_path,
            "--config", config_path,
            "--output", output_path,
        ]
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout
        )
        if result.returncode != 0:
            raise RuntimeError(f"TexasSolver failed: {result.stderr}")

        with open(output_path) as f:
            return json.load(f)
    finally:
        for p in [config_path, output_path]:
            if os.path.exists(p):
                os.unlink(p)


# ============================================================
# Python fallback solver
# ============================================================

def _hand_from_name(name: str) -> tuple[int, int] | None:
    """Convert hand name like 'AKs' or 'TT' to treys Card pair."""
    if len(name) == 2:
        # Pair
        r = name[0]
        return (Card.new(r + "s"), Card.new(r + "h"))

    hi, lo, suited = name[0], name[1], name[2]
    if suited == "s":
        return (Card.new(hi + "s"), Card.new(lo + "s"))
    else:
        return (Card.new(hi + "s"), Card.new(lo + "h"))


def _estimate_preflop_equity(hand_name: str, num_opponents: int = 1,
                              simulations: int = 500) -> float:
    """Monte Carlo preflop equity for a named hand."""
    hand = _hand_from_name(hand_name)
    if hand is None:
        return 0.0

    from engine.deck import make_card, RANKS as DECK_RANKS, SUITS
    known = set(hand)
    remaining = [make_card(r, s) for r in DECK_RANKS for s in SUITS
                 if make_card(r, s) not in known]

    wins, ties = 0, 0
    for _ in range(simulations):
        random.shuffle(remaining)
        idx = 0
        board = []
        while len(board) < 5:
            board.append(remaining[idx])
            idx += 1

        hero_score = _evaluator.evaluate(board, list(hand))
        best_opp = float('inf')
        for _ in range(num_opponents):
            opp = [remaining[idx], remaining[idx + 1]]
            idx += 2
            opp_score = _evaluator.evaluate(board, opp)
            best_opp = min(best_opp, opp_score)

        if hero_score < best_opp:
            wins += 1
        elif hero_score == best_opp:
            ties += 1

    return (wins + ties * 0.5) / simulations


# Position-based equity thresholds for opening (vs 1 opponent)
# These represent the approximate minimum equity needed to open-raise
# from each position at 100bb depth (equity vs 1 random hand)
_OPEN_EQUITY_THRESHOLDS = {
    "UTG": 0.58, "UTG+1": 0.56, "LJ": 0.54, "HJ": 0.52,
    "CO": 0.50, "BTN": 0.48, "SB": 0.53, "BB": 0.0,
}

_FACING_RAISE_THRESHOLDS = {
    "call": 0.48,   # minimum equity to call a raise (vs 1 opponent)
    "3bet": 0.56,   # minimum equity to 3bet
}

# Premium hands that should never fold in specific scenarios (GTO constraint)
_NEVER_FOLD_OPEN = {"AA", "KK", "QQ", "JJ", "TT", "AKs", "AKo"}
_NEVER_FOLD_VS_RAISE = {"AA", "KK", "QQ", "JJ", "AKs"}
_NEVER_FOLD_ADVANCED = {"AA", "KK", "QQ"}  # vs_3bet, 4bet, squeeze, cold_4bet
_NEVER_FOLD_DEFENSE = {"AA", "KK", "QQ", "JJ", "AKs"}  # bb/sb defense


def _enforce_never_fold(strategy: dict, hands: set):
    """Redistribute fold frequency to other actions for premium hands."""
    for hand_name in hands:
        hs = strategy.get(hand_name)
        if hs is None:
            continue
        fold_freq = hs.actions.get("fold", 0.0)
        if fold_freq < 0.01:
            continue
        # Redistribute fold to the highest non-fold action
        other_actions = {k: v for k, v in hs.actions.items() if k != "fold"}
        if not other_actions:
            continue
        best = max(other_actions, key=other_actions.get)
        hs.actions[best] = round(hs.actions.get(best, 0.0) + fold_freq, 3)
        hs.actions["fold"] = 0.0
        # Re-normalize to sum to 1.0
        total = sum(hs.actions.values())
        if total > 0:
            for k in hs.actions:
                hs.actions[k] = round(hs.actions[k] / total, 3)


def solve_preflop_open(position: str, num_players: int, stack_bb: int,
                        bb: int = 10, simulations: int = 300) -> StrategyResult:
    """Fallback solver: generate preflop open-raise strategy.

    Uses position-aware equity thresholds and Monte Carlo estimation.
    """
    stack_depth = f"{stack_bb}bb"
    effective_stack = stack_bb * bb

    threshold = _OPEN_EQUITY_THRESHOLDS.get(position, 0.38)
    # Deeper stacks = slightly tighter opening
    if stack_bb >= 250:
        threshold += 0.02
    elif stack_bb >= 400:
        threshold += 0.04

    # Default raise size: 2.5bb from most positions, 3bb from early
    if position in ("UTG", "UTG+1", "LJ"):
        raise_default = 3 * bb
    elif position == "SB":
        raise_default = 3 * bb
    else:
        raise_default = int(2.5 * bb)

    strategy = {}
    for hand_name in ALL_HANDS:
        # Open-raise equity is vs 1 caller, not vs all remaining players
        eq = _estimate_preflop_equity(hand_name, num_opponents=1,
                                       simulations=simulations)
        if eq >= threshold + 0.10:
            # Strong: always raise
            hs = HandStrategy(actions={"raise": 1.0, "call": 0.0, "fold": 0.0}, ev=eq)
        elif eq >= threshold + 0.04:
            # Medium-strong: mostly raise, some call
            raise_freq = min(0.9, (eq - threshold) / 0.10)
            call_freq = 1.0 - raise_freq
            hs = HandStrategy(
                actions={"raise": round(raise_freq, 3), "call": round(call_freq, 3), "fold": 0.0},
                ev=eq, is_mixed=True,
            )
        elif eq >= threshold:
            # Marginal: mix of raise/call/fold
            margin = (eq - threshold) / 0.04
            raise_freq = round(margin * 0.5, 3)
            call_freq = round(margin * 0.3, 3)
            fold_freq = round(1.0 - raise_freq - call_freq, 3)
            hs = HandStrategy(
                actions={"raise": raise_freq, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        elif eq >= threshold - 0.03:
            # Just below threshold: mostly fold, some call
            margin = (threshold - eq) / 0.03
            call_freq = round((1.0 - margin) * 0.4, 3)
            fold_freq = round(1.0 - call_freq, 3)
            hs = HandStrategy(
                actions={"raise": 0.0, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        else:
            # Weak: fold
            hs = HandStrategy(actions={"raise": 0.0, "call": 0.0, "fold": 1.0}, ev=eq)

        strategy[hand_name] = hs

    _enforce_never_fold(strategy, _NEVER_FOLD_OPEN)

    metadata = StrategyMetadata(
        stack_depth=stack_depth,
        num_players=num_players,
        position=position,
        scenario="open_raise",
        street="preflop",
        solver="fallback",
        accuracy=0.0,
        pot=bb + bb // 2,  # SB + BB
        effective_stack=effective_stack,
    )

    raise_size = RaiseSize(
        min=int(2 * bb),
        max=int(4 * bb),
        default=raise_default,
    )

    return StrategyResult(metadata=metadata, strategy=strategy, raise_size=raise_size)


def solve_preflop_vs_raise(position: str, num_players: int, stack_bb: int,
                            raiser_position: str, raise_size_bb: float = 3.0,
                            bb: int = 10, simulations: int = 300) -> StrategyResult:
    """Fallback solver: generate preflop strategy facing a raise."""
    stack_depth = f"{stack_bb}bb"
    effective_stack = stack_bb * bb

    call_threshold = _FACING_RAISE_THRESHOLDS["call"]
    three_bet_threshold = _FACING_RAISE_THRESHOLDS["3bet"]

    # Adjust for position and stack depth
    if stack_bb >= 250:
        call_threshold += 0.02
        three_bet_threshold += 0.02

    # IP positions can 3bet lighter
    ip_positions = {"BTN", "CO", "HJ"}
    if position in ip_positions:
        three_bet_threshold -= 0.03

    strategy = {}
    for hand_name in ALL_HANDS:
        eq = _estimate_preflop_equity(hand_name, num_opponents=1,
                                       simulations=simulations)

        if eq >= three_bet_threshold + 0.10:
            hs = HandStrategy(
                actions={"3bet": 0.8, "call": 0.2, "fold": 0.0},
                ev=eq, is_mixed=True,
            )
        elif eq >= three_bet_threshold:
            margin = (eq - three_bet_threshold) / 0.10
            three_freq = round(margin * 0.6, 3)
            call_freq = round((1 - margin) * 0.4 + margin * 0.3, 3)
            fold_freq = round(1.0 - three_freq - call_freq, 3)
            hs = HandStrategy(
                actions={"3bet": three_freq, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        elif eq >= call_threshold:
            margin = (eq - call_threshold) / (three_bet_threshold - call_threshold)
            call_freq = round(margin * 0.7, 3)
            fold_freq = round(1.0 - call_freq, 3)
            hs = HandStrategy(
                actions={"3bet": 0.0, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        else:
            hs = HandStrategy(
                actions={"3bet": 0.0, "call": 0.0, "fold": 1.0},
                ev=eq,
            )

        strategy[hand_name] = hs

    _enforce_never_fold(strategy, _NEVER_FOLD_VS_RAISE)

    raise_bb = int(raise_size_bb * bb)
    metadata = StrategyMetadata(
        stack_depth=stack_depth,
        num_players=num_players,
        position=position,
        scenario="vs_raise",
        street="preflop",
        solver="fallback",
        accuracy=0.0,
        pot=bb + bb // 2 + raise_bb,
        effective_stack=effective_stack,
        action_sequence=[
            {"position": raiser_position, "action": "raise", "amount": raise_bb},
        ],
    )

    re_raise_default = int(raise_size_bb * 3 * bb)  # 3x the raise
    raise_size = RaiseSize(
        min=int(raise_size_bb * 2.5 * bb),
        max=int(raise_size_bb * 4 * bb),
        default=re_raise_default,
    )

    return StrategyResult(metadata=metadata, strategy=strategy, raise_size=raise_size)


def solve_preflop_vs_3bet(position: str, num_players: int, stack_bb: int,
                            three_bet_position: str, three_bet_size_bb: float = 10.5,
                            bb: int = 10, simulations: int = 300) -> StrategyResult:
    """Fallback solver: hero opened, faces a 3bet. Decide: 4bet/call/fold."""
    stack_depth = f"{stack_bb}bb"
    effective_stack = stack_bb * bb

    # Thresholds are tighter than vs_raise because 3bet shows strength
    call_threshold = 0.52
    four_bet_threshold = 0.62

    if stack_bb >= 250:
        call_threshold += 0.02
        four_bet_threshold += 0.02

    # IP can 4bet lighter
    ip_positions = {"BTN", "CO", "HJ"}
    if position in ip_positions:
        four_bet_threshold -= 0.03

    # Larger 3bets require tighter defense
    if three_bet_size_bb >= 12.0:
        call_threshold += 0.02
        four_bet_threshold += 0.02

    strategy = {}
    for hand_name in ALL_HANDS:
        eq = _estimate_preflop_equity(hand_name, num_opponents=1,
                                       simulations=simulations)

        if eq >= four_bet_threshold + 0.08:
            hs = HandStrategy(
                actions={"4bet": 0.7, "call": 0.3, "fold": 0.0},
                ev=eq, is_mixed=True,
            )
        elif eq >= four_bet_threshold:
            margin = (eq - four_bet_threshold) / 0.08
            four_freq = round(margin * 0.5, 3)
            call_freq = round((1 - margin) * 0.4, 3)
            fold_freq = round(1.0 - four_freq - call_freq, 3)
            hs = HandStrategy(
                actions={"4bet": four_freq, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        elif eq >= call_threshold:
            margin = (eq - call_threshold) / (four_bet_threshold - call_threshold)
            call_freq = round(margin * 0.6, 3)
            fold_freq = round(1.0 - call_freq, 3)
            hs = HandStrategy(
                actions={"4bet": 0.0, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        else:
            hs = HandStrategy(
                actions={"4bet": 0.0, "call": 0.0, "fold": 1.0},
                ev=eq,
            )

        strategy[hand_name] = hs

    _enforce_never_fold(strategy, _NEVER_FOLD_ADVANCED)

    three_bet_bb = int(three_bet_size_bb * bb)
    metadata = StrategyMetadata(
        stack_depth=stack_depth,
        num_players=num_players,
        position=position,
        scenario="vs_3bet",
        street="preflop",
        solver="fallback",
        accuracy=0.0,
        pot=bb + bb // 2 + three_bet_bb,
        effective_stack=effective_stack,
        action_sequence=[
            {"position": position, "action": "raise", "amount": 3 * bb},
            {"position": three_bet_position, "action": "3bet", "amount": three_bet_bb},
        ],
    )

    four_bet_default = int(three_bet_size_bb * 2.5 * bb)
    raise_size = RaiseSize(
        min=int(three_bet_size_bb * 2 * bb),
        max=int(three_bet_size_bb * 3 * bb),
        default=four_bet_default,
    )

    return StrategyResult(metadata=metadata, strategy=strategy, raise_size=raise_size)


def solve_preflop_4bet(position: str, num_players: int, stack_bb: int,
                        opener_position: str, four_bet_size_bb: float = 25.0,
                        three_bet_size_bb: float = 10.5,
                        bb: int = 10, simulations: int = 300) -> StrategyResult:
    """Fallback solver: hero 3bet, faces a 4bet. Decide: 5bet/call/fold."""
    stack_depth = f"{stack_bb}bb"
    effective_stack = stack_bb * bb

    # Very tight thresholds: 4bet shows extreme strength
    call_threshold = 0.58
    five_bet_threshold = 0.68

    if stack_bb >= 250:
        call_threshold += 0.02
        five_bet_threshold += 0.02

    strategy = {}
    for hand_name in ALL_HANDS:
        eq = _estimate_preflop_equity(hand_name, num_opponents=1,
                                       simulations=simulations)

        if eq >= five_bet_threshold:
            # At this point, stack-off (5bet all-in) or fold
            hs = HandStrategy(
                actions={"5bet": 0.8, "call": 0.2, "fold": 0.0},
                ev=eq, is_mixed=True,
            )
        elif eq >= five_bet_threshold - 0.05:
            margin = (eq - (five_bet_threshold - 0.05)) / 0.05
            five_freq = round(margin * 0.5, 3)
            call_freq = round((1 - margin) * 0.3, 3)
            fold_freq = round(1.0 - five_freq - call_freq, 3)
            hs = HandStrategy(
                actions={"5bet": five_freq, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        elif eq >= call_threshold:
            margin = (eq - call_threshold) / (five_bet_threshold - 0.05 - call_threshold)
            call_freq = round(margin * 0.4, 3)
            fold_freq = round(1.0 - call_freq, 3)
            hs = HandStrategy(
                actions={"5bet": 0.0, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        else:
            hs = HandStrategy(
                actions={"5bet": 0.0, "call": 0.0, "fold": 1.0},
                ev=eq,
            )

        strategy[hand_name] = hs

    _enforce_never_fold(strategy, _NEVER_FOLD_ADVANCED)

    four_bet_bb = int(four_bet_size_bb * bb)
    metadata = StrategyMetadata(
        stack_depth=stack_depth,
        num_players=num_players,
        position=position,
        scenario="4bet",
        street="preflop",
        solver="fallback",
        accuracy=0.0,
        pot=bb + bb // 2 + int(three_bet_size_bb * bb) + four_bet_bb,
        effective_stack=effective_stack,
        action_sequence=[
            {"position": opener_position, "action": "raise", "amount": 3 * bb},
            {"position": position, "action": "3bet", "amount": int(three_bet_size_bb * bb)},
            {"position": opener_position, "action": "4bet", "amount": four_bet_bb},
        ],
    )

    raise_size = RaiseSize(
        min=int(four_bet_size_bb * 2 * bb),
        max=effective_stack,
        default=int(four_bet_size_bb * 2.5 * bb),
    )

    return StrategyResult(metadata=metadata, strategy=strategy, raise_size=raise_size)


def solve_preflop_squeeze(position: str, num_players: int, stack_bb: int,
                           opener_position: str, caller_position: str = "",
                           bb: int = 10, simulations: int = 300) -> StrategyResult:
    """Fallback solver: hero is in a squeeze spot (raise + call in front)."""
    stack_depth = f"{stack_bb}bb"
    effective_stack = stack_bb * bb

    # Squeeze threshold: between open and 3bet
    squeeze_threshold = 0.54

    if stack_bb >= 250:
        squeeze_threshold += 0.02

    # Squeeze from IP can be lighter
    if position in ("BTN", "CO"):
        squeeze_threshold -= 0.02

    strategy = {}
    for hand_name in ALL_HANDS:
        eq = _estimate_preflop_equity(hand_name, num_opponents=1,
                                       simulations=simulations)

        if eq >= squeeze_threshold + 0.10:
            hs = HandStrategy(
                actions={"squeeze": 0.8, "call": 0.2, "fold": 0.0},
                ev=eq, is_mixed=True,
            )
        elif eq >= squeeze_threshold:
            margin = (eq - squeeze_threshold) / 0.10
            squeeze_freq = round(margin * 0.6, 3)
            call_freq = round((1 - margin) * 0.3, 3)
            fold_freq = round(1.0 - squeeze_freq - call_freq, 3)
            hs = HandStrategy(
                actions={"squeeze": squeeze_freq, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        elif eq >= squeeze_threshold - 0.03:
            margin = (squeeze_threshold - eq) / 0.03
            call_freq = round((1 - margin) * 0.3, 3)
            fold_freq = round(1.0 - call_freq, 3)
            hs = HandStrategy(
                actions={"squeeze": 0.0, "call": call_freq, "fold": fold_freq},
                ev=eq, is_mixed=True,
            )
        else:
            hs = HandStrategy(
                actions={"squeeze": 0.0, "call": 0.0, "fold": 1.0},
                ev=eq,
            )

        strategy[hand_name] = hs

    _enforce_never_fold(strategy, _NEVER_FOLD_ADVANCED)

    metadata = StrategyMetadata(
        stack_depth=stack_depth,
        num_players=num_players,
        position=position,
        scenario="squeeze",
        street="preflop",
        solver="fallback",
        accuracy=0.0,
        pot=bb + bb // 2 + 3 * bb + 3 * bb,  # blinds + open + call
        effective_stack=effective_stack,
        action_sequence=[
            {"position": opener_position, "action": "raise", "amount": "3bb"},
            {"position": caller_position or "MP", "action": "call", "amount": "3bb"},
            {"position": position, "action": "? (squeeze)"},
        ],
    )

    raise_size = RaiseSize(
        min=int(3 * 3 * bb),
        max=int(4 * 3 * bb),
        default=int(3.5 * 3 * bb),
    )

    return StrategyResult(metadata=metadata, strategy=strategy, raise_size=raise_size)


def solve_postflop(board: list[str], pot: int, effective_stack: int,
                    pot_type: str = "srp", is_ip: bool = True,
                    is_aggressor: bool = True,
                    position_ip: str = "BTN", position_oop: str = "BB",
                    spr_category: str = "mid",
                    stack_depth: str = "100bb",
                    bet_sizes: list[float] | None = None,
                    simulations: int = 300) -> StrategyResult:
    """Fallback solver: generate postflop strategy for a specific board.

    Supports multi-size bet actions, IP/OOP awareness, range advantage,
    and board texture influence.
    """
    if bet_sizes is None:
        bet_sizes = [0.33, 0.5, 0.75, 1.0]

    board_cards = [Card.new(c) for c in board]
    board_card_set = set(board_cards)

    from solver.board_texture import analyze_board
    texture = analyze_board(board)

    # Build strategy for each non-conflicting hand
    strategy = {}
    equities = {}
    for hand_name in ALL_HANDS:
        hand = _hand_from_name(hand_name)
        if hand is None:
            continue

        # Skip hands that conflict with board
        conflict = any(hc in board_card_set for hc in hand)
        if conflict:
            continue

        # Calculate combo count (board blocking)
        combos = _combo_count(hand_name, board_card_set)

        # Equity vs random opponent
        from engine.evaluator import equity_montecarlo
        eq = equity_montecarlo(hand, board_cards, num_opponents=1,
                                simulations=simulations)
        equities[hand_name] = eq

        if is_ip:
            actions = _ip_strategy(eq, texture, pot, bet_sizes, spr_category)
        else:
            actions = _oop_strategy(eq, texture, pot, bet_sizes, spr_category)

        is_mixed = sum(1 for v in actions.values() if v > 0.01) > 1
        hs = HandStrategy(actions=actions, ev=eq, is_mixed=is_mixed,
                           combo_count=combos)
        strategy[hand_name] = hs

    # Premium hand protection on flop
    if len(board) == 3:
        _enforce_postflop_premium(strategy, board)

    # Calculate range advantage
    range_adv, nut_adv = _calculate_advantages(equities, is_ip)

    street = "flop"
    if len(board) == 4:
        street = "turn"
    elif len(board) == 5:
        street = "river"

    metadata = StrategyMetadata(
        stack_depth=stack_depth,
        street=street,
        board=board,
        solver="fallback",
        accuracy=0.0,
        pot=pot,
        effective_stack=effective_stack,
        scenario="postflop",
        position=position_ip if is_ip else position_oop,
        pot_type=pot_type,
        position_ip=position_ip,
        position_oop=position_oop,
        is_ip=is_ip,
        spr_category=spr_category,
        board_texture=texture.texture_category,
        range_advantage=round(range_adv, 3),
        nut_advantage=round(nut_adv, 3),
    )

    min_bet = int(pot * min(bet_sizes)) if bet_sizes else pot // 3
    max_bet = int(pot * max(bet_sizes)) if bet_sizes else pot
    default_bet = int(pot * 0.5)

    raise_size = RaiseSize(
        min=min_bet, max=max_bet, default=default_bet,
        bet_sizes=bet_sizes,
    )

    return StrategyResult(metadata=metadata, strategy=strategy, raise_size=raise_size)


def _ip_strategy(eq: float, texture, pot: int,
                  bet_sizes: list[float], spr_category: str) -> dict[str, float]:
    """IP strategy: multi-size bet + check options."""
    bet_labels = {0.33: "bet_33", 0.5: "bet_50", 0.75: "bet_75", 1.0: "bet_100"}
    wet = texture.texture_category == "wet"
    dry = texture.texture_category == "dry"

    if eq > 0.8:
        # Very strong: large bets
        if dry:
            return {"check": 0.10, "bet_50": 0.30, "bet_75": 0.40, "bet_100": 0.20}
        elif wet:
            return {"check": 0.05, "bet_50": 0.10, "bet_75": 0.40, "bet_100": 0.45}
        else:
            return {"check": 0.08, "bet_50": 0.20, "bet_75": 0.42, "bet_100": 0.30}

    elif eq > 0.65:
        # Strong: medium-large bets
        if dry:
            return {"check": 0.15, "bet_33": 0.10, "bet_50": 0.40, "bet_75": 0.30, "bet_100": 0.05}
        elif wet:
            return {"check": 0.10, "bet_33": 0.05, "bet_50": 0.30, "bet_75": 0.40, "bet_100": 0.15}
        else:
            return {"check": 0.12, "bet_33": 0.08, "bet_50": 0.35, "bet_75": 0.35, "bet_100": 0.10}

    elif eq > 0.52:
        # Medium: small bets and checks
        if dry:
            return {"check": 0.40, "bet_33": 0.35, "bet_50": 0.20, "bet_75": 0.05}
        elif wet:
            return {"check": 0.50, "bet_33": 0.25, "bet_50": 0.20, "bet_75": 0.05}
        else:
            return {"check": 0.45, "bet_33": 0.30, "bet_50": 0.20, "bet_75": 0.05}

    elif eq > 0.40:
        # Weak with showdown: mostly check, some small bets (bluffs)
        if dry:
            return {"check": 0.70, "bet_33": 0.20, "bet_50": 0.10}
        elif wet:
            return {"check": 0.80, "bet_33": 0.15, "bet_50": 0.05}
        else:
            return {"check": 0.75, "bet_33": 0.18, "bet_50": 0.07}

    else:
        # Weak without showdown: check or bluff
        if spr_category == "low":
            return {"check": 0.85, "bet_33": 0.10, "bet_50": 0.05}
        else:
            return {"check": 0.90, "bet_33": 0.07, "bet_50": 0.03}


def _oop_strategy(eq: float, texture, pot: int,
                   bet_sizes: list[float], spr_category: str) -> dict[str, float]:
    """OOP strategy: check/fold/call/raise options."""
    wet = texture.texture_category == "wet"
    dry = texture.texture_category == "dry"

    if eq > 0.8:
        # Very strong: check-raise heavy
        if dry:
            return {"check": 0.30, "call": 0.10, "raise_50": 0.35, "raise_100": 0.25}
        elif wet:
            return {"check": 0.25, "call": 0.10, "raise_50": 0.25, "raise_100": 0.40}
        else:
            return {"check": 0.28, "call": 0.10, "raise_50": 0.30, "raise_100": 0.32}

    elif eq > 0.65:
        # Strong: mostly check-raise, some check-call
        if dry:
            return {"check": 0.40, "call": 0.20, "raise_50": 0.30, "raise_100": 0.10}
        elif wet:
            return {"check": 0.35, "call": 0.15, "raise_50": 0.30, "raise_100": 0.20}
        else:
            return {"check": 0.38, "call": 0.17, "raise_50": 0.30, "raise_100": 0.15}

    elif eq > 0.52:
        # Medium: mostly check-call
        if dry:
            return {"check": 0.50, "call": 0.35, "raise_50": 0.10, "fold": 0.05}
        elif wet:
            return {"check": 0.45, "call": 0.30, "raise_50": 0.10, "fold": 0.15}
        else:
            return {"check": 0.48, "call": 0.32, "raise_50": 0.10, "fold": 0.10}

    elif eq > 0.40:
        # Weak with showdown: check-call or check-fold
        if dry:
            return {"check": 0.40, "call": 0.30, "fold": 0.30}
        elif wet:
            return {"check": 0.30, "call": 0.25, "fold": 0.45}
        else:
            return {"check": 0.35, "call": 0.28, "fold": 0.37}

    else:
        # Weak: mostly fold
        if spr_category == "low":
            return {"check": 0.15, "call": 0.10, "fold": 0.75}
        else:
            return {"check": 0.20, "call": 0.05, "fold": 0.75}


def _combo_count(hand_name: str, board_card_set: set) -> int:
    """Calculate real combos accounting for board blocking."""
    if len(hand_name) == 2:  # pair
        base = 6
    elif hand_name[2] == "s":  # suited
        base = 4
    else:  # offsuit
        base = 12

    hand = _hand_from_name(hand_name)
    if hand is None:
        return base

    blocked = sum(1 for c in hand if c in board_card_set)
    if len(hand_name) == 2:
        if blocked == 0: return 6
        if blocked == 1: return 3
        return 1
    elif hand_name[2] == "s":
        if blocked == 0: return 4
        if blocked == 1: return 3
        if blocked == 2: return 1
        return 0
    else:
        if blocked == 0: return 12
        if blocked == 1: return 9
        if blocked == 2: return 6
        return 0


def _enforce_postflop_premium(strategy: dict, board: list[str]):
    """Ensure premium hands don't fold on the flop."""
    board_ranks = {c[0] for c in board}

    # AA and KK never fold on any flop
    for hand in ("AA", "KK"):
        hs = strategy.get(hand)
        if hs is None:
            continue
        fold_freq = hs.actions.get("fold", 0.0)
        if fold_freq > 0.01:
            best = max((k for k in hs.actions if k != "fold"),
                       key=lambda k: hs.actions[k], default=None)
            if best:
                hs.actions[best] = round(hs.actions.get(best, 0.0) + fold_freq, 3)
                hs.actions["fold"] = 0.0
                _normalize_actions(hs)

    # QQ doesn't fold on boards without A or K
    if "A" not in board_ranks and "K" not in board_ranks:
        hs = strategy.get("QQ")
        if hs:
            fold_freq = hs.actions.get("fold", 0.0)
            if fold_freq > 0.05:
                best = max((k for k in hs.actions if k != "fold"),
                           key=lambda k: hs.actions[k], default=None)
                if best:
                    hs.actions[best] = round(hs.actions.get(best, 0.0) + fold_freq, 3)
                    hs.actions["fold"] = 0.0
                    _normalize_actions(hs)


def _normalize_actions(hs: HandStrategy):
    """Normalize action frequencies to sum to 1.0."""
    total = sum(hs.actions.values())
    if total > 0 and abs(total - 1.0) > 0.001:
        for k in hs.actions:
            hs.actions[k] = round(hs.actions[k] / total, 3)


def _calculate_advantages(equities: dict[str, float],
                           is_ip: bool) -> tuple[float, float]:
    """Approximate range advantage and nut advantage.

    Range advantage: fraction of hands with equity > 0.6.
    Nut advantage: fraction of hands with equity > 0.8.
    Both returned from IP's perspective.
    """
    if not equities:
        return 0.5, 0.5

    strong_count = sum(1 for eq in equities.values() if eq > 0.6)
    nut_count = sum(1 for eq in equities.values() if eq > 0.8)
    total = len(equities)

    # Approximate: IP and OOP have similar range compositions
    # IP has slight advantage due to position
    ip_boost = 0.03 if is_ip else -0.03

    range_adv = min(0.9, max(0.1, strong_count / total + ip_boost))
    nut_adv = min(0.9, max(0.1, nut_count / total + ip_boost))

    return range_adv, nut_adv
