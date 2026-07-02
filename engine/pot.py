"""Pot management including side pots for all-in scenarios.

Side pot logic:
- When a player goes all-in, they can only win up to the amount they
  contributed from each other player.
- Multiple all-ins at different levels create multiple side pots.
- We compute pots at showdown or when betting ends.
"""
from models.player import Player


class PotManager:
    """Manages the main pot and side pots."""

    def __init__(self):
        self.pots: list[dict] = []  # [{amount: int, eligible_seats: set[int]}]

    def reset(self):
        self.pots = []

    def calculate_pots(self, players: list[Player]) -> list[dict]:
        """Calculate main pot and side pots from all-in scenarios.

        Returns list of {amount, eligible_seats} sorted from main pot to last side pot.
        """
        # Get all active or all-in players with their total bets
        contributors = []
        for p in players:
            if p.total_bet > 0:
                contributors.append((p.seat, p.total_bet, p.is_active or p.is_all_in))

        if not contributors:
            return []

        # Sort by total_bet ascending
        contributors.sort(key=lambda x: x[1])

        pots = []
        previous_level = 0

        for i, (seat, bet, eligible) in enumerate(contributors):
            if bet > previous_level:
                # New pot level
                level = bet
                # All players who bet at least this much contribute to this pot
                num_contributors = sum(1 for s, b, _ in contributors if b >= level)
                pot_amount = (level - previous_level) * num_contributors

                # Eligible: players who are still active/all-in at this level
                eligible_seats = set()
                for s, b, is_in in contributors:
                    if is_in and b >= level:
                        eligible_seats.add(s)

                if pot_amount > 0:
                    pots.append({
                        'amount': pot_amount,
                        'eligible_seats': eligible_seats,
                    })

                previous_level = level

        self.pots = pots
        return pots

    def distribute(self, players: list[Player], hand_results: dict[int, 'HandResult']) -> list[dict]:
        """Distribute pot(s) to winner(s) based on hand evaluation.

        Returns list of {pot_index, amount, winners}.
        """
        self.calculate_pots(players)
        distributions = []

        for i, pot in enumerate(self.pots):
            eligible = pot['eligible_seats']
            eligible_results = {s: r for s, r in hand_results.items() if s in eligible}

            if not eligible_results:
                continue

            best_score = min(r.score for r in eligible_results.values())
            winners = [s for s, r in eligible_results.items() if r.score == best_score]

            share = pot['amount'] // len(winners)
            remainder = pot['amount'] - share * len(winners)

            for j, seat in enumerate(winners):
                award = share + (1 if j < remainder else 0)
                player = next(p for p in players if p.seat == seat)
                player.stack += award

            distributions.append({
                'pot_index': i,
                'amount': pot['amount'],
                'winners': winners,
                'hand': eligible_results[winners[0]].name if winners else None,
            })

        return distributions

    def total_pot(self, players: list[Player]) -> int:
        """Calculate total pot from all players' bets."""
        return sum(p.total_bet for p in players)
