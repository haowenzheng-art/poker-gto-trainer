"""GTO Bot: uses three-level decision pipeline (lookup → closest → fallback)."""
from models.player import Player
from models.action import Action
from models.game_state import GameState
from strategy.loader import StrategyLoader
from bot.decision_engine import DecisionEngine


class GTOBot:
    """Bot player using GTO strategy with three-level decision pipeline."""

    def __init__(self, player: Player, deterministic: bool = False,
                 loader: StrategyLoader | None = None):
        self.player = player
        shared_loader = loader or StrategyLoader.get_shared()
        self.engine = DecisionEngine(shared_loader, deterministic=deterministic)
        self._last_source = ""

    def decide(self, state: GameState, available: list[Action],
               position_name: str = "") -> Action:
        """Choose an action from available actions using the decision pipeline."""
        if not available:
            from models.action import fold
            return fold()

        action, self._last_source = self.engine.decide(
            state, self.player, available, position_name,
        )
        return action

    def get_decision_stats(self) -> dict:
        """Return decision source statistics."""
        return self.engine.stats.summary()

    @property
    def last_source(self) -> str:
        """Source of the most recent decision (lookup/closest/fallback)."""
        return self._last_source
