"""Hand history storage and retrieval.

Provides a high-level API for querying past hands and their decisions,
computing player statistics, and exporting data.
"""
import json
import sqlite3
from database.models import get_connection, init_db, query_hands, query_decisions_for_hand


class HandHistory:
    """Query and analyze historical hand data."""

    def __init__(self, db_path: str | None = None):
        self.conn = get_connection(db_path)
        init_db(self.conn)

    def get_recent_hands(self, limit: int = 100, offset: int = 0) -> list[dict]:
        """Get recent hands with their decisions."""
        hands = query_hands(self.conn, limit, offset)
        for h in hands:
            h["decisions"] = query_decisions_for_hand(self.conn, h["id"])
        return hands

    def get_hand_detail(self, hand_id: int) -> dict | None:
        """Get full detail of a specific hand including all decisions."""
        row = self.conn.execute(
            "SELECT * FROM hand_record WHERE id = ?", (hand_id,),
        ).fetchone()
        if not row:
            return None
        hand = dict(row)
        hand["decisions"] = query_decisions_for_hand(self.conn, hand_id)
        return hand

    def get_hero_decisions(self, limit: int = 500) -> list[dict]:
        """Get all hero decisions for analysis."""
        rows = self.conn.execute(
            """SELECT d.* FROM decision_record d
               JOIN hand_record h ON d.hand_id = h.id
               WHERE d.player_seat = 0
               ORDER BY d.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        results = []
        for r in rows:
            d = dict(r)
            if d.get("gto_strategy"):
                d["gto_strategy"] = json.loads(d["gto_strategy"])
            results.append(d)
        return results

    def compute_vpip(self, player_seat: int = 0) -> float:
        """Compute VPIP (Voluntarily Put $ In Pot) for a player.

        VPIP = (hands where player called/raised preflop) / (hands where player could act preflop)
        """
        rows = self.conn.execute(
            """SELECT h.id, d.action_taken
               FROM hand_record h
               JOIN decision_record d ON d.hand_id = h.id
               WHERE d.player_seat = ? AND d.street = 'preflop'""",
            (player_seat,),
        ).fetchall()

        hands_with_action = set()
        vpip_hands = set()
        for r in rows:
            hands_with_action.add(r["id"])
            if r["action_taken"] in ("call", "raise", "bet", "all_in"):
                vpip_hands.add(r["id"])

        if not hands_with_action:
            return 0.0
        return len(vpip_hands) / len(hands_with_action) * 100

    def compute_pfr(self, player_seat: int = 0) -> float:
        """Compute PFR (Preflop Raise) percentage."""
        rows = self.conn.execute(
            """SELECT h.id, d.action_taken
               FROM hand_record h
               JOIN decision_record d ON d.hand_id = h.id
               WHERE d.player_seat = ? AND d.street = 'preflop'""",
            (player_seat,),
        ).fetchall()

        hands_with_action = set()
        pfr_hands = set()
        for r in rows:
            hands_with_action.add(r["id"])
            if r["action_taken"] in ("raise", "bet", "all_in"):
                pfr_hands.add(r["id"])

        if not hands_with_action:
            return 0.0
        return len(pfr_hands) / len(hands_with_action) * 100

    def get_decision_accuracy(self, player_seat: int = 0) -> dict:
        """Compare hero decisions against GTO recommendations."""
        decisions = self.conn.execute(
            """SELECT * FROM decision_record
               WHERE player_seat = ? AND gto_strategy IS NOT NULL
               ORDER BY id DESC LIMIT 500""",
            (player_seat,),
        ).fetchall()

        if not decisions:
            return {"total": 0, "gto_match": 0, "match_rate": 0}

        gto_match = 0
        for d in decisions:
            strategy = json.loads(d["gto_strategy"]) if d["gto_strategy"] else {}
            if not strategy:
                continue
            best_gto = max(strategy, key=strategy.get)
            if d["action_taken"] == best_gto:
                gto_match += 1

        total = len(decisions)
        return {
            "total": total,
            "gto_match": gto_match,
            "match_rate": round(gto_match / total * 100, 1) if total else 0,
        }

    def total_hands(self) -> int:
        """Return total number of recorded hands."""
        row = self.conn.execute("SELECT COUNT(*) as cnt FROM hand_record").fetchone()
        return row["cnt"] if row else 0

    def close(self):
        if self.conn:
            self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
