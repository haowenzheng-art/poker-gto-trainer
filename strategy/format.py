"""Strategy format definitions.

All solver outputs (TexasSolver or fallback) conform to these types,
ensuring the rest of the system is solver-agnostic.
"""
from dataclasses import dataclass, field
from enum import Enum


class Street(str, Enum):
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"


class Position(str, Enum):
    UTG = "UTG"
    UTG1 = "UTG+1"
    LJ = "LJ"
    HJ = "HJ"
    CO = "CO"
    BTN = "BTN"
    SB = "SB"
    BB = "BB"


# Canonical 169 preflop hand names
RANKS = "23456789TJQKA"
ALL_HANDS: list[str] = []

# Pairs
for r in reversed(RANKS):
    ALL_HANDS.append(r + r)

# Suited + offsuit (higher rank first, e.g. AKs not KAs)
for i, hi in enumerate(reversed(RANKS)):  # hi = A, K, Q, ... 2
    for lo in reversed(RANKS):
        if RANKS.index(hi) <= RANKS.index(lo):  # skip pairs and lo > hi
            continue
        ALL_HANDS.append(hi + lo + "s")
        ALL_HANDS.append(hi + lo + "o")


@dataclass
class HandStrategy:
    """Strategy for a single hand in a specific scenario."""
    actions: dict[str, float] = field(default_factory=dict)  # {action: frequency}
    ev: float = 0.0
    is_mixed: bool = False    # True if multiple actions have non-zero frequency
    combo_count: int = 0      # Real combos accounting for board blocking (postflop)

    def dominant_action(self) -> str:
        return max(self.actions, key=self.actions.get, default="fold")

    def validate(self) -> list[str]:
        errors = []
        total = sum(self.actions.values())
        if abs(total - 1.0) > 0.05:
            errors.append(f"Action frequencies sum to {total:.3f}, expected ~1.0")
        for action, freq in self.actions.items():
            if freq < -0.01 or freq > 1.01:
                errors.append(f"Invalid frequency {freq} for action {action}")
        return errors


@dataclass
class RaiseSize:
    min: int = 0
    max: int = 0
    default: int = 0
    bet_sizes: list[float] = field(default_factory=list)  # Pot fractions: [0.33, 0.5, 0.75, 1.0]


@dataclass
class StrategyMetadata:
    stack_depth: str = "100bb"       # "100bb", "250bb", "400bb"
    num_players: int = 6
    position: str = "CO"             # hero position
    scenario: str = "open_raise"     # scenario type
    street: str = "preflop"
    board: list[str] = field(default_factory=list)
    solver: str = "fallback"         # "TexasSolver" or "fallback"
    accuracy: float = 0.0           # solver convergence
    pot: int = 0
    effective_stack: int = 0
    action_sequence: list[dict] = field(default_factory=list)
    # Postflop-specific fields
    pot_type: str = ""               # "srp", "3bet", "4bet"
    position_ip: str = ""            # IP position
    position_oop: str = ""           # OOP position
    is_ip: bool | None = None        # None for preflop
    spr_category: str = ""           # "low" (<4), "mid" (4-12), "high" (>12)
    board_texture: str = ""          # "dry", "semi_wet", "wet"
    range_advantage: float = 0.0     # IP range advantage 0-1
    nut_advantage: float = 0.0       # IP nut advantage 0-1


@dataclass
class StrategyResult:
    """Complete strategy for a scenario."""
    metadata: StrategyMetadata = field(default_factory=StrategyMetadata)
    strategy: dict[str, HandStrategy] = field(default_factory=dict)  # {hand_name: HandStrategy}
    raise_size: RaiseSize = field(default_factory=RaiseSize)

    def get_hand(self, hand_name: str) -> HandStrategy | None:
        return self.strategy.get(hand_name)

    def get_action(self, hand_name: str) -> str:
        hs = self.strategy.get(hand_name)
        if hs:
            return hs.dominant_action()
        return "fold"

    def get_action_freq(self, hand_name: str, action: str) -> float:
        hs = self.strategy.get(hand_name)
        if hs:
            return hs.actions.get(action, 0.0)
        return 0.0

    def hand_count(self) -> int:
        return len(self.strategy)

    def to_dict(self) -> dict:
        """Serialize to JSON-compatible dict."""
        meta = {
                "stack_depth": self.metadata.stack_depth,
                "num_players": self.metadata.num_players,
                "position": self.metadata.position,
                "scenario": self.metadata.scenario,
                "street": self.metadata.street,
                "board": self.metadata.board,
                "solver": self.metadata.solver,
                "accuracy": self.metadata.accuracy,
                "pot": self.metadata.pot,
                "effective_stack": self.metadata.effective_stack,
                "action_sequence": self.metadata.action_sequence,
                "pot_type": self.metadata.pot_type,
                "position_ip": self.metadata.position_ip,
                "position_oop": self.metadata.position_oop,
                "is_ip": self.metadata.is_ip,
                "spr_category": self.metadata.spr_category,
                "board_texture": self.metadata.board_texture,
                "range_advantage": self.metadata.range_advantage,
                "nut_advantage": self.metadata.nut_advantage,
            }
        return {
            "metadata": meta,
            "strategy": {
                hand: {
                    "actions": hs.actions,
                    "ev": hs.ev,
                    "is_mixed": hs.is_mixed,
                    "combo_count": hs.combo_count,
                }
                for hand, hs in self.strategy.items()
            },
            "raise_size": {
                "min": self.raise_size.min,
                "max": self.raise_size.max,
                "default": self.raise_size.default,
                "bet_sizes": self.raise_size.bet_sizes,
            },
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StrategyResult":
        meta = data.get("metadata", {})
        metadata = StrategyMetadata(
            stack_depth=meta.get("stack_depth", "100bb"),
            num_players=meta.get("num_players", 6),
            position=meta.get("position", "CO"),
            scenario=meta.get("scenario", "open_raise"),
            street=meta.get("street", "preflop"),
            board=meta.get("board", []),
            solver=meta.get("solver", "fallback"),
            accuracy=meta.get("accuracy", 0.0),
            pot=meta.get("pot", 0),
            effective_stack=meta.get("effective_stack", 0),
            action_sequence=meta.get("action_sequence", []),
            pot_type=meta.get("pot_type", ""),
            position_ip=meta.get("position_ip", ""),
            position_oop=meta.get("position_oop", ""),
            is_ip=meta.get("is_ip"),
            spr_category=meta.get("spr_category", ""),
            board_texture=meta.get("board_texture", ""),
            range_advantage=meta.get("range_advantage", 0.0),
            nut_advantage=meta.get("nut_advantage", 0.0),
        )

        strategy = {}
        for hand, hs_data in data.get("strategy", {}).items():
            strategy[hand] = HandStrategy(
                actions=hs_data.get("actions", {}),
                ev=hs_data.get("ev", 0.0),
                is_mixed=hs_data.get("is_mixed", False),
                combo_count=hs_data.get("combo_count", 0),
            )

        rs = data.get("raise_size", {})
        raise_size = RaiseSize(
            min=rs.get("min", 0),
            max=rs.get("max", 0),
            default=rs.get("default", 0),
            bet_sizes=rs.get("bet_sizes", []),
        )

        return cls(metadata=metadata, strategy=strategy, raise_size=raise_size)
