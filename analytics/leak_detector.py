"""Leak detector: analyzes hand history for strategic leaks.

Detects position-based leaks, hand-strength leaks, action frequency
imbalances, and EV comparison vs GTO recommendations.
"""
import json
from database.history import HandHistory


# GTO reference ranges (simplified)
POSITION_VPIP_TARGET = {
    "UTG": 18, "UTG+1": 20, "LJ": 22, "HJ": 25,
    "CO": 30, "BTN": 40, "SB": 35, "BB": 40,
}

POSITION_PFR_TARGET = {
    "UTG": 15, "UTG+1": 17, "LJ": 19, "HJ": 22,
    "CO": 28, "BTN": 35, "SB": 20, "BB": 15,
}

# Hand strength tiers for leak analysis
TIER_PREMIUM = {"AA", "KK", "QQ", "AKs", "AKo"}
TIER_STRONG = {"JJ", "TT", "AQs", "AJs", "KQs"}
TIER_MEDIUM = {
    "99", "88", "77", "ATs", "A9s", "A5s",
    "KTs", "QJs", "JTs", "T9s", "98s",
}


def _classify_strength(hand: str) -> str:
    if hand in TIER_PREMIUM:
        return "premium"
    if hand in TIER_STRONG:
        return "strong"
    if hand in TIER_MEDIUM:
        return "medium"
    return "weak"


