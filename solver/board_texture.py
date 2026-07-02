"""Board texture analyzer: classify flop/turn/river boards for GTO strategy.

Categorizes boards by suit distribution (rainbow/two-tone/monotone),
rank structure (paired/trip), wetness, connectivity, and strength.
"""
from dataclasses import dataclass

from engine.deck import RANKS, SUITS, make_card


RANK_VALUE = {r: i for i, r in enumerate(RANKS)}  # 2=0 ... A=12


@dataclass(frozen=True)
class BoardTexture:
    board: tuple[str, ...]
    street: str

    is_rainbow: bool
    is_two_tone: bool
    is_monotone: bool
    is_paired: bool
    is_trip: bool

    high_card_rank: int       # 0-12
    wetness_score: float      # 0.0 (dry) to 1.0 (wet)
    connectivity_score: float # 0.0 (disconnected) to 1.0 (connected)

    texture_category: str     # "dry", "semi_wet", "wet"
    board_strength: str       # "high", "mid", "low"


def analyze_board(board: list[str]) -> BoardTexture:
    """Analyze a board's texture properties.

    Args:
        board: List of card strings like ["As", "Kd", "7s"].
    """
    ranks = [c[0] for c in board]
    suits = [c[1] for c in board]
    street = {3: "flop", 4: "turn", 5: "river"}.get(len(board), "flop")

    # Suit distribution
    suit_counts = {}
    for s in suits:
        suit_counts[s] = suit_counts.get(s, 0) + 1
    max_suit_count = max(suit_counts.values())

    is_monotone = max_suit_count >= 3 and len(board) >= 3
    is_two_tone = not is_monotone and max_suit_count >= 2
    is_rainbow = max_suit_count == 1

    # Rank structure
    rank_counts = {}
    for r in ranks:
        rank_counts[r] = rank_counts.get(r, 0) + 1
    max_rank_count = max(rank_counts.values())

    is_trip = max_rank_count >= 3
    is_paired = not is_trip and max_rank_count >= 2

    # High card
    high_card_rank = max(RANK_VALUE[r] for r in ranks)

    # Connectivity
    connectivity = _compute_connectivity(ranks)

    # Wetness
    wetness = _compute_wetness(ranks, suits, is_monotone, is_two_tone, is_paired)

    # Categories
    if wetness < 0.3:
        texture_category = "dry"
    elif wetness < 0.6:
        texture_category = "semi_wet"
    else:
        texture_category = "wet"

    if high_card_rank >= 11:  # K or A
        board_strength = "high"
    elif high_card_rank >= 8:  # T or Q
        board_strength = "mid"
    else:
        board_strength = "low"

    return BoardTexture(
        board=tuple(board),
        street=street,
        is_rainbow=is_rainbow,
        is_two_tone=is_two_tone,
        is_monotone=is_monotone,
        is_paired=is_paired,
        is_trip=is_trip,
        high_card_rank=high_card_rank,
        wetness_score=round(wetness, 3),
        connectivity_score=round(connectivity, 3),
        texture_category=texture_category,
        board_strength=board_strength,
    )


def _compute_connectivity(ranks: list[str]) -> float:
    """Score how connected the board ranks are (0-1)."""
    values = sorted(RANK_VALUE[r] for r in ranks)
    if len(values) < 2:
        return 0.0

    total_gap = 0
    count = 0
    for i in range(1, len(values)):
        gap = values[i] - values[i - 1]
        total_gap += gap
        count += 1

    avg_gap = total_gap / count if count > 0 else 0
    # Max avg gap is 12 (2 and A), min is 1 (fully connected)
    # Score: 1.0 = no gaps, 0.0 = max gap
    return max(0.0, min(1.0, 1.0 - (avg_gap - 1) / 10))


def _compute_wetness(ranks: list[str], suits: list[str],
                     is_monotone: bool, is_two_tone: bool,
                     is_paired: bool) -> float:
    """Score board wetness (0-1). Considers flush draws, straight draws, connectivity."""
    score = 0.0

    # Flush draw potential
    if is_monotone:
        score += 0.40
    elif is_two_tone:
        score += 0.20

    # Connectivity contribution (straight draw potential)
    values = sorted(RANK_VALUE[r] for r in ranks)
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            gap = values[j] - values[i]
            if gap <= 3:
                score += 0.08
            elif gap <= 4:
                score += 0.04
    score = min(score, 0.40 + 0.25)  # cap connectivity contribution

    # Paired boards reduce draw value
    if is_paired:
        score -= 0.10

    return max(0.0, min(1.0, score))


def board_short_id(board: list[str]) -> str:
    """Short identifier for a board, e.g. ['As','Kd','7s'] → 'AK7s'."""
    ranks = "".join(c[0] for c in board)
    suits_unique = set(c[1] for c in board)
    suit_suffix = ""
    if len(suits_unique) == 1:
        suit_suffix = board[0][1]
    elif len(suits_unique) == 2 and len(board) == 3:
        # Two-tone: use the duplicated suit
        suit_counts = {}
        for c in board:
            suit_counts[c[1]] = suit_counts.get(c[1], 0) + 1
        for s, cnt in suit_counts.items():
            if cnt == 2:
                suit_suffix = s
                break
    return ranks + suit_suffix
