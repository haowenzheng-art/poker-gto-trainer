"""Stats Calculator: computes player statistics from hand history.

Calculates VPIP, PFR, AF, win rate, position-based stats,
and hand category stats.
"""
import sqlite3
from typing import Any
from database.models import get_connection


# Hand categories for analysis
HAND_CATEGORIES = {
    "premium": ["AA", "KK", "QQ", "AKs", "AKo"],
    "strong": ["JJ", "TT", "AQs", "AJs", "KQs"],
    "medium": [
        "99", "88", "77", "ATs", "A9s", "A8s", "A5s",
        "KTs", "K9s", "QJs", "QTs", "JTs", "J9s",
        "T9s", "98s",
    ],
    "weak": [
        "66", "55", "44", "33", "22", "A4s", "A3s", "A2s",
        "K8s", "K7s", "K6s", "K5s", "K4s", "K3s", "K2s",
        "Q9s", "Q8s", "J8s", "T8s", "87s", "76s", "65s",
        "AQo", "AJo", "KQo", "KJo", "QJo",
    ],
}


def _categorize_hand(hand: str) -> str:
    for category, hands in HAND_CATEGORIES.items():
        if hand in hands:
            return category
    return "other"


class StatsCalculator:
    """Calculates various poker statistics from database."""

    def __init__(self, db_path: str | None = None):
        self.conn = get_connection(db_path)

    def calculate_vpip_pfr(self, player_seat: int = 0,
                            num_hands: int = 100) -> dict:
        """Calculate VPIP and PFR for a player.

        VPIP = (hands where player called/raised preflop) / (hands where player could act)
        PFR = (preflop raise hands) / (hands where player could act preflop)

        Returns: {"vpip": 35.5, "pfr": 18.2, "sample": 87}
        """
        rows = self.conn.execute(
            """SELECT h.id, d.action_taken
               FROM hand_record h
               JOIN decision_record d ON d.hand_id = h.id
               WHERE d.player_seat = ? AND d.street = 'preflop'
               ORDER BY h.id DESC LIMIT ?""",
            (player_seat, num_hands),
        ).fetchall()

        if not rows:
            return {"vpip": 0, "pfr": 0, "sample": 0}

        total_hands = len(set(r["id"] for r in rows))
        voluntary_hands = set()
        raise_hands = set()

        for r in rows:
            if r["action_taken"] in ("call", "raise", "bet", "all_in"):
                voluntary_hands.add(r["id"])
            if r["action_taken"] in ("raise", "bet", "all_in"):
                raise_hands.add(r["id"])

        vpip = len(voluntary_hands) / total_hands * 100 if total_hands else 0
        pfr = len(raise_hands) / total_hands * 100 if total_hands else 0

        return {
            "vpip": round(vpip, 1),
            "pfr": round(pfr, 1),
            "sample": total_hands,
        }

    def calculate_af(self, player_seat: int = 0,
                   num_hands: int = 100) -> dict:
        """Calculate Aggression Factor (AF).

        AF = (bet + raise) / call
        Only counts postflop actions.

        Returns: {"af": 2.5, "bets": 50, "raises": 30, "calls": 32}
        """
        rows = self.conn.execute(
            """SELECT action_taken FROM decision_record
               WHERE player_seat = ? AND street != 'preflop'
               ORDER BY id DESC LIMIT ?""",
            (player_seat, num_hands),
        ).fetchall()

        bets = sum(1 for r in rows if r["action_taken"] == "bet")
        raises = sum(1 for r in rows if r["action_taken"] == "raise")
        calls = sum(1 for r in rows if r["action_taken"] == "call")

        if calls == 0:
            return {"af": float("inf"), "bets": bets, "raises": raises, "calls": calls}

        af = (bets + raises) / calls

        return {
            "af": round(af, 2),
            "bets": bets,
            "raises": raises,
            "calls": calls,
        }

    def calculate_win_rate(self, player_seat: int = 0,
                         num_hands: int = 100) -> dict:
        """Calculate win rate in BB per 100 hands.

        Returns: {"win_rate_bb_per_100": 5.2, "total_profit": 520, "hands": 100}
        """
        rows = self.conn.execute(
            """SELECT hero_stack_change FROM hand_record
               ORDER BY id DESC LIMIT ?""",
            (num_hands,),
        ).fetchall()

        if not rows:
            return {"win_rate_bb_per_100": 0, "total_profit": 0, "hands": 0}

        total_profit = sum(r["hero_stack_change"] for r in rows)
        bb_per_100 = (total_profit / len(rows)) * 100 if rows else 0

        return {
            "win_rate_bb_per_100": round(bb_per_100, 1),
            "total_profit": total_profit,
            "hands": len(rows),
        }

    def calculate_position_stats(self, player_seat: int = 0,
                              num_hands: int = 100) -> dict:
        """Calculate statistics by position.

        Returns: {UTG: {hands, vpip, profit, ...}, MP: {...}, CO: {...}, ...}
        """
        rows = self.conn.execute(
            """SELECT d.position, d.action_taken, d.hand,
                      d.action_amount, h.hero_stack_change
               FROM decision_record d
               JOIN hand_record h ON d.hand_id = h.id
               WHERE d.player_seat = ? AND d.street = 'preflop'
               ORDER BY h.id DESC LIMIT ?""",
            (player_seat, num_hands),
        ).fetchall()

        if not rows:
            return {}

        by_position: dict[str, list[dict]] = {}
        for r in rows:
            pos = r["position"]
            by_position.setdefault(pos, []).append(r)

        position_stats = {}
        for pos, decs in by_position.items():
            hands = len(decs)
            voluntary = sum(1 for d in decs if d["action_taken"] in ("call", "raise", "bet", "all_in"))
            raises = sum(1 for d in decs if d["action_taken"] in ("raise", "bet", "all_in"))
            profit = sum(d["hero_stack_change"] for d in decs) / hands if hands else 0

            position_stats[pos] = {
                "hands": hands,
                "vpip": round(voluntary / hands * 100, 1) if hands else 0,
                "pfr": round(raises / hands * 100, 1) if hands else 0,
                "profit_per_hand": round(profit, 2),
            }

        return position_stats

    def calculate_hand_category_stats(self, player_seat: int = 0,
                                   num_hands: int = 100) -> dict:
        """Calculate statistics by hand category.

        Categories: premium, strong, medium, weak, other

        Returns: {"AA": {profit, hands, win_rate}, "KK": {...}, ...}
        """
        rows = self.conn.execute(
            """SELECT d.hand, d.action_taken, h.hero_stack_change
               FROM decision_record d
               JOIN hand_record h ON d.hand_id = h.id
               WHERE d.player_seat = ? AND d.hand IS NOT NULL
               ORDER BY h.id DESC LIMIT ?""",
            (player_seat, num_hands),
        ).fetchall()

        if not rows:
            return {}

        # Group by exact hand
        by_hand: dict[str, list[dict]] = {}
        for r in rows:
            hand = r["hand"]
            by_hand.setdefault(hand, []).append(r)

        hand_stats = {}
        for hand, decs in by_hand.items():
            hands = len(decs)
            wins = sum(1 for d in decs if d["hero_stack_change"] > 0)
            profit = sum(d["hero_stack_change"] for d in decs)
            win_rate = wins / hands if hands else 0

            hand_stats[hand] = {
                "hands": hands,
                "wins": wins,
                "profit": profit,
                "win_rate": round(win_rate * 100, 1),
                "profit_per_hand": round(profit / hands, 2) if hands else 0,
                "category": _categorize_hand(hand),
            }

        return hand_stats

    def calculate_all_stats(self, player_seat: int = 0,
                         num_hands: int = 100) -> dict:
        """Calculate comprehensive statistics for a player.

        Returns: Combined stats including VPIP, PFR, AF, win rate,
                 position stats, and hand category stats.
        """
        return {
            "vpip_pfr": self.calculate_vpip_pfr(player_seat, num_hands),
            "af": self.calculate_af(player_seat, num_hands),
            "win_rate": self.calculate_win_rate(player_seat, num_hands),
            "position_stats": self.calculate_position_stats(player_seat, num_hands),
            "hand_category_stats": self.calculate_hand_category_stats(player_seat, num_hands),
        }

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
