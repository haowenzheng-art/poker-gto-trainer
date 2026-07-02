"""Tests for the core game engine.

Covers: deck, evaluator, betting round logic, pot management, table flow.
"""
import pytest
from engine.deck import Deck, card_str, card_pretty
from engine.evaluator import evaluate_hand, equity_montecarlo, HandResult
from engine.betting import BettingRound
from engine.pot import PotManager
from engine.table import Table
from models.player import Player
from models.action import Action, ActionType, fold, check, call, bet, raise_to, all_in
from models.game_state import GameState
from treys import Card


# ============================================================
# Deck tests
# ============================================================

class TestDeck:
    def test_deck_has_52_cards(self):
        deck = Deck()
        assert deck.remaining == 52

    def test_deal_reduces_count(self):
        deck = Deck()
        deck.deal()
        assert deck.remaining == 51

    def test_deal_hand_returns_two(self):
        deck = Deck()
        hand = deck.deal_hand()
        assert len(hand) == 2
        assert isinstance(hand[0], int)
        assert isinstance(hand[1], int)

    def test_deal_5_community(self):
        deck = Deck()
        cards = deck.deal(5)
        assert len(cards) == 5
        assert deck.remaining == 47

    def test_no_duplicate_cards(self):
        deck = Deck()
        all_cards = []
        while deck.remaining > 0:
            all_cards.append(deck.deal())
        assert len(set(all_cards)) == 52


# ============================================================
# Evaluator tests
# ============================================================

class TestEvaluator:
    def test_pair_beats_high_card(self):
        # Pair of aces on a low board
        hand1 = (Card.new("As"), Card.new("Ad"))
        board = [Card.new("8s"), Card.new("6h"), Card.new("4d"), Card.new("3c"), Card.new("2s")]
        r1 = evaluate_hand(hand1, board)

        # J9 high (no pair, no draw)
        hand2 = (Card.new("Jd"), Card.new("9d"))
        r2 = evaluate_hand(hand2, board)

        assert r1 < r2  # lower score = better hand in treys

    def test_flush_beats_straight(self):
        hand_flush = (Card.new("As"), Card.new("Ks"))
        hand_straight = (Card.new("9d"), Card.new("8d"))
        board = [Card.new("Qs"), Card.new("Js"), Card.new("Ts"), Card.new("5h"), Card.new("2c")]

        r_flush = evaluate_hand(hand_flush, board)
        r_straight = evaluate_hand(hand_straight, board)

        assert r_flush < r_straight  # flush beats straight

    def test_hand_name(self):
        hand = (Card.new("As"), Card.new("Ks"))
        board = [Card.new("Qs"), Card.new("Js"), Card.new("Ts"), Card.new("5h"), Card.new("2c")]
        result = evaluate_hand(hand, board)
        assert "Royal Flush" in result.name or "Straight Flush" in result.name

    def test_equity_aa_vs_kk(self):
        aa = (Card.new("As"), Card.new("Ad"))
        board = []
        eq = equity_montecarlo(aa, board, num_opponents=1, simulations=2000)
        assert eq > 0.75  # AA should be >75% vs random, much higher vs KK

    def test_equity_monotonic_with_board(self):
        """With a made hand, adding matching board cards should not decrease equity."""
        hand = (Card.new("As"), Card.new("Ad"))
        eq_preflop = equity_montecarlo(hand, [], num_opponents=1, simulations=1000)
        eq_flop = equity_montecarlo(hand, [Card.new("Ac"), Card.new("5h"), Card.new("2d")],
                                     num_opponents=1, simulations=1000)
        # Flopping trips should increase equity
        assert eq_flop > eq_preflop


# ============================================================
# Betting round tests
# ============================================================

