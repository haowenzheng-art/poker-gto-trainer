from treys import Evaluator as TreysEvaluator, Card


_evaluator = TreysEvaluator()

# treys rank class: 0=best, 9=worst
HAND_NAMES = {
    0: "Royal Flush",
    1: "Straight Flush",
    2: "Four of a Kind",
    3: "Full House",
    4: "Flush",
    5: "Straight",
    6: "Three of a Kind",
    7: "Two Pair",
    8: "One Pair",
    9: "High Card",
}


class HandResult:
    """Result of evaluating a hand."""
    __slots__ = ('rank', 'score', 'name')

    def __init__(self, rank: int, score: int):
        self.rank = rank      # lower is better in treys
        self.score = score    # treys overall score
        self.name = HAND_NAMES.get(rank, f"Rank {rank}")

    def __lt__(self, other):
        return self.score < other.score

    def __eq__(self, other):
        return self.score == other.score

    def __repr__(self):
        return f"{self.name} (score={self.score})"


def evaluate_hand(hand: tuple[int, int] | list[int], board: list[int]) -> HandResult:
    """Evaluate a 2-card hand against a board (3-5 cards). Returns HandResult."""
    hand_list = list(hand)
    score = _evaluator.evaluate(board, hand_list)
    rank = _evaluator.get_rank_class(score)
    return HandResult(rank, score)


def evaluate_showdown(players_hands: dict[int, tuple[int, int]], board: list[int]) -> dict[int, HandResult]:
    """Evaluate all hands at showdown. Returns {seat: HandResult}."""
    results = {}
    for seat, hand in players_hands.items():
        results[seat] = evaluate_hand(hand, board)
    return results


def equity_montecarlo(hand: tuple[int, int], board: list[int],
                      num_opponents: int = 1, simulations: int = 1000) -> float:
    """Estimate equity via Monte Carlo simulation."""
    import random
    from engine.deck import make_card, RANKS, SUITS

    # Build remaining deck excluding known cards
    known = set(hand) | set(board)
    remaining = [make_card(r, s) for r in RANKS for s in SUITS
                 if make_card(r, s) not in known]

    wins = 0
    ties = 0

    for _ in range(simulations):
        random.shuffle(remaining)
        idx = 0

        # Deal remaining board cards
        sim_board = list(board)
        while len(sim_board) < 5:
            sim_board.append(remaining[idx])
            idx += 1

        # Deal opponent hands
        opp_hands = []
        for _ in range(num_opponents):
            opp_hands.append((remaining[idx], remaining[idx + 1]))
            idx += 2

        hero_score = _evaluator.evaluate(sim_board, list(hand))
        opp_scores = [_evaluator.evaluate(sim_board, list(oh)) for oh in opp_hands]

        best_opp = min(opp_scores)  # lower is better
        if hero_score < best_opp:
            wins += 1
        elif hero_score == best_opp:
            ties += 1

    return (wins + ties * 0.5) / simulations
