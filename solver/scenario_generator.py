"""Preflop scenario generator for batch precomputation.

Generates all meaningful preflop scenarios organized by stack depth and position.
Covers: open-raise, vs_raise, vs_3bet, 4bet, squeeze, cold_4bet, iso_raise,
and detailed BB/SB defense with varying raise sizes.
"""
import json
import os
from dataclasses import dataclass, field, asdict


POSITIONS_6MAX = ["LJ", "HJ", "CO", "BTN", "SB", "BB"]
POSITIONS_9MAX = ["UTG", "UTG+1", "LJ", "HJ", "CO", "BTN", "SB", "BB"]
POSITIONS_HU = ["BTN/SB", "BB"]

STACK_DEPTHS = ["100bb", "250bb", "400bb"]

# Priority: higher = solved first
SCENARIO_PRIORITY = {
    "open_raise": 10,
    "vs_raise": 8,
    "vs_3bet": 6,
    "4bet": 5,
    "squeeze": 4,
    "cold_4bet": 3,
    "bb_defense": 7,
    "sb_defense": 7,
    "iso_raise": 2,
}


@dataclass
class Scenario:
    """A single solver scenario to precompute."""
    id: str
    scenario_type: str
    stack_depth: str
    position: str              # hero's position
    num_players: int
    bb: int = 10
    # For vs_raise / vs_3bet scenarios
    raiser_position: str = ""
    raise_size_bb: float = 3.0
    # For vs_3bet / 4bet scenarios
    three_bet_position: str = ""
    three_bet_size_bb: float = 10.0
    # For 4bet / squeeze scenarios
    four_bet_position: str = ""
    four_bet_size_bb: float = 25.0
    # Original opener (for squeeze/cold_4bet context)
    opener_position: str = ""
    # Action sequence (documentation)
    action_sequence: list[dict] = field(default_factory=list)
    # Priority
    priority: int = 5

    def to_dict(self) -> dict:
        return asdict(self)

    def cache_key(self) -> str:
        return f"preflop_{self.scenario_type}_{self.position}_{self.num_players}p_{self.stack_depth}"

    def output_subdir(self) -> str:
        """Subdirectory within the depth folder."""
        type_to_dir = {
            "open_raise": "open",
            "vs_raise": "vs_raise",
            "vs_3bet": "vs_3bet",
            "4bet": "4bet",
            "5bet": "5bet",
            "squeeze": "special",
            "cold_4bet": "special",
            "iso_raise": "special",
            "bb_defense": "defense",
            "sb_defense": "defense",
        }
        return type_to_dir.get(self.scenario_type, "other")


def _clean_pos(pos: str) -> str:
    """Normalize position names."""
    if pos == "BTN/SB":
        return "BTN"
    return pos


# ============================================================
# Open-raise
# ============================================================

def generate_open_raise_scenarios(num_players: int = 6,
                                   stack_depths: list[str] | None = None) -> list[Scenario]:
    if stack_depths is None:
        stack_depths = STACK_DEPTHS

    positions = POSITIONS_6MAX if num_players <= 6 else POSITIONS_9MAX
    if num_players == 2:
        positions = POSITIONS_HU

    scenarios = []
    for depth in stack_depths:
        for pos in positions:
            pos_key = _clean_pos(pos)
            if pos_key == "BB":
                continue

            scenarios.append(Scenario(
                id=f"open_{pos_key.lower()}_{depth}_{num_players}p",
                scenario_type="open_raise",
                stack_depth=depth,
                position=pos_key,
                num_players=num_players,
                priority=SCENARIO_PRIORITY["open_raise"],
                action_sequence=[
                    {"position": pos_key, "action": "raise", "amount": "2.5-3bb"},
                ],
            ))

    return scenarios


# ============================================================
# vs_raise (facing a single open-raise)
# ============================================================

