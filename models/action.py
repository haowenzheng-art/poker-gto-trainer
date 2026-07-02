from enum import Enum
from dataclasses import dataclass


class ActionType(Enum):
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"
    ALL_IN = "all_in"


@dataclass(frozen=True)
class Action:
    type: ActionType
    amount: int = 0

    def __repr__(self):
        if self.type in (ActionType.FOLD, ActionType.CHECK):
            return self.type.value
        return f"{self.type.value} {self.amount}"


# Convenient constructors
def fold() -> Action:
    return Action(ActionType.FOLD)

def check() -> Action:
    return Action(ActionType.CHECK)

def call(amount: int) -> Action:
    return Action(ActionType.CALL, amount)

def bet(amount: int) -> Action:
    return Action(ActionType.BET, amount)

def raise_to(amount: int) -> Action:
    return Action(ActionType.RAISE, amount)

def all_in(amount: int) -> Action:
    return Action(ActionType.ALL_IN, amount)