class LeakDetector:
    """Analyzes historical decisions to find strategic leaks."""

    def __init__(self, db_path: str | None = None):
        self._history = HandHistory(db_path)

    def detect_all(self, player_seat: int = 0) -> dict:
        """Run all leak detection analyses.

        Returns:
            {
                "position_leaks": [...],
                "hand_strength_leaks": [...],
                "action_frequency_leaks": [...],
                "ev_leaks": [...],
                "summary": str,
            }
        """
        position_leaks = self.detect_position_leaks(player_seat)
        hand_leaks = self.detect_hand_strength_leaks(player_seat)
        action_leaks = self.detect_action_frequency_leaks(player_seat)
        ev_leaks = self.detect_ev_leaks(player_seat)

        total = len(position_leaks) + len(hand_leaks) + len(action_leaks) + len(ev_leaks)
        severity = "critical" if total >= 5 else "moderate" if total >= 2 else "minor"

        summary = (
            f"Found {total} leak{'s' if total != 1 else ''} ({severity}). "
            f"Position: {len(position_leaks)}, Hand strength: {len(hand_leaks)}, "
            f"Action frequency: {len(action_leaks)}, EV: {len(ev_leaks)}."
        )

        return {
            "position_leaks": position_leaks,
            "hand_strength_leaks": hand_leaks,
            "action_frequency_leaks": action_leaks,
            "ev_leaks": ev_leaks,
            "summary": summary,
        }

    def detect_position_leaks(self, player_seat: int = 0) -> list[dict]:
        """Find positions where hero plays too loose or too tight."""
        decisions = self._history.get_hero_decisions()
        if not decisions:
            return []

        # Group preflop decisions by position
        by_pos: dict[str, list[dict]] = {}
        for d in decisions:
            if d.get("street") != "preflop":
                continue
            pos = d.get("position", "unknown")
            by_pos.setdefault(pos, []).append(d)

        leaks = []
        for pos, decs in by_pos.items():
            if len(decs) < 5:
                continue

            total = len(decs)
            voluntary = sum(
                1 for d in decs if d["action_taken"] in ("call", "raise", "bet", "all_in")
            )
            raised = sum(
                1 for d in decs if d["action_taken"] in ("raise", "bet", "all_in")
            )
            vpip = voluntary / total * 100
            pfr = raised / total * 100

            # Compare vs GTO targets
            target_vpip = POSITION_VPIP_TARGET.get(pos)
            target_pfr = POSITION_PFR_TARGET.get(pos)

            if target_vpip and abs(vpip - target_vpip) > 10:
                direction = "too loose" if vpip > target_vpip else "too tight"
                leaks.append({
                    "type": "position_vpip",
                    "position": pos,
                    "actual": round(vpip, 1),
                    "target": target_vpip,
                    "direction": direction,
                    "sample": total,
                    "message": f"{pos} VPIP {vpip:.0f}% vs target {target_vpip}% — {direction}",
                })

            if target_pfr and abs(pfr - target_pfr) > 10:
                direction = "too aggressive" if pfr > target_pfr else "too passive"
                leaks.append({
                    "type": "position_pfr",
                    "position": pos,
                    "actual": round(pfr, 1),
                    "target": target_pfr,
                    "direction": direction,
                    "sample": total,
                    "message": f"{pos} PFR {pfr:.0f}% vs target {target_pfr}% — {direction}",
                })

        return leaks

    def detect_hand_strength_leaks(self, player_seat: int = 0) -> list[dict]:
        """Find hand categories where hero deviates from GTO strategy."""
        decisions = self._history.get_hero_decisions()
        if not decisions:
            return []

        leaks = []
        by_tier: dict[str, list[dict]] = {}
        for d in decisions:
            hand = d.get("hand", "")
            if not hand:
                continue
            tier = _classify_strength(hand)
            by_tier.setdefault(tier, []).append(d)

        # Check premium/strong hands for fold frequency
        for tier in ("premium", "strong"):
            decs = by_tier.get(tier, [])
            if len(decs) < 3:
                continue
            fold_count = sum(1 for d in decs if d["action_taken"] == "fold")
            fold_pct = fold_count / len(decs) * 100

            if tier == "premium" and fold_pct > 0:
                leaks.append({
                    "type": "folding_premium",
                    "tier": tier,
                    "fold_pct": round(fold_pct, 1),
                    "sample": len(decs),
                    "message": f"Folding {tier} hands {fold_pct:.0f}% — should be 0%",
                })
            elif tier == "strong" and fold_pct > 20:
                leaks.append({
                    "type": "folding_strong",
                    "tier": tier,
                    "fold_pct": round(fold_pct, 1),
                    "sample": len(decs),
                    "message": f"Folding {tier} hands {fold_pct:.0f}% — too much",
                })

        # Check weak hands for overplay
        weak_decs = by_tier.get("weak", [])
        if len(weak_decs) >= 5:
            raise_pct = sum(
                1 for d in weak_decs if d["action_taken"] in ("raise", "bet", "all_in")
            ) / len(weak_decs) * 100
            if raise_pct > 25:
                leaks.append({
                    "type": "overplaying_weak",
                    "tier": "weak",
                    "raise_pct": round(raise_pct, 1),
                    "sample": len(weak_decs),
                    "message": f"Raising weak hands {raise_pct:.0f}% — likely overplaying",
                })

        return leaks

    def detect_action_frequency_leaks(self, player_seat: int = 0) -> list[dict]:
        """Detect overall action frequency imbalances."""
        decisions = self._history.get_hero_decisions()
        if len(decisions) < 20:
            return []

        total = len(decisions)
        freq = {}
        for d in decisions:
            act = d["action_taken"]
            freq[act] = freq.get(act, 0) + 1

        fold_pct = freq.get("fold", 0) / total * 100
        call_pct = freq.get("call", 0) / total * 100
        raise_pct = sum(freq.get(a, 0) for a in ("raise", "bet", "all_in")) / total * 100

        leaks = []

        if fold_pct > 65:
            leaks.append({
                "type": "fold_heavy",
                "actual": round(fold_pct, 1),
                "message": f"Folding {fold_pct:.0f}% — playing too tight",
            })

        if call_pct > 40:
            leaks.append({
                "type": "call_heavy",
                "actual": round(call_pct, 1),
                "message": f"Calling {call_pct:.0f}% — not aggressive enough",
            })

        if raise_pct > 50:
            leaks.append({
                "type": "raise_heavy",
                "actual": round(raise_pct, 1),
                "message": f"Raising {raise_pct:.0f}% — possibly overaggressive",
            })

        # Check aggression factor (raise+bet / call)
        aggressive = sum(freq.get(a, 0) for a in ("raise", "bet", "all_in"))
        passive = freq.get("call", 0)
        af = aggressive / passive if passive > 0 else float("inf")
        if passive > 0 and af < 0.5:
            leaks.append({
                "type": "low_af",
                "af": round(af, 2),
                "message": f"Aggression factor {af:.2f} — too passive (target > 1.0)",
            })

        return leaks

    def detect_ev_leaks(self, player_seat: int = 0) -> list[dict]:
        """Compare hero actions vs GTO recommendations to find EV losses."""
        decisions = self._history.get_hero_decisions()
        if not decisions:
            return []

        leaks = []
        gto_miss = 0
        ev_loss_streets: dict[str, int] = {}

        for d in decisions:
            strategy = d.get("gto_strategy")
            if not strategy:
                continue

            best_gto = max(strategy, key=strategy.get)
            if d["action_taken"] != best_gto:
                gto_miss += 1
                street = d.get("street", "unknown")
                ev_loss_streets[street] = ev_loss_streets.get(street, 0) + 1

        total_with_gto = sum(1 for d in decisions if d.get("gto_strategy"))
        if total_with_gto < 5:
            return []

        miss_rate = gto_miss / total_with_gto * 100

        if miss_rate > 50:
            worst_street = max(ev_loss_streets, key=ev_loss_streets.get, default="none")
            leaks.append({
                "type": "gto_deviation",
                "miss_rate": round(miss_rate, 1),
                "total": total_with_gto,
                "misses": gto_miss,
                "worst_street": worst_street,
                "message": (
                    f"Deviating from GTO {miss_rate:.0f}% of the time — "
                    f"worst street: {worst_street}"
                ),
            })

        return leaks

    def close(self):
        self._history.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
