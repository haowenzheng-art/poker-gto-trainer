"""EV Analyzer: calculates expected value for decisions and sessions.

Analyzes decision outcomes against GTO recommendations to identify
EV leaks and track performance over time.
"""
import sqlite3
from typing import Any
from database.models import get_connection, query_decisions_for_hand, query_hands


class EVAnalyzer:
    """Analyzes EV of poker decisions and sessions."""

    def __init__(self, db_path: str | None = None):
        self.conn = get_connection(db_path)

    def calculate_decision_ev(self, decision_id: int) -> dict:
        """Calculate EV for a single decision.

        Returns:
            {"actual_ev": 0.5, "gto_ev": 0.7, "ev_loss": -0.2, ...}
        """
        row = self.conn.execute(
            """SELECT * FROM decision_record WHERE id = ?""",
            (decision_id,),
        ).fetchone()

        if not row:
            return {}

        d = dict(row)
        hand_id = d["hand_id"]
        actual_ev = d.get("actual_ev", 0)
        gto_ev = d.get("gto_ev", 0)
        ev_loss = actual_ev - gto_ev

        # Get hand result for context
        hand = self.conn.execute(
            """SELECT * FROM hand_record WHERE id = ?""",
            (hand_id,),
        ).fetchone()

        result = {
            "decision_id": decision_id,
            "hand_id": hand_id,
            "seat": d["player_seat"],
            "position": d["position"],
            "street": d["street"],
            "hand": d["hand"],
            "action": d["action_taken"],
            "action_amount": d["action_amount"],
            "actual_ev": round(actual_ev, 2),
            "gto_ev": round(gto_ev, 2),
            "ev_loss": round(ev_loss, 2),
            "source": d["decision_source"],
        }

        if hand:
            result["pot_size"] = hand["pot_size"]
            result["hero_stack_change"] = hand["hero_stack_change"]

        return result

    def analyze_session_ev(self, session_id: int | None = None,
                         num_hands: int = 50) -> dict:
        """Analyze EV performance for a session.

        Args:
            session_id: If None, analyzes recent hands.
            num_hands: Number of hands to analyze.

        Returns:
            {"total_ev": 123.45, "ev_lost": -27.22,
             "worst_decisions": [...], "ev_by_position": {...}}
        """
        # Get recent decisions for hero (seat 0)
        rows = self.conn.execute(
            """SELECT d.*, h.pot_size, h.hero_stack_change
               FROM decision_record d
               JOIN hand_record h ON d.hand_id = h.id
               WHERE d.player_seat = 0
               ORDER BY d.id DESC LIMIT ?""",
            (num_hands,),
        ).fetchall()

        if not rows:
            return {"total_ev": 0, "ev_lost": 0, "worst_decisions": []}

        total_actual_ev = 0
        total_gto_ev = 0
        worst_decisions = []
        ev_by_position: dict[str, list[float]] = {}
        ev_by_street: dict[str, list[float]] = {}

        for r in rows:
            d = dict(r)
            actual = d.get("actual_ev", 0)
            gto = d.get("gto_ev", 0)
            ev_loss = actual - gto

            total_actual_ev += actual
            total_gto_ev += gto

            pos = d["position"]
            ev_by_position.setdefault(pos, []).append(ev_loss)

            street = d["street"]
            ev_by_street.setdefault(street, []).append(ev_loss)

            if ev_loss < -5:
                worst_decisions.append({
                    "decision_id": d["id"],
                    "hand": d["hand"],
                    "position": pos,
                    "street": street,
                    "action": d["action_taken"],
                    "ev_loss": round(ev_loss, 2),
                })

        # Sort worst decisions
        worst_decisions.sort(key=lambda x: x["ev_loss"])

        # Average EV loss by position
        ev_by_position_avg = {}
        for pos, losses in ev_by_position.items():
            ev_by_position_avg[pos] = round(sum(losses) / len(losses), 2)

        # Average EV loss by street
        ev_by_street_avg = {}
        for street, losses in ev_by_street.items():
            ev_by_street_avg[street] = round(sum(losses) / len(losses), 2)

        return {
            "total_ev": round(total_actual_ev, 2),
            "total_gto_ev": round(total_gto_ev, 2),
            "ev_lost": round(total_actual_ev - total_gto_ev, 2),
            "worst_decisions": worst_decisions[:10],
            "ev_by_position": ev_by_position_avg,
            "ev_by_street": ev_by_street_avg,
            "num_decisions": len(rows),
        }

    def compare_ev_trends(self, sessions: list[int] | None = None,
                          window_size: int = 100) -> dict:
        """Compare EV trends across multiple sessions.

        Args:
            sessions: List of hand IDs to segment by. If None, uses fixed windows.
            window_size: Size of each analysis window.

        Returns:
            {"trends": [{"hand_number": 1, "ev": 10.5, "ev_loss": -2.3}, ...]}
        """
        trends = []

        if sessions:
            # Analyze each session
            for i, session_id in enumerate(sessions):
                ev_data = self.calculate_decision_ev(session_id)
                trends.append({
                    "session_index": i,
                    "ev": ev_data.get("actual_ev", 0),
                    "ev_loss": ev_data.get("ev_loss", 0),
                })
        else:
            # Use sliding window analysis
            rows = self.conn.execute(
                """SELECT id FROM decision_record
                   WHERE player_seat = 0
                   ORDER BY id DESC""",
            ).fetchall()

            total_decisions = len(rows)
            if total_decisions < window_size:
                window_size = total_decisions

            num_windows = min(10, total_decisions // window_size) if total_decisions else 0

            for i in range(num_windows):
                offset = i * window_size
                window_ids = [r["id"] for r in rows[offset:offset + window_size]]

                window_ev = 0
                window_gto_ev = 0

                for did in window_ids:
                    row = self.conn.execute(
                        """SELECT actual_ev, gto_ev FROM decision_record WHERE id = ?""",
                        (did,),
                    ).fetchone()
                    if row:
                        window_ev += row["actual_ev"]
                        window_gto_ev += row["gto_ev"]

                trends.append({
                    "window_index": i,
                    "start_hand": offset,
                    "end_hand": offset + window_size,
                    "ev": round(window_ev, 2),
                    "gto_ev": round(window_gto_ev, 2),
                    "ev_loss": round(window_ev - window_gto_ev, 2),
                })

        return {"trends": trends}

    def get_ev_leaks_summary(self, player_seat: int = 0,
                           min_sample_size: int = 10) -> dict:
        """Get a summary of EV leaks by category.

        Returns:
            {"position_leaks": [...], "street_leaks": [...],
             "action_leaks": [...], "total_ev_lost": -123.45}
        """
        rows = self.conn.execute(
            """SELECT * FROM decision_record
               WHERE player_seat = ?
               ORDER BY id DESC LIMIT 500""",
            (player_seat,),
        ).fetchall()

        if not rows:
            return {"total_ev_lost": 0, "leaks": []}

        # Group by position
        by_pos: dict[str, list[dict]] = {}
        for r in rows:
            pos = r["position"]
            by_pos.setdefault(pos, []).append(r)

        position_leaks = []
        for pos, decs in by_pos.items():
            if len(decs) < min_sample_size:
                continue
            ev_loss = sum(d["actual_ev"] - d["gto_ev"] for d in decs) / len(decs)
            if ev_loss < -2:
                position_leaks.append({
                    "category": "position",
                    "value": pos,
                    "ev_loss": round(ev_loss, 2),
                    "sample_size": len(decs),
                })

        # Group by street
        by_street: dict[str, list[dict]] = {}
        for r in rows:
            street = r["street"]
            by_street.setdefault(street, []).append(r)

        street_leaks = []
        for street, decs in by_street.items():
            if len(decs) < min_sample_size:
                continue
            ev_loss = sum(d["actual_ev"] - d["gto_ev"] for d in decs) / len(decs)
            if ev_loss < -2:
                street_leaks.append({
                    "category": "street",
                    "value": street,
                    "ev_loss": round(ev_loss, 2),
                    "sample_size": len(decs),
                })

        total_ev_lost = sum(r["actual_ev"] - r["gto_ev"] for r in rows)

        return {
            "total_ev_lost": round(total_ev_lost, 2),
            "position_leaks": position_leaks,
            "street_leaks": street_leaks,
            "total_decisions": len(rows),
        }

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
