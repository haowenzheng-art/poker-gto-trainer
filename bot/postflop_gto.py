"""Postflop GTO strategy module.

Implements mathematically optimal postflop decisions based on:
- Hand strength (equity vs ranges)
- Position (IP/OOP advantage)
- Pot odds
- Stack-to-pot ratio (SPR)
- Board texture
- Blocker effects
"""
import random
from enum import Enum
from typing import Dict, Tuple
from treys import Card

from engine.evaluator import equity_montecarlo


class Street(Enum):
    """Poker streets."""
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"


class HandCategory(Enum):
    """Hand strength categories for postflop decisions."""
    OVERPAIR = "overpair"           # AA-KK-QQ on low board
    TOP_PAIR = "top_pair"           # Top pair with good kicker
    STRONG_PAIR = "strong_pair"     # Good second pair / underpair
    MEDIUM_PAIR = "medium_pair"     # Medium pairs with equity
    WEAK_PAIR = "weak_pair"         # Low pairs, vulnerable
    TWO_PAIR = "two_pair"           # Two pair
    TRIPS = "trips"                 # Three of a kind (set on board)
    SET = "set"                     # Three of a kind (pocket pair)
    STRAIGHT = "straight"           # Straight
    FLUSH = "flush"                 # Flush
    FULL_HOUSE = "full_house"       # Full house
    QUADS = "quads"                 # Four of a kind
    STRAIGHT_FLUSH = "straight_flush"
    HIGH_CARD = "high_card"         # High card only
    DRAW = "draw"                   # Strong draws (OESD, FD+)


class BoardTexture(Enum):
    """Board texture classification."""
    DRY = "dry"                     # No draws, low cards
    WET = "wet"                     # Many draws possible
    COORDINATED = "coordinated"     # Connected cards, possible straights
    PAIRED = "paired"               # Paired board
    HIGH = "high"                   # High cards
    LOW = "low"                     # Low cards
    RAINBOW = "rainbow"             # No flush possible
    TWO_TONE = "two_tone"           # One flush draw possible
    MONOTONE = "monotone"           # Three of same suit (flush possible)