class TestBettingRound:
    def _make_state(self, players, current_bet=0, dealer=0, sb=5, bb=10):
        state = GameState(
            players=players,
            current_bet=current_bet,
            min_raise=bb,
            dealer_seat=dealer,
            sb_amount=sb,
            bb_amount=bb,
            pot=sum(p.current_bet for p in players),
        )
        return state

    def test_round_complete_when_all_checked(self):
        """All players check => round complete."""
        p1 = Player("A", 0, 1000)
        p2 = Player("B", 1, 1000)
        p1.has_acted = True
        p2.has_acted = True
        p1.current_bet = 0
        p2.current_bet = 0

        state = self._make_state([p1, p2])
        br = BettingRound(state)
        assert br.is_complete()

    def test_round_not_complete_if_someone_hasnt_acted(self):
        p1 = Player("A", 0, 1000)
        p2 = Player("B", 1, 1000)
        p1.has_acted = True
        p2.has_acted = False

        state = self._make_state([p1, p2])
        br = BettingRound(state)
        assert not br.is_complete()

    def test_round_complete_after_all_called(self):
        """Someone bets, everyone calls => round complete."""
        p1 = Player("A", 0, 1000)
        p2 = Player("B", 1, 1000)
        p1.has_acted = True
        p2.has_acted = True
        p1.current_bet = 20
        p2.current_bet = 20
        state = self._make_state([p1, p2], current_bet=20)
        br = BettingRound(state)
        assert br.is_complete()

    def test_round_not_complete_if_bet_unequal(self):
        p1 = Player("A", 0, 1000)
        p2 = Player("B", 1, 1000)
        p1.has_acted = True
        p2.has_acted = True
        p1.current_bet = 20
        p2.current_bet = 10
        state = self._make_state([p1, p2], current_bet=20)
        br = BettingRound(state)
        assert not br.is_complete()

    def test_fold_leaves_one_player(self):
        p1 = Player("A", 0, 1000)
        p2 = Player("B", 1, 1000)
        p2.is_active = False  # folded

        state = self._make_state([p1, p2])
        br = BettingRound(state)
        assert len(state.active_players()) == 1

    def test_process_call(self):
        p1 = Player("A", 0, 1000)
        p2 = Player("B", 1, 1000)
        state = self._make_state([p1, p2], current_bet=20)
        state.current_seat = 0
        p1.current_bet = 0

        br = BettingRound(state)
        br.process_action(p1, Action(ActionType.CALL, 20))

        assert p1.current_bet == 20
        assert p1.stack == 980
        assert p1.has_acted

    def test_process_raise_resets_others(self):
        p1 = Player("A", 0, 1000)
        p2 = Player("B", 1, 1000)
        p3 = Player("C", 2, 1000)
        p1.has_acted = True  # had already called
        p2.has_acted = False
        p3.has_acted = True  # had already called

        state = self._make_state([p1, p2, p3], current_bet=20)
        state.current_seat = 1
        p2.current_bet = 0

        br = BettingRound(state)
        br.process_action(p2, Action(ActionType.RAISE, 60))

        # P2 should be marked as acted
        assert p2.has_acted
        # P1 and P3 should be reset (need to respond to raise)
        assert not p1.has_acted
        assert not p3.has_acted

    def test_all_in_player_skipped(self):
        p1 = Player("A", 0, 1000)
        p2 = Player("B", 1, 1000)
        p2.is_all_in = True
        p2.has_acted = True

        state = self._make_state([p1, p2])
        br = BettingRound(state)
        # p2 can't act, so next seat should be None or skip to p1
        assert not p2.can_act()

    def test_preflop_bb_option(self):
        """BB should get to act even if everyone just calls preflop."""
        p1 = Player("A", 0, 1000)  # UTG
        p2 = Player("B", 1, 1000)  # BB
        p1.current_bet = 10
        p2.current_bet = 10  # BB
        p1.has_acted = True  # called
        # BB has NOT acted (has option)

        state = self._make_state([p1, p2], current_bet=10)
        state.current_seat = 1

        br = BettingRound(state)
        assert not br.is_complete()  # BB still has option

    def test_process_check(self):
        p1 = Player("A", 0, 1000)
        state = self._make_state([p1], current_bet=0)
        state.current_seat = 0

        br = BettingRound(state)
        br.process_action(p1, Action(ActionType.CHECK))

        assert p1.has_acted
        assert p1.last_action == "check"


