import random
from treys import Card


SUITS = ['s', 'h', 'd', 'c']  # spade, heart, diamond, club
RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']


def make_card(rank: str, suit: str) -> int:
    return Card.new(rank + suit)


def card_str(card: int) -> str:
    return Card.int_to_str(card)


def card_pretty(card: int) -> str:
    """Return a colored string representation."""
    s = Card.int_to_str(card)
    suit = s[1]
    suit_symbols = {'s': '♠', 'h': '♥', 'd': '♦', 'c': '♣'}
    return s[0] + suit_symbols.get(suit, suit)


class Deck:
    def __init__(self):
        self.cards: list[int] = []
        self.reset()

    def reset(self):
        self.cards = [make_card(r, s) for r in RANKS for s in SUITS]
        random.shuffle(self.cards)

    def deal(self, n: int = 1) -> list[int]:
        dealt = self.cards[:n]
        self.cards = self.cards[n:]
        if n == 1:
            return dealt[0]
        return dealt

    def deal_hand(self) -> tuple[int, int]:
        c1 = self.deal()
        c2 = self.deal()
        return (c1, c2)

    @property
    def remaining(self) -> int:
        return len(self.cards)
