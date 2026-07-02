"""Postflop scenario generator: key boards by texture, pot type, and SPR.

Selects representative boards from the 22,100 possible flops using
stratified sampling by texture category (dry/semi_wet/wet) and
board strength (high/mid/low), then generates IP+OOP scenarios
for each pot type.
"""
import json
import os
from dataclasses import dataclass, field

from solver.board_texture import analyze_board, board_short_id


# Curated representative flops spanning the 3x3 texture x strength matrix.
# Format: list of 3-card strings like "AsKd2c"
REPRESENTATIVE_FLOPS = {
    "dry_high": [
        ["As", "Kd", "2c"], ["Ah", "Qd", "7s"], ["Ad", "Jh", "4c"],
        ["Ac", "Td", "3s"], ["Ks", "Qd", "5c"], ["Kh", "Jd", "6s"],
        ["Kd", "Td", "2c"], ["As", "Jd", "5c"], ["Ac", "Qd", "8s"],
    ],
    "dry_mid": [
        ["Qs", "Jd", "4c"], ["Js", "Td", "3c"], ["Ts", "9d", "2c"],
        ["Qh", "Td", "5s"], ["Jh", "9d", "4c"], ["Th", "8d", "3s"],
    ],
    "dry_low": [
        ["8s", "5d", "2c"], ["7s", "4d", "3c"], ["6s", "2d", "4c"],
        ["9h", "5d", "2s"], ["8h", "4d", "3c"], ["7h", "3d", "2c"],
    ],
    "semi_wet_high": [
        ["As", "Ks", "7d"], ["Ah", "Qh", "3d"], ["Ks", "Js", "4d"],
        ["Ad", "Kd", "5c"], ["Ac", "Qc", "6h"], ["Ks", "Qs", "2d"],
        ["Ah", "Jh", "5c"], ["As", "Ts", "4d"],
    ],
    "semi_wet_mid": [
        ["Qs", "Js", "5d"], ["Js", "Ts", "4c"], ["Ts", "9s", "3d"],
        ["Qh", "Th", "4s"], ["Jh", "9h", "3d"], ["Ts", "8s", "2c"],
    ],
    "semi_wet_low": [
        ["8s", "7s", "2d"], ["7s", "6s", "3c"], ["6s", "5s", "4d"],
        ["9h", "8h", "2d"], ["8h", "7h", "3c"], ["7s", "5s", "2d"],
    ],
    "wet_high": [
        ["As", "Ks", "Qs"], ["Ah", "Kh", "Jh"], ["Ks", "Qs", "Js"],
        ["Ad", "Kd", "Jd"], ["Qs", "Js", "Ts"], ["Ah", "Qh", "Jh"],
    ],
    "wet_mid": [
        ["Js", "Ts", "9s"], ["Qh", "Jh", "Th"], ["Ts", "9s", "8s"],
        ["Jd", "Td", "9d"],
    ],
    "wet_low": [
        ["9s", "8s", "7s"], ["8s", "7s", "6s"], ["7s", "6s", "5s"],
        ["9h", "8h", "7h"], ["8h", "7h", "6h"],
    ],
    "paired_high": [
        ["As", "Ad", "5c"], ["Ks", "Kd", "7c"], ["Qs", "Qd", "2c"],
        ["Ah", "Ac", "9d"], ["Ks", "Kh", "3d"], ["Qs", "Qh", "8d"],
    ],
    "paired_mid": [
        ["Js", "Jd", "4c"], ["Ts", "Td", "3s"], ["9s", "9d", "5c"],
        ["Jh", "Jc", "7d"],
    ],
    "paired_low": [
        ["7s", "7d", "2c"], ["5s", "5d", "3c"], ["8s", "8d", "4c"],
        ["6h", "6d", "2c"],
    ],
}