# ============================================================
# Pot manager tests
# ============================================================

class TestPotManager:
    def test_simple_pot_no_all_in(self):
        pm = PotManager()
        players = [
            Player("A", 0, 900, current_bet=0, total_bet=100),
            Player("B", 1, 900, current_bet=0, total_bet=100),
        ]
        # Mark as active
        players[0].is_active = True
        players[1].is_active = True
        # Fix: use direct attribute set since Player has different init
        players[0].total_bet = 100
        players[1].total_bet = 100

        pots = pm.calculate_pots(players)
        assert len(pots) == 1
        assert pots[0]['amount'] == 200

    def test_side_pot(self):
        """Player A all-in for 50, Player B bet 100. Main pot=100, side pot=50."""
        pm = PotManager()
        p1 = Player("A", 0, 0)
        p1.is_all_in = True
        p1.total_bet = 50
        p1.is_active = True

        p2 = Player("B", 1, 900)
        p2.total_bet = 100
        p2.is_active = True

        pots = pm.calculate_pots([p1, p2])
        assert len(pots) == 2
        # Main pot: both contribute 50
        assert pots[0]['amount'] == 100
        # Side pot: only B contributes 50
        assert pots[1]['amount'] == 50

    def test_three_way_all_in(self):
        p1 = Player("A", 0, 0)
        p1.is_all_in = True
        p1.total_bet = 30
        p1.is_active = True

        p2 = Player("B", 1, 0)
        p2.is_all_in = True
        p2.total_bet = 60
        p2.is_active = True

        p3 = Player("C", 2, 400)
        p3.total_bet = 60
        p3.is_active = True

        pm = PotManager()
        pots = pm.calculate_pots([p1, p2, p3])

        # Pot 1: everyone contributes 30 = 90
        # Pot 2: B and C contribute 30 more = 60
        # Total should be 150
        assert sum(p['amount'] for p in pots) == 150

    def test_total_pot(self):
        pm = PotManager()
        p1 = Player("A", 0, 900)
        p1.total_bet = 100
        p2 = Player("B", 1, 900)
        p2.total_bet = 100
        assert pm.total_pot([p1, p2]) == 200


# ============================================================
# Table integration tests
# ============================================================