class HandClassifier:
    """Classifies hands into strength categories."""

    # Premium hands (always strong)
    _PREMIUM_OVERPAIRS = {14: [14], 13: [13], 12: [12]}  # AA, KK, QQ

    # Strong hands
    _STRONG_HANDS = [11, 10]  # JJ, TT

    # Top pair kickers
    _TOP_PAIR_KICKERS = [14, 13, 12]  # A, K, Q kickers

    @staticmethod
    def classify(hand: list[int], board: list[int]) -> HandCategory:
        """Classify a hand based on hole cards and board."""
        if not board:
            return HandCategory.HIGH_CARD

        # Use treys to evaluate hand strength
        from treys import Evaluator
        evaluator = Evaluator()

        # Combine hand and board (treys needs 7 cards max)
        all_cards = list(hand) + board

        # Treys evaluate needs (cards, board)
        score = evaluator.evaluate(all_cards, [])

        # Get hand class from score
        hand_class = evaluator.get_rank_class(score)

        # Map treys rank class to our categories
        class_map = {
            1: HandCategory.STRAIGHT_FLUSH,
            2: HandCategory.QUADS,
            3: HandCategory.FULL_HOUSE,
            4: HandCategory.FLUSH,
            5: HandCategory.STRAIGHT,
            6: HandCategory.SET if HandClassifier._is_set(hand, board) else HandCategory.TRIPS,
            7: HandCategory.TWO_PAIR,
            8: HandCategory.TOP_PAIR,  # Will refine below
            9: HandCategory.MEDIUM_PAIR,  # Will refine below
            10: HandCategory.HIGH_CARD,
        }

        category = class_map.get(hand_class, HandCategory.HIGH_CARD)

        # Refine pair categories
        if category in (HandCategory.TOP_PAIR, HandCategory.MEDIUM_PAIR):
            category = HandClassifier._refine_pair_category(hand, board)

        # Check for draws
        if category == HandCategory.HIGH_CARD:
            if HandClassifier._has_strong_draw(hand, board):
                category = HandCategory.DRAW

        return category

    @staticmethod
    def _is_set(hand: list[int], board: list[int]) -> bool:
        """Check if it's a set (pocket pair that hit)."""
        if hand[0] != hand[1]:
            return False
        pair_rank = Card.get_rank_int(hand[0])
        for card in board:
            if Card.get_rank_int(card) == pair_rank:
                return True
        return False

    @staticmethod
    def _refine_pair_category(hand: list[int], board: list[int]) -> HandCategory:
        """Refine pair categories based on board and kickers."""
        if not board:
            return HandCategory.HIGH_CARD

        # Get ranks on board
        board_ranks = [Card.get_rank_int(c) for c in board]
        max_board_rank = max(board_ranks) if board_ranks else 0

        # Check if we have a pair
        for card in hand:
            rank = Card.get_rank_int(card)
            if rank in board_ranks:
                # We paired
                if rank == max_board_rank:
                    # Check kicker
                    other_rank = Card.get_rank_int(hand[0] if hand[1] == card else hand[1])
                    if other_rank in HandClassifier._TOP_PAIR_KICKERS:
                        return HandCategory.TOP_PAIR
                    return HandCategory.STRONG_PAIR
                else:
                    # Lower pair
                    other_rank = Card.get_rank_int(hand[0] if hand[1] == card else hand[1])
                    if other_rank >= 10:
                        return HandCategory.MEDIUM_PAIR
                    return HandCategory.WEAK_PAIR

        # Check for overpair (pocket pair > board)
        if hand[0] == hand[1]:
            pair_rank = Card.get_rank_int(hand[0])
            if pair_rank > max_board_rank:
                if pair_rank >= 12:  # QQ+
                    return HandCategory.OVERPAIR
                elif pair_rank >= 10:  # TT, JJ
                    return HandCategory.STRONG_PAIR
                else:
                    return HandCategory.MEDIUM_PAIR

        return HandCategory.HIGH_CARD

    @staticmethod
    def _has_strong_draw(hand: list[int], board: list[int]) -> bool:
        """Check if hand has strong draw (OESD, FD+)."""
        if len(board) < 3:
            return False

        all_cards = list(hand) + board

        suits = [Card.get_suit_int(c) for c in all_cards]
        suits_count = {}
        for suit in suits:
            suits_count[suit] = suits_count.get(suit, 0) + 1

        # Flush draw (4+ of same suit, at least 2 in hand)
        for suit, count in suits_count.items():
            if count >= 4:
                hand_suits = [Card.get_suit_int(c) for c in hand]
                if hand_suits.count(suit) >= 2:
                    return True

        # Open-ended straight draw
        ranks = sorted([Card.get_rank_int(c) for c in all_cards])
        unique_ranks = sorted(set(ranks))

        # Check for 4 consecutive ranks
        for i in range(len(unique_ranks) - 3):
            if (unique_ranks[i + 3] - unique_ranks[i] == 3 and
                unique_ranks[i + 1] - unique_ranks[i] == 1 and
                unique_ranks[i + 2] - unique_ranks[i + 1] == 1):
                return True

        return False


class BoardAnalyzer:
    """Analyzes board texture and characteristics."""

    @staticmethod
    def get_texture(board: list[int]) -> list[BoardTexture]:
        """Get list of board texture characteristics."""
        if len(board) < 3:
            return []

        textures = []

        # Get suits and ranks
        suits = [Card.get_suit_int(c) for c in board]
        ranks = [Card.get_rank_int(c) for c in board]

        # Check for flush possibilities
        suit_counts = {}
        for suit in suits:
            suit_counts[suit] = suit_counts.get(suit, 0) + 1

        max_same_suit = max(suit_counts.values()) if suit_counts else 0
        if max_same_suit == 3:
            textures.append(BoardTexture.MONOTONE)
        elif max_same_suit == 2:
            textures.append(BoardTexture.TWO_TONE)
        else:
            textures.append(BoardTexture.RAINBOW)

        # Check for paired board
        if len(set(ranks)) < len(ranks):
            textures.append(BoardTexture.PAIRED)

        # Check for high/low cards
        avg_rank = sum(ranks) / len(ranks)
        if avg_rank >= 10:  # T+
            textures.append(BoardTexture.HIGH)
        else:
            textures.append(BoardTexture.LOW)

        # Check for connectedness (straight possibilities)
        unique_ranks = sorted(set(ranks))
        is_connected = False
        for i in range(len(unique_ranks) - 1):
            if unique_ranks[i + 1] - unique_ranks[i] == 1:
                is_connected = True
                break

        if is_connected:
            textures.append(BoardTexture.COORDINATED)
        elif len(unique_ranks) == 3 and max(unique_ranks) - min(unique_ranks) <= 4:
            textures.append(BoardTexture.WET)
        else:
            textures.append(BoardTexture.DRY)

        return textures

    @staticmethod
    def get_pot_odds(pot: int, to_call: int) -> float:
        """Calculate pot odds (equity needed to call)."""
        if pot + to_call == 0:
            return 0.0
        return to_call / (pot + to_call)

    @staticmethod
    def get_spr(hero_stack: int, pot: int) -> float:
        """Calculate stack-to-pot ratio."""
        if pot == 0:
            return float('inf')
        return hero_stack / pot