def generate_vs_raise_scenarios(num_players: int = 6,
                                 stack_depths: list[str] | None = None) -> list[Scenario]:
    if stack_depths is None:
        stack_depths = STACK_DEPTHS

    positions = POSITIONS_6MAX if num_players <= 6 else POSITIONS_9MAX
    if num_players == 2:
        positions = POSITIONS_HU

    scenarios = []
    for depth in stack_depths:
        for i, pos in enumerate(positions):
            pos_key = _clean_pos(pos)
            for j, raiser in enumerate(positions):
                if j >= i:
                    continue
                raiser_key = _clean_pos(raiser)
                if pos_key == "BB" and raiser_key == "SB":
                    continue  # handled by bb_defense

                scenarios.append(Scenario(
                    id=f"vs_raise_{pos_key.lower()}_vs_{raiser_key.lower()}_{depth}_{num_players}p",
                    scenario_type="vs_raise",
                    stack_depth=depth,
                    position=pos_key,
                    num_players=num_players,
                    raiser_position=raiser_key,
                    raise_size_bb=3.0,
                    priority=SCENARIO_PRIORITY["vs_raise"],
                    action_sequence=[
                        {"position": raiser_key, "action": "raise", "amount": "3bb"},
                        {"position": pos_key, "action": "?"},
                    ],
                ))

    return scenarios


# ============================================================
# vs_3bet (facing a 3bet after we opened)
# ============================================================

def generate_vs_3bet_scenarios(num_players: int = 6,
                                stack_depths: list[str] | None = None) -> list[Scenario]:
    """Generate scenarios where hero opened and faces a 3bet."""
    if stack_depths is None:
        stack_depths = STACK_DEPTHS

    positions = POSITIONS_6MAX if num_players <= 6 else POSITIONS_9MAX
    # 3bet sizes to test (in bb)
    three_bet_sizes = [9.0, 10.5, 12.0]  # 3x, 3.5x, 4x the 3bb open

    # Only test a subset at 250bb/400bb to reduce total count
    three_bet_sizes_250 = [10.5]
    three_bet_sizes_400 = [10.5]

    scenarios = []
    for depth in stack_depths:
        sizes = three_bet_sizes
        if depth == "250bb":
            sizes = three_bet_sizes_250
        elif depth == "400bb":
            sizes = three_bet_sizes_400

        for opener in positions:
            opener_key = _clean_pos(opener)
            if opener_key == "BB":
                continue

            for i, pos in enumerate(positions):
                pos_key = _clean_pos(pos)
                # 3bet position must be after opener
                opener_idx = positions.index(opener) if opener in positions else -1
                pos_idx = positions.index(pos) if pos in positions else -1
                if pos_idx <= opener_idx:
                    continue
                if pos_key == opener_key:
                    continue
                # Skip BB 3betting (uncommon, handled by defense)
                if pos_key == "BB":
                    continue

                for size in sizes:
                    size_label = str(int(size))
                    scenarios.append(Scenario(
                        id=f"vs_3bet_{opener_key.lower()}_vs_{pos_key.lower()}_{size_label}bb_{depth}_{num_players}p",
                        scenario_type="vs_3bet",
                        stack_depth=depth,
                        position=opener_key,
                        num_players=num_players,
                        raiser_position=opener_key,
                        raise_size_bb=3.0,
                        three_bet_position=pos_key,
                        three_bet_size_bb=size,
                        priority=SCENARIO_PRIORITY["vs_3bet"],
                        action_sequence=[
                            {"position": opener_key, "action": "raise", "amount": "3bb"},
                            {"position": pos_key, "action": "3bet", "amount": f"{size}bb"},
                            {"position": opener_key, "action": "?"},
                        ],
                    ))

    return scenarios


# ============================================================
# 4bet (after we 3bet and face a 4bet)
# ============================================================