class TestTable:
    def test_start_hand_deals_cards(self):
        table = Table(num_players=6, stack_bb=100)
        state = table.start_hand()
        for p in state.players:
            assert p.hand is not None
            assert len(p.hand) == 2

    def test_start_hand_posts_blinds(self):
        table = Table(num_players=6, stack_bb=100, sb=5, bb=10)
        state = table.start_hand()

        sb_player = state.get_player_at_seat(state.sb_seat)
        bb_player = state.get_player_at_seat(state.bb_seat)

        assert sb_player.total_bet == 5
        assert bb_player.total_bet == 10
        assert state.pot == 15

    def test_heads_up_sb_is_dealer(self):
        table = Table(num_players=2, stack_bb=100)
        state = table.start_hand()

        # In heads-up, SB = dealer
        assert state.sb_seat == state.dealer_seat

    def test_heads_up_sb_acts_first_preflop(self):
        table = Table(num_players=2, stack_bb=100)
        state = table.start_hand()

        # In heads-up, SB/BTN acts first preflop
        assert state.current_seat == state.sb_seat

    def test_full_hand_2_players(self):
        """Play a complete hand: both players check/call to showdown."""
        table = Table(num_players=2, stack_bb=100, sb=5, bb=10)
        state = table.start_hand()

        # SB acts first preflop (heads-up)
        assert state.current_seat == state.sb_seat
        sb_player = state.get_player_at_seat(state.sb_seat)

        # SB calls (matches BB)
        available = table.get_available_actions()
        call_action = next(a for a in available if a.type == ActionType.CALL)
        state = table.process_action(call_action)

        # BB checks (option)
        available = table.get_available_actions()
        check_action = next(a for a in available if a.type == ActionType.CHECK)
        state = table.process_action(check_action)

        # Now flop
        assert state.round == "flop"
        assert len(state.community_cards) == 3

    def test_fold_wins_pot(self):
        """If one player folds, the other wins."""
        table = Table(num_players=2, stack_bb=100, sb=5, bb=10)
        state = table.start_hand()

        initial_stack = state.get_player_at_seat(state.bb_seat).stack

        # SB folds
        available = table.get_available_actions()
        fold_action = next(a for a in available if a.type == ActionType.FOLD)
        state = table.process_action(fold_action)

        assert state.is_hand_over
        bb_player = state.get_player_at_seat(state.bb_seat)
        # BB should win the pot (15 from blinds)
        assert bb_player.stack > initial_stack

    def test_advance_dealer(self):
        table = Table(num_players=6, stack_bb=100)
        old_dealer = table.dealer_seat
        table.start_hand()
        table.advance_dealer()
        assert table.dealer_seat == (old_dealer + 1) % 6

    def test_6max_preflop_order(self):
        """In 6-max, UTG (seat after BB) acts first preflop."""
        table = Table(num_players=6, stack_bb=100)
        state = table.start_hand()

        # UTG = seat after BB
        utg_seat = (state.bb_seat + 1) % 6
        assert state.current_seat == utg_seat

    def test_get_available_actions_preflop(self):
        table = Table(num_players=6, stack_bb=100)
        state = table.start_hand()

        available = table.get_available_actions()
        types = {a.type for a in available}

        # First to act preflop: can fold, call, or raise
        assert ActionType.FOLD in types
        assert ActionType.CALL in types
        # Should be able to raise
        assert any(t in types for t in (ActionType.RAISE, ActionType.ALL_IN))

    def test_process_all_in(self):
        """Test all-in scenario."""
        table = Table(num_players=2, stack_bb=10, sb=5, bb=10)  # short stacks
        state = table.start_hand()

        # SB goes all-in
        available = table.get_available_actions()
        all_in_action = next((a for a in available if a.type == ActionType.ALL_IN), None)
        if all_in_action:
            state = table.process_action(all_in_action)
            sb = state.get_player_at_seat(state.sb_seat)
            assert sb.is_all_in

    def test_showdown_distributes_pot(self):
        """Play to showdown and verify pot is distributed."""
        table = Table(num_players=2, stack_bb=100, sb=5, bb=10)
        state = table.start_hand()

        sb_initial = state.get_player_at_seat(state.sb_seat).stack + 5  # +blind
        bb_initial = state.get_player_at_seat(state.bb_seat).stack + 10

        # SB calls, BB checks => flop
        available = table.get_available_actions()
        state = table.process_action(next(a for a in available if a.type == ActionType.CALL))

        available = table.get_available_actions()
        state = table.process_action(next(a for a in available if a.type == ActionType.CHECK))

        # Flop: check-check
        for _ in range(3):  # flop, turn, river
            if state.is_hand_over:
                break
            available = table.get_available_actions()
            state = table.process_action(next(a for a in available if a.type == ActionType.CHECK))
            if state.is_hand_over:
                break
            available = table.get_available_actions()
            state = table.process_action(next(a for a in available if a.type == ActionType.CHECK))

        assert state.is_hand_over
        # One player should have more chips (or equal if split)
        total = sum(p.stack for p in state.players)
        assert total == sb_initial + bb_initial  # conservation of chips

    def test_position_names(self):
        table = Table(num_players=6, stack_bb=100)
        state = table.start_hand()

        # Dealer should be BTN
        assert table.get_position_name(state.dealer_seat) == "BTN"

        # 2-player
        table2 = Table(num_players=2, stack_bb=100)
        state2 = table2.start_hand()
        assert table2.get_position_name(state2.dealer_seat) == "BTN/SB"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