# Candidate turn/river cards by strength — must be filtered against flop at runtime
_TURN_CANDIDATES = {
    "high": ["2h", "8c", "Td", "5s", "9d", "3c", "6h", "4d"],
    "mid":  ["3s", "7d", "Kc", "5h", "9c", "2d", "8s", "4c"],
    "low":  ["Ac", "Qh", "5d", "3c", "8h", "6d", "2s", "7c"],
}

_RIVER_CANDIDATES = ["2d", "6h", "Js", "4c", "8s", "3h", "9c", "5s"]


def _pick_non_conflicting(board: list[str], candidates: list[str], count: int) -> list[str]:
    """Pick cards from candidates that don't conflict with existing board cards."""
    board_set = set(board)
    result = []
    for c in candidates:
        if c not in board_set:
            result.append(c)
            if len(result) >= count:
                break
    return result

# Pot type sizing (in BB)
POT_SIZING = {
    "srp":  {"pot_bb": 5.5,  "invested_bb": 2.5},   # single-raised pot
    "3bet": {"pot_bb": 22.5, "invested_bb": 9.0},    # 3bet pot
    "4bet": {"pot_bb": 55.0, "invested_bb": 25.0},   # 4bet pot
}

# Which pot types to generate per depth
POT_TYPES_BY_DEPTH = {
    "100bb": ["srp", "3bet", "4bet"],
    "250bb": ["srp", "3bet"],
    "400bb": ["srp", "3bet"],
}

