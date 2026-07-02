"""GTO Advisor: provides strategy recommendations and EV analysis for the current game state.

Reuses the existing strategy pipeline (query -> fast equity -> fallback)
without modifying any engine/bot/strategy code.
"""
from strategy.loader import StrategyLoader
from bot.strategy_query import build_query, StrategyQuery
from bot.fallback import _hand_key


# Hand strength classification for display
def _classify_hand(hand_name: str) -> str:
    if hand_name in ("AA", "KK", "QQ"):
        return "premium_pair"
    if hand_name in ("JJ", "TT"):
        return "strong_pair"
    if len(hand_name) == 2 and hand_name[0] == hand_name[1]:
        return "pocket_pair"
    if hand_name in ("AKs", "AKo"):
        return "big_slick"
    suited = len(hand_name) == 3 and hand_name[2] == "s"
    if hand_name[0] == "A" and suited:
        return "suited_ace"
    if hand_name[0] == "A":
        return "offsuit_ace"
    if suited:
        return "suited_connector" if _is_connector(hand_name) else "suited"
    return "offsuit"


def _is_connector(hand_name: str) -> bool:
    if len(hand_name) < 2:
        return False
    order = "23456789TJQKA"
    r1, r2 = hand_name[0], hand_name[1]
    if r1 not in order or r2 not in order:
        return False
    return abs(order.index(r1) - order.index(r2)) <= 2


class GTOAdvisor:
    """Provides GTO strategy recommendations and EV estimates."""

    def __init__(self, loader: StrategyLoader | None = None):
        self.loader = loader or StrategyLoader.get_shared()

    def get_gto_strategy(self, state, player, position_name: str = "") -> dict:
        """Get GTO strategy advice for the current game state.

        Returns:
            {
                "strategy": {"fold": 0.2, "call": 0.5, "raise": 0.3},
                "ev": {"fold": 0.0, "call": 0.3, "raise": 0.5},
                "recommended_action": "raise",
                "recommended_amount": 150,
                "hand_strength": "premium_pair",
                "hand_name": "AKs",
                "source": "lookup",
            }
        """
        hand_name = _hand_key(player.hand) if player.hand else "72o"
        query = build_query(state, player, position_name)

        if query.street == "preflop":
            result = self.loader.query_action(
                hand_name=hand_name,
                position=query.position,
                num_players=query.num_players,
                stack_depth=query.stack_depth,
                scenario=query.scenario,
            )
        else:
            result = self.loader.query_postflop_action(
                hand_name=hand_name,
                board=query.board,
                pot_type=query.pot_type,
                stack_depth=query.stack_depth,
                is_ip=query.is_ip,
            )

        strategy = result.get("all_actions", {})
        ev = self._estimate_evs(strategy, state, player, result.get("ev", 0))

        recommended = result.get("action", "")
        recommended_amount = self._compute_recommended_amount(
            recommended, strategy, state
        )

        return {
            "strategy": strategy,
            "ev": ev,
            "recommended_action": recommended,
            "recommended_amount": recommended_amount,
            "hand_strength": _classify_hand(hand_name),
            "hand_name": hand_name,
            "source": result.get("source", "unknown"),
        }

    def get_raise_suggestions(self, pot: int, min_raise: int,
                              max_raise: int) -> list[dict]:
        """Get suggested raise sizes as a fraction of pot.

        Returns list of {"label", "amount", "pct"} dicts.
        """
        if pot <= 0 or max_raise <= min_raise:
            return []

        presets = [
            ("1/3 Pot", 0.33),
            ("1/2 Pot", 0.50),
            ("2/3 Pot", 0.67),
            ("3/4 Pot", 0.75),
            ("Pot", 1.00),
            ("1.2x Pot", 1.20),
        ]

        suggestions = []
        for label, pct in presets:
            amount = int(pot * pct)
            if min_raise <= amount <= max_raise:
                suggestions.append({
                    "label": label,
                    "amount": amount,
                    "pct": round(pct * 100),
                })

        if not suggestions:
            # At least include min_raise
            suggestions.append({
                "label": "Min",
                "amount": min_raise,
                "pct": round(min_raise / pot * 100) if pot > 0 else 0,
            })

        return suggestions

    def _estimate_evs(self, strategy: dict, state, player,
                      base_ev: float) -> dict:
        """Estimate EV for each action based on strategy and equity."""
        evs = {}
        equity = base_ev if base_ev > 0 else 0.5

        for action, freq in strategy.items():
            if freq <= 0:
                continue
            if action == "fold":
                evs[action] = 0.0
            elif action in ("check", "call"):
                evs[action] = round(equity * state.pot - (1 - equity) * max(0, state.current_bet - player.current_bet), 2)
            elif action in ("raise", "bet", "3bet", "4bet", "squeeze"):
                evs[action] = round(equity * state.pot * 1.5, 2)
            elif action.startswith(("bet_", "raise_")):
                pct = self._parse_size_pct(action)
                bet_mult = 1 + pct / 100 if pct > 0 else 1.5
                evs[action] = round(equity * state.pot * bet_mult, 2)
            elif action == "all_in" or action == "5bet":
                evs[action] = round(equity * (state.pot + player.stack) - (1 - equity) * player.stack, 2)
            else:
                evs[action] = round(equity * state.pot, 2)

        return evs

    def _parse_size_pct(self, action: str) -> int:
        """Parse bet size percentage from action name like 'bet_50' or 'raise_75'."""
        try:
            return int(action.split("_")[-1])
        except (ValueError, IndexError):
            return 0

    def _compute_recommended_amount(self, recommended: str, strategy: dict,
                                     state) -> int:
        """Compute the recommended bet/raise amount."""
        if recommended in ("fold", "check"):
            return 0
        if recommended == "call":
            return state.current_bet
        pct = self._parse_size_pct(recommended)
        if pct > 0:
            return int(state.pot * pct / 100)
        if recommended in ("raise", "bet", "3bet", "4bet"):
            return int(state.pot * 0.5)  # default half-pot
        return 0