def generate_4bet_scenarios(num_players: int = 6,
                             stack_depths: list[str] | None = None) -> list[Scenario]:
    """Generate 4bet scenarios: opener raises, hero 3bets, opener 4bets."""
    if stack_depths is None:
        stack_depths = STACK_DEPTHS

    positions = POSITIONS_6MAX if num_players <= 6 else POSITIONS_9MAX
    four_bet_sizes = [25.0, 30.0]  # ~2.5x and 3x the 3bet

    # Only at 100bb for now
    scenarios = []
    for depth in stack_depths:
        sizes = four_bet_sizes if depth == "100bb" else [25.0]

        for opener in positions:
            opener_key = _clean_pos(opener)
            if opener_key == "BB":
                continue

            for pos in positions:
                pos_key = _clean_pos(pos)
                opener_idx = positions.index(opener) if opener in positions else -1
                pos_idx = positions.index(pos) if pos in positions else -1
                if pos_idx <= opener_idx:
                    continue
                if pos_key in (opener_key, "BB"):
                    continue

                for fb_size in sizes:
                    scenarios.append(Scenario(
                        id=f"4bet_{pos_key.lower()}_vs_{opener_key.lower()}_{int(fb_size)}bb_{depth}_{num_players}p",
                        scenario_type="4bet",
                        stack_depth=depth,
                        position=pos_key,
                        num_players=num_players,
                        opener_position=opener_key,
                        raise_size_bb=3.0,
                        three_bet_position=pos_key,
                        three_bet_size_bb=10.5,
                        four_bet_position=opener_key,
                        four_bet_size_bb=fb_size,
                        priority=SCENARIO_PRIORITY["4bet"],
                        action_sequence=[
                            {"position": opener_key, "action": "raise", "amount": "3bb"},
                            {"position": pos_key, "action": "3bet", "amount": "10.5bb"},
                            {"position": opener_key, "action": "4bet", "amount": f"{fb_size}bb"},
                            {"position": pos_key, "action": "?"},
                        ],
                    ))

    return scenarios


# ============================================================
# Squeeze (cold 3bet after raise + call)
# ============================================================

def generate_squeeze_scenarios(num_players: int = 6,
                                stack_depths: list[str] | None = None) -> list[Scenario]:
    """Generate squeeze scenarios: EP raises, MP calls, hero squeezes from BTN/SB/BB."""
    if stack_depths is None:
        stack_depths = STACK_DEPTHS

    # Squeeze positions: late positions that can squeeze
    squeeze_positions = ["CO", "BTN", "SB", "BB"]
    openers = ["LJ", "HJ", "CO"]  # common open positions
    callers = ["CO", "BTN", "BB"]  # common cold-call positions

    scenarios = []
    for depth in stack_depths:
        for opener in openers:
            for caller in callers:
                if caller == opener:
                    continue
                for squeezer in squeeze_positions:
                    if squeezer in (opener, caller):
                        continue

                    squeeze_size = 10.5  # ~3.5x the open
                    scenarios.append(Scenario(
                        id=f"squeeze_{squeezer.lower()}_vs_{opener.lower()}_{caller.lower()}_{depth}_{num_players}p",
                        scenario_type="squeeze",
                        stack_depth=depth,
                        position=squeezer,
                        num_players=num_players,
                        raiser_position=opener,
                        raise_size_bb=3.0,
                        three_bet_position=squeezer,
                        three_bet_size_bb=squeeze_size,
                        opener_position=opener,
                        priority=SCENARIO_PRIORITY["squeeze"],
                        action_sequence=[
                            {"position": opener, "action": "raise", "amount": "3bb"},
                            {"position": caller, "action": "call", "amount": "3bb"},
                            {"position": squeezer, "action": "? (squeeze)"},
                        ],
                    ))

    return scenarios


# ============================================================
# Cold 4bet (facing raise + 3bet, cold 4bet)
# ============================================================