class PostflopStrategy:
    """Postflop GTO strategy with mixed frequencies."""

    # Action frequencies by hand category and position
    # Format: {position: {category: (bet_75%, bet_50%, check%, call%, raise%, fold%)}}
    _IP_FREQUENCIES = {
        HandCategory.OVERPAIR: (0.5, 0.2, 0.1, 0.0, 0.2, 0.0),
        HandCategory.TOP_PAIR: (0.3, 0.3, 0.2, 0.0, 0.2, 0.0),
        HandCategory.STRONG_PAIR: (0.2, 0.3, 0.3, 0.0, 0.1, 0.1),
        HandCategory.MEDIUM_PAIR: (0.1, 0.2, 0.5, 0.1, 0.0, 0.1),
        HandCategory.WEAK_PAIR: (0.0, 0.1, 0.6, 0.1, 0.0, 0.2),
        HandCategory.SET: (0.4, 0.3, 0.1, 0.0, 0.2, 0.0),
        HandCategory.TWO_PAIR: (0.5, 0.3, 0.1, 0.0, 0.1, 0.0),
        HandCategory.STRAIGHT: (0.6, 0.2, 0.1, 0.0, 0.1, 0.0),
        HandCategory.FLUSH: (0.6, 0.2, 0.1, 0.0, 0.1, 0.0),
        HandCategory.FULL_HOUSE: (0.5, 0.3, 0.1, 0.0, 0.1, 0.0),
        HandCategory.QUADS: (0.4, 0.4, 0.1, 0.0, 0.1, 0.0),
        HandCategory.STRAIGHT_FLUSH: (0.3, 0.5, 0.1, 0.0, 0.1, 0.0),
        HandCategory.DRAW: (0.2, 0.3, 0.3, 0.1, 0.1, 0.0),
        HandCategory.HIGH_CARD: (0.0, 0.1, 0.8, 0.0, 0.0, 0.1),
    }

    _OOP_FREQUENCIES = {
        HandCategory.OVERPAIR: (0.4, 0.3, 0.2, 0.0, 0.1, 0.0),
        HandCategory.TOP_PAIR: (0.2, 0.3, 0.3, 0.1, 0.1, 0.0),
        HandCategory.STRONG_PAIR: (0.1, 0.2, 0.4, 0.1, 0.0, 0.1),
        HandCategory.MEDIUM_PAIR: (0.0, 0.1, 0.5, 0.2, 0.0, 0.2),
        HandCategory.WEAK_PAIR: (0.0, 0.0, 0.6, 0.1, 0.0, 0.3),
        HandCategory.SET: (0.3, 0.4, 0.2, 0.0, 0.1, 0.0),
        HandCategory.TWO_PAIR: (0.3, 0.4, 0.2, 0.0, 0.1, 0.0),
        HandCategory.STRAIGHT: (0.4, 0.3, 0.2, 0.0, 0.1, 0.0),
        HandCategory.FLUSH: (0.4, 0.3, 0.2, 0.0, 0.1, 0.0),
        HandCategory.FULL_HOUSE: (0.3, 0.4, 0.2, 0.0, 0.1, 0.0),
        HandCategory.QUADS: (0.3, 0.4, 0.2, 0.0, 0.1, 0.0),
        HandCategory.STRAIGHT_FLUSH: (0.2, 0.5, 0.2, 0.0, 0.1, 0.0),
        HandCategory.DRAW: (0.1, 0.2, 0.4, 0.2, 0.0, 0.1),
        HandCategory.HIGH_CARD: (0.0, 0.0, 0.7, 0.1, 0.0, 0.2),
    }

    # Barreling frequencies by street and board texture
    _BARREL_FREQUENCIES = {
        Street.FLOP: {
            BoardTexture.DRY: 0.65,      # High c-bet on dry boards
            BoardTexture.WET: 0.50,      # Lower c-bet on wet boards
            BoardTexture.COORDINATED: 0.55,
            BoardTexture.PAIRED: 0.60,
        },
        Street.TURN: {
            BoardTexture.DRY: 0.45,      # Double barrel less frequent
            BoardTexture.WET: 0.35,
            BoardTexture.COORDINATED: 0.40,
            BoardTexture.PAIRED: 0.50,
        },
        Street.RIVER: {
            BoardTexture.DRY: 0.35,      # Triple barrel most selective
            BoardTexture.WET: 0.25,
            BoardTexture.COORDINATED: 0.30,
            BoardTexture.PAIRED: 0.40,
        },
    }

    @staticmethod
    def get_action_frequencies(
        hand: list[int],
        board: list[int],
        is_ip: bool,
        street: Street = Street.FLOP,
        facing_bet: bool = False,
        pot: int = 0,
        to_call: int = 0,
        hero_stack: int = 0,
    ) -> Dict[str, float]:
        """Get action frequencies for a postflop situation.

        Args:
            hand: Hero's hole cards (treys ints)
            board: Community cards
            is_ip: In position (True) or out of position (False)
            street: Current street
            facing_bet: Whether facing a bet
            pot: Current pot size
            to_call: Amount to call
            hero_stack: Hero's remaining stack

        Returns:
            Dict mapping action names to probabilities (sum = 1.0)
        """
        # Classify hand
        category = HandClassifier.classify(hand, board)

        # Get board texture
        textures = BoardAnalyzer.get_texture(board)

        # Get pot odds
        pot_odds = BoardAnalyzer.get_pot_odds(pot, to_call) if facing_bet else 0.0

        # Get SPR
        spr = BoardAnalyzer.get_spr(hero_stack, pot)

        # Get base frequencies
        if facing_bet:
            # Defense mode
            return PostflopStrategy._get_defense_frequencies(
                category, pot_odds, spr, is_ip, textures
            )
        else:
            # Aggression mode
            return PostflopStrategy._get_aggression_frequencies(
                category, street, textures, is_ip, spr
            )

    @staticmethod
    def _get_defense_frequencies(
        category: HandCategory,
        pot_odds: float,
        spr: float,
        is_ip: bool,
        textures: list[BoardTexture],
    ) -> Dict[str, float]:
        """Get frequencies when facing a bet."""
        # Calculate equity threshold
        equity_threshold = pot_odds + 0.05  # Slightly profitable to call

        # Get base response based on hand strength
        if category in (HandCategory.SET, HandCategory.STRAIGHT, HandCategory.FLUSH,
                       HandCategory.FULL_HOUSE, HandCategory.QUADS, HandCategory.STRAIGHT_FLUSH):
            # Very strong hands
            return {"raise": 0.7, "call": 0.3, "fold": 0.0}

        elif category in (HandCategory.OVERPAIR, HandCategory.TOP_PAIR, HandCategory.TWO_PAIR):
            # Strong hands
            if is_ip:
                return {"raise": 0.3, "call": 0.6, "fold": 0.1}
            else:
                return {"raise": 0.2, "call": 0.5, "fold": 0.3}

        elif category in (HandCategory.STRONG_PAIR, HandCategory.MEDIUM_PAIR, HandCategory.DRAW):
            # Medium strength or draws
            if BoardTexture.MONOTONE in textures or BoardTexture.COORDINATED in textures:
                # More volatile board - tighter
                return {"raise": 0.1, "call": 0.4, "fold": 0.5}
            else:
                return {"raise": 0.15, "call": 0.5, "fold": 0.35}

        else:  # WEAK_PAIR, HIGH_CARD
            # Weak hands
            if BoardTexture.DRY in textures:
                # Dry board - more fold equity
                return {"raise": 0.2, "call": 0.2, "fold": 0.6}
            else:
                # Wet board - mostly fold
                return {"raise": 0.1, "call": 0.15, "fold": 0.75}

    @staticmethod
    def _get_aggression_frequencies(
        category: HandCategory,
        street: Street,
        textures: list[BoardTexture],
        is_ip: bool,
        spr: float,
    ) -> Dict[str, float]:
        """Get frequencies when opening (not facing a bet)."""
        # Adjust frequencies based on barreling
        base_freqs = PostflopStrategy._IP_FREQUENCIES if is_ip else PostflopStrategy._OOP_FREQUENCIES

        freqs = base_freqs.get(category, (0.0, 0.0, 1.0, 0.0, 0.0, 0.0))
        bet_75, bet_50, check, call, raise_, fold = freqs

        # Adjust for barreling (multi-street aggression)
        barrel_freq = PostflopStrategy._get_barrel_frequency(street, textures)
        if street != Street.FLOP and category not in (HandCategory.SET, HandCategory.FLUSH,
                                                       HandCategory.STRAIGHT, HandCategory.FULL_HOUSE):
            # Reduce betting on later streets unless very strong
            bet_75 *= barrel_freq
            bet_50 *= barrel_freq
            check += (1 - barrel_freq) * 0.5

        # Adjust for SPR
        if spr < 3:  # Low SPR - commit more
            bet_75 += 0.1
            check -= 0.1
        elif spr > 10:  # High SPR - more cautious
            bet_75 -= 0.1
            check += 0.1

        # Normalize
        total = bet_75 + bet_50 + check + call + raise_ + fold
        if total > 0:
            bet_75 /= total
            bet_50 /= total
            check /= total
            call /= total
            raise_ /= total
            fold /= total

        return {
            "bet_75": max(0.0, min(1.0, bet_75)),
            "bet_50": max(0.0, min(1.0, bet_50)),
            "check": max(0.0, min(1.0, check)),
            "call": max(0.0, min(1.0, call)),
            "raise": max(0.0, min(1.0, raise_)),
            "fold": max(0.0, min(1.0, fold)),
        }

    @staticmethod
    def _get_barrel_frequency(street: Street, textures: list[BoardTexture]) -> float:
        """Get barreling frequency for a street and texture."""
        street_freqs = PostflopStrategy._BARREL_FREQUENCIES.get(street, {})

        # Find matching texture
        for texture in textures:
            if texture in street_freqs:
                return street_freqs[texture]

        # Default
        return 0.5

    @staticmethod
    def get_equity_adjusted_frequencies(
        hand: list[int],
        board: list[int],
        is_ip: bool,
        pot: int = 0,
        to_call: int = 0,
        hero_stack: int = 0,
        num_simulations: int = 500,
    ) -> Dict[str, float]:
        """Get frequencies adjusted by actual equity calculation.

        This uses Monte Carlo equity calculation for more accurate decisions,
        but is slower than the categorical approach.
        """
        # Get base frequencies
        street = Street.FLOP
        if len(board) == 4:
            street = Street.TURN
        elif len(board) == 5:
            street = Street.RIVER

        facing_bet = to_call > 0
        base_freqs = PostflopStrategy.get_action_frequencies(
            hand, board, is_ip, street, facing_bet, pot, to_call, hero_stack
        )

        # Calculate equity
        equity = equity_montecarlo(
            hole_cards=hand,
            community_cards=board,
            num_simulations=num_simulations,
        )

        # Adjust based on equity
        if facing_bet:
            # Defense mode: compare equity to pot odds
            pot_odds = BoardAnalyzer.get_pot_odds(pot, to_call)
            if equity < pot_odds - 0.1:  # Significantly -EV
                base_freqs["fold"] = min(1.0, base_freqs.get("fold", 0) + 0.3)
                base_freqs["call"] = max(0.0, base_freqs.get("call", 0) - 0.2)
                base_freqs["raise"] = max(0.0, base_freqs.get("raise", 0) - 0.1)
            elif equity > pot_odds + 0.1:  # Significantly +EV
                base_freqs["call"] = min(1.0, base_freqs.get("call", 0) + 0.2)
                base_freqs["fold"] = max(0.0, base_freqs.get("fold", 0) - 0.2)

        # Normalize
        total = sum(base_freqs.values())
        if total > 0:
            for key in base_freqs:
                base_freqs[key] /= total

        return base_freqs


# Convenience function for direct use
def postflop_decision(
    hand: list[int],
    board: list[int],
    is_ip: bool,
    facing_bet: bool = False,
    pot: int = 0,
    to_call: int = 0,
    hero_stack: int = 0,
    use_equity: bool = False,
) -> Dict[str, float]:
    """Get postflop action frequencies.

    Args:
        hand: Hero's hole cards (treys ints)
        board: Community cards
        is_ip: In position
        facing_bet: Whether facing a bet
        pot: Pot size
        to_call: Amount to call
        hero_stack: Hero's stack
        use_equity: If True, use Monte Carlo equity for adjustment

    Returns:
        Dict of action name -> probability
    """
    if use_equity and board:
        return PostflopStrategy.get_equity_adjusted_frequencies(
            hand, board, is_ip, pot, to_call, hero_stack
        )
    else:
        return PostflopStrategy.get_action_frequencies(
            hand, board, is_ip, Street.FLOP, facing_bet, pot, to_call, hero_stack
        )