# How many flops per category per depth (limits total count)
FLOP_COUNTS = {
    "100bb": {k: len(v) for k, v in REPRESENTATIVE_FLOPS.items()},  # all flops
    "250bb": {k: max(3, len(v) // 2) for k, v in REPRESENTATIVE_FLOPS.items()},
    "400bb": {k: max(2, len(v) // 3) for k, v in REPRESENTATIVE_FLOPS.items()},
}

# Number of turn scenarios per depth
TURN_COUNTS = {"100bb": 20, "250bb": 10, "400bb": 5}
# Number of river scenarios per depth
RIVER_COUNTS = {"100bb": 10, "250bb": 5, "400bb": 3}

# Position pairs for IP/OOP scenarios
POSITION_PAIRS = [
    ("BTN", "BB"),
    ("CO", "BB"),
    ("BTN", "SB"),
]


def _spr_category(spr: float) -> str:
    if spr < 4:
        return "low"
    elif spr < 12:
        return "mid"
    return "high"


@dataclass
class PostflopScenario:
    """A single postflop scenario to solve."""
    id: str
    stack_depth: str
    street: str
    board: list[str]
    pot_type: str
    pot_size: int
    effective_stack: int
    spr_category: str
    is_ip: bool
    position_ip: str
    position_oop: str
    is_aggressor: bool
    board_texture: str
    board_strength: str
    num_players: int = 6
    bb: int = 10
    priority: int = 5

    def output_subdir(self) -> str:
        return f"{self.street}/{self.pot_type}/{self.board_texture}_{self.board_strength}"

    def cache_key(self) -> str:
        board_str = "".join(self.board)
        ip = "ip" if self.is_ip else "oop"
        return f"postflop_{self.street}_{self.pot_type}_{board_str}_{self.stack_depth}_{ip}"


def generate_postflop_scenarios(
    stack_depths: list[str] | None = None,
    num_players: int = 6,
    bb: int = 10,
) -> list[PostflopScenario]:
    """Generate all postflop scenarios across depths and streets."""
    if stack_depths is None:
        stack_depths = ["100bb", "250bb", "400bb"]

    scenarios = []
    for depth in stack_depths:
        stack_bb = int(depth.replace("bb", ""))
        scenarios.extend(_generate_flop_scenarios(depth, stack_bb, num_players, bb))
        scenarios.extend(_generate_turn_scenarios(depth, stack_bb, num_players, bb))
        scenarios.extend(_generate_river_scenarios(depth, stack_bb, num_players, bb))

    # Sort by priority (higher = more important, solved first)
    scenarios.sort(key=lambda s: s.priority, reverse=True)
    return scenarios


def _generate_flop_scenarios(depth: str, stack_bb: int, num_players: int,
                              bb: int) -> list[PostflopScenario]:
    scenarios = []
    pot_types = POT_TYPES_BY_DEPTH.get(depth, ["srp", "3bet"])
    counts = FLOP_COUNTS.get(depth, FLOP_COUNTS["400bb"])

    for category, boards in REPRESENTATIVE_FLOPS.items():
        limit = counts.get(category, 3)
        selected_boards = boards[:limit]

        for board in selected_boards:
            texture = analyze_board(board)

            for pot_type in pot_types:
                sizing = POT_SIZING[pot_type]
                pot = int(sizing["pot_bb"] * bb)
                invested = int(sizing["invested_bb"] * bb)
                eff_stack = stack_bb * bb - invested
                spr = eff_stack / pot if pot > 0 else 0
                spr_cat = _spr_category(spr)

                for pos_ip, pos_oop in POSITION_PAIRS:
                    # Priority: srp HU highest, 4bet lowest
                    prio = {"srp": 10, "3bet": 8, "4bet": 6}[pot_type]

                    # IP scenario
                    bid = board_short_id(board)
                    scenarios.append(PostflopScenario(
                        id=f"flop_{pot_type}_{bid}_{depth}_ip_{pos_ip}{pos_oop}",
                        stack_depth=depth,
                        street="flop",
                        board=board,
                        pot_type=pot_type,
                        pot_size=pot,
                        effective_stack=eff_stack,
                        spr_category=spr_cat,
                        is_ip=True,
                        position_ip=pos_ip,
                        position_oop=pos_oop,
                        is_aggressor=True,
                        board_texture=texture.texture_category,
                        board_strength=texture.board_strength,
                        num_players=num_players,
                        bb=bb,
                        priority=prio,
                    ))

                    # OOP scenario
                    scenarios.append(PostflopScenario(
                        id=f"flop_{pot_type}_{bid}_{depth}_oop_{pos_ip}{pos_oop}",
                        stack_depth=depth,
                        street="flop",
                        board=board,
                        pot_type=pot_type,
                        pot_size=pot,
                        effective_stack=eff_stack,
                        spr_category=spr_cat,
                        is_ip=False,
                        position_ip=pos_ip,
                        position_oop=pos_oop,
                        is_aggressor=False,
                        board_texture=texture.texture_category,
                        board_strength=texture.board_strength,
                        num_players=num_players,
                        bb=bb,
                        priority=prio - 1,
                    ))

    return scenarios


def _generate_turn_scenarios(depth: str, stack_bb: int, num_players: int,
                              bb: int) -> list[PostflopScenario]:
    count = TURN_COUNTS.get(depth, 5)
    pot_types = POT_TYPES_BY_DEPTH.get(depth, ["srp", "3bet"])
    scenarios = []

    # Pick first N flops and extend with turn cards
    all_flops = []
    for boards in REPRESENTATIVE_FLOPS.values():
        all_flops.extend(boards)

    selected = all_flops[:count]

    for board in selected:
        texture = analyze_board(board)
        candidates = _TURN_CANDIDATES.get(texture.board_strength, _TURN_CANDIDATES["mid"])
        turn_cards = _pick_non_conflicting(board, candidates, 3)

        for turn_card in turn_cards:
            turn_board = board + [turn_card]
            turn_texture = analyze_board(turn_board)

            for pot_type in pot_types:
                sizing = POT_SIZING[pot_type]
                pot = int(sizing["pot_bb"] * bb * 1.5)  # pot grows on turn
                invested = int(sizing["invested_bb"] * bb)
                eff_stack = stack_bb * bb - invested
                spr = eff_stack / pot if pot > 0 else 0
                spr_cat = _spr_category(spr)

                bid = board_short_id(turn_board)
                for pos_ip, pos_oop in POSITION_PAIRS[:2]:  # fewer position pairs
                    scenarios.append(PostflopScenario(
                        id=f"turn_{pot_type}_{bid}_{depth}_ip_{pos_ip}{pos_oop}",
                        stack_depth=depth,
                        street="turn",
                        board=turn_board,
                        pot_type=pot_type,
                        pot_size=pot,
                        effective_stack=eff_stack,
                        spr_category=spr_cat,
                        is_ip=True,
                        position_ip=pos_ip,
                        position_oop=pos_oop,
                        is_aggressor=True,
                        board_texture=turn_texture.texture_category,
                        board_strength=turn_texture.board_strength,
                        num_players=num_players,
                        bb=bb,
                        priority=4,
                    ))

    return scenarios


def _generate_river_scenarios(depth: str, stack_bb: int, num_players: int,
                               bb: int) -> list[PostflopScenario]:
    count = RIVER_COUNTS.get(depth, 3)
    pot_types = POT_TYPES_BY_DEPTH.get(depth, ["srp"])
    scenarios = []

    all_flops = []
    for boards in REPRESENTATIVE_FLOPS.values():
        all_flops.extend(boards)

    selected = all_flops[:count]

    for board in selected:
        extension = _pick_non_conflicting(board, _RIVER_CANDIDATES, 2)
        if len(extension) < 2:
            continue
        river_board = board + extension
        river_texture = analyze_board(river_board[:3])  # classify by flop texture

        for pot_type in pot_types:
            sizing = POT_SIZING[pot_type]
            pot = int(sizing["pot_bb"] * bb * 2.5)  # pot grows on river
            invested = int(sizing["invested_bb"] * bb)
            eff_stack = stack_bb * bb - invested
            spr = eff_stack / pot if pot > 0 else 0
            spr_cat = _spr_category(spr)

            bid = board_short_id(river_board)
            pos_ip, pos_oop = POSITION_PAIRS[0]

            scenarios.append(PostflopScenario(
                id=f"river_{pot_type}_{bid}_{depth}_ip_{pos_ip}{pos_oop}",
                stack_depth=depth,
                street="river",
                board=river_board,
                pot_type=pot_type,
                pot_size=pot,
                effective_stack=eff_stack,
                spr_category=spr_cat,
                is_ip=True,
                position_ip=pos_ip,
                position_oop=pos_oop,
                is_aggressor=True,
                board_texture=river_texture.texture_category,
                board_strength=river_texture.board_strength,
                num_players=num_players,
                bb=bb,
                priority=2,
            ))

    return scenarios


def export_postflop_scenarios(scenarios: list[PostflopScenario], filepath: str):
    """Export scenario definitions to JSON."""
    data = []
    for s in scenarios:
        data.append({
            "id": s.id,
            "stack_depth": s.stack_depth,
            "street": s.street,
            "board": s.board,
            "pot_type": s.pot_type,
            "pot_size": s.pot_size,
            "effective_stack": s.effective_stack,
            "spr_category": s.spr_category,
            "is_ip": s.is_ip,
            "position_ip": s.position_ip,
            "position_oop": s.position_oop,
            "is_aggressor": s.is_aggressor,
            "board_texture": s.board_texture,
            "board_strength": s.board_strength,
            "priority": s.priority,
        })
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)


def postflop_scenario_summary(scenarios: list[PostflopScenario]) -> dict:
    """Summarize generated scenarios."""
    by_type = {}
    by_depth = {}
    by_street = {}
    by_texture = {}
    for s in scenarios:
        by_type[s.pot_type] = by_type.get(s.pot_type, 0) + 1
        by_depth[s.stack_depth] = by_depth.get(s.stack_depth, 0) + 1
        by_street[s.street] = by_street.get(s.street, 0) + 1
        by_texture[s.board_texture] = by_texture.get(s.board_texture, 0) + 1
    return {
        "total": len(scenarios),
        "by_pot_type": by_type,
        "by_depth": by_depth,
        "by_street": by_street,
        "by_texture": by_texture,
    }