def generate_cold_4bet_scenarios(num_players: int = 6,
                                  stack_depths: list[str] | None = None) -> list[Scenario]:
    """Generate cold 4bet scenarios: opener raises, 3better 3bets, hero cold 4bets."""
    if stack_depths is None:
        stack_depths = ["100bb"]  # only at 100bb

    cold_4bet_positions = ["BB", "SB"]  # most common
    scenarios = []
    for depth in stack_depths:
        for opener in ["LJ", "HJ", "CO"]:
            for three_better in ["CO", "BTN", "SB"]:
                if three_better == opener:
                    continue
                for hero in cold_4bet_positions:
                    if hero in (opener, three_better):
                        continue

                    scenarios.append(Scenario(
                        id=f"cold_4bet_{hero.lower()}_vs_{opener.lower()}_{three_better.lower()}_{depth}_{num_players}p",
                        scenario_type="cold_4bet",
                        stack_depth=depth,
                        position=hero,
                        num_players=num_players,
                        opener_position=opener,
                        raiser_position=opener,
                        raise_size_bb=3.0,
                        three_bet_position=three_better,
                        three_bet_size_bb=10.5,
                        four_bet_position=hero,
                        four_bet_size_bb=25.0,
                        priority=SCENARIO_PRIORITY["cold_4bet"],
                        action_sequence=[
                            {"position": opener, "action": "raise", "amount": "3bb"},
                            {"position": three_better, "action": "3bet", "amount": "10.5bb"},
                            {"position": hero, "action": "? (cold 4bet)"},
                        ],
                    ))

    return scenarios


# ============================================================
# BB defense (detailed, varying raise sizes)
# ============================================================

def generate_bb_defense_scenarios(stack_depths: list[str] | None = None,
                                   num_players: int = 6) -> list[Scenario]:
    if stack_depths is None:
        stack_depths = STACK_DEPTHS

    positions = POSITIONS_6MAX if num_players <= 6 else POSITIONS_9MAX
    raiser_positions = [p for p in positions if p not in ("BB", "BTN/SB")]

    # Different raise sizes to defend against
    raise_sizes_by_depth = {
        "100bb": [2.0, 2.5, 3.0, 3.5, 4.0],  # comprehensive
        "250bb": [2.5, 3.0, 3.5],
        "400bb": [2.5, 3.0],
    }

    scenarios = []
    for depth in stack_depths:
        sizes = raise_sizes_by_depth.get(depth, [3.0])
        for raiser in raiser_positions:
            for size in sizes:
                size_label = f"{size:.1f}".replace(".", "") + "bb"
                scenarios.append(Scenario(
                    id=f"bb_def_vs_{raiser.lower()}_{size_label}_{depth}_{num_players}p",
                    scenario_type="bb_defense",
                    stack_depth=depth,
                    position="BB",
                    num_players=num_players,
                    raiser_position=raiser,
                    raise_size_bb=size,
                    priority=SCENARIO_PRIORITY["bb_defense"],
                    action_sequence=[
                        {"position": raiser, "action": "raise", "amount": f"{size}bb"},
                        {"position": "BB", "action": "?"},
                    ],
                ))

    return scenarios


# ============================================================
# SB defense (detailed)
# ============================================================

def generate_sb_defense_scenarios(stack_depths: list[str] | None = None,
                                   num_players: int = 6) -> list[Scenario]:
    if stack_depths is None:
        stack_depths = STACK_DEPTHS

    positions = POSITIONS_6MAX if num_players <= 6 else POSITIONS_9MAX
    raiser_positions = [p for p in positions if p not in ("SB", "BB", "BTN/SB")]

    # SB completing vs different raise sizes
    raise_sizes_by_depth = {
        "100bb": [2.5, 3.0, 3.5],
        "250bb": [3.0],
        "400bb": [3.0],
    }

    scenarios = []
    for depth in stack_depths:
        sizes = raise_sizes_by_depth.get(depth, [3.0])

        # SB completing (no raise)
        scenarios.append(Scenario(
            id=f"sb_complete_{depth}_{num_players}p",
            scenario_type="sb_defense",
            stack_depth=depth,
            position="SB",
            num_players=num_players,
            raiser_position="",
            raise_size_bb=0.5,
            priority=SCENARIO_PRIORITY["sb_defense"],
            action_sequence=[
                {"position": "SB", "action": "complete or raise?"},
            ],
        ))

        for raiser in raiser_positions:
            for size in sizes:
                size_label = f"{size:.1f}".replace(".", "") + "bb"
                scenarios.append(Scenario(
                    id=f"sb_def_vs_{raiser.lower()}_{size_label}_{depth}_{num_players}p",
                    scenario_type="sb_defense",
                    stack_depth=depth,
                    position="SB",
                    num_players=num_players,
                    raiser_position=raiser,
                    raise_size_bb=size,
                    priority=SCENARIO_PRIORITY["sb_defense"],
                    action_sequence=[
                        {"position": raiser, "action": "raise", "amount": f"{size}bb"},
                        {"position": "SB", "action": "?"},
                    ],
                ))

    return scenarios


# ============================================================
# Iso-raise (raising after limpers)
# ============================================================

def generate_iso_raise_scenarios(num_players: int = 6,
                                  stack_depths: list[str] | None = None) -> list[Scenario]:
    """Generate iso-raise scenarios: limper(s) in front, hero raises."""
    if stack_depths is None:
        stack_depths = ["100bb"]  # only at 100bb

    # Common iso positions and limper positions
    iso_positions = ["CO", "BTN", "SB"]
    limper_positions = ["LJ", "HJ", "UTG", "UTG+1"]

    scenarios = []
    for depth in stack_depths:
        for iso_pos in iso_positions:
            for limper in limper_positions:
                # Iso position must be after limper
                all_pos = POSITIONS_6MAX if num_players <= 6 else POSITIONS_9MAX
                if limper not in all_pos or iso_pos not in all_pos:
                    continue
                limper_idx = all_pos.index(limper)
                iso_idx = all_pos.index(iso_pos)
                if iso_idx <= limper_idx:
                    continue

                scenarios.append(Scenario(
                    id=f"iso_{iso_pos.lower()}_vs_{limper.lower()}_limp_{depth}_{num_players}p",
                    scenario_type="iso_raise",
                    stack_depth=depth,
                    position=iso_pos,
                    num_players=num_players,
                    raiser_position=limper,
                    raise_size_bb=0.5,  # limper just limped
                    priority=SCENARIO_PRIORITY["iso_raise"],
                    action_sequence=[
                        {"position": limper, "action": "limp", "amount": "0.5bb"},
                        {"position": iso_pos, "action": "? (iso-raise)"},
                    ],
                ))

    return scenarios


# ============================================================
# Generate all scenarios
# ============================================================

def generate_all_scenarios(num_players: int = 6,
                            stack_depths: list[str] | None = None) -> list[Scenario]:
    """Generate all preflop scenarios for precomputation."""
    scenarios = []
    scenarios.extend(generate_open_raise_scenarios(num_players, stack_depths))
    scenarios.extend(generate_vs_raise_scenarios(num_players, stack_depths))
    scenarios.extend(generate_vs_3bet_scenarios(num_players, stack_depths))
    scenarios.extend(generate_4bet_scenarios(num_players, stack_depths))
    scenarios.extend(generate_squeeze_scenarios(num_players, stack_depths))
    scenarios.extend(generate_cold_4bet_scenarios(num_players, stack_depths))
    scenarios.extend(generate_bb_defense_scenarios(stack_depths, num_players))
    scenarios.extend(generate_sb_defense_scenarios(stack_depths, num_players))
    scenarios.extend(generate_iso_raise_scenarios(num_players, stack_depths))

    # Sort by priority (highest first), then by depth (100bb first)
    depth_order = {"100bb": 0, "250bb": 1, "400bb": 2}
    scenarios.sort(key=lambda s: (-s.priority, depth_order.get(s.stack_depth, 9)))

    return scenarios


def export_scenarios(scenarios: list[Scenario], filepath: str) -> None:
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    data = [s.to_dict() for s in scenarios]
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)


def load_scenarios(filepath: str) -> list[Scenario]:
    with open(filepath) as f:
        data = json.load(f)
    return [Scenario(**d) for d in data]


def scenario_summary(scenarios: list[Scenario]) -> dict:
    by_type = {}
    by_depth = {}
    for s in scenarios:
        by_type[s.scenario_type] = by_type.get(s.scenario_type, 0) + 1
        by_depth[s.stack_depth] = by_depth.get(s.stack_depth, 0) + 1

    return {
        "total": len(scenarios),
        "by_type": by_type,
        "by_depth": by_depth,
    }
