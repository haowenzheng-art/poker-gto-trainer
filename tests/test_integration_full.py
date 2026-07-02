"""Simplified integration tests for Poker GTO Trainer.

Tests complete end-to-end flows including:
- Game engine + Bot + Database + Analytics
- Data persistence across sessions
- Report generation
"""
import pytest
import os

from engine.table import Table
from models.player import Player
from models.action import Action, ActionType
from bot.gto_bot import GTOBot
from strategy.loader import StrategyLoader
from database.session import GameSession, DatabaseManager
from database.models import get_connection, init_db, insert_hand, query_hands
from analytics.leak_detector import LeakDetector
from analytics.stats_calculator import StatsCalculator
from analytics.report_generator import ReportGenerator


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def temp_db_path(tmp_path):
    db_path = os.path.join(tmp_path, "test_poker.db")
    yield db_path


@pytest.fixture
def initialized_db(temp_db_path):
    conn = get_connection(temp_db_path)
    init_db(conn)
    conn.close()
    yield temp_db_path


@pytest.fixture
def strategy_loader():
    loader = StrategyLoader.get_shared()
    loader.warmup(num_players=6, stack_depth="100bb")
    return loader


# ============================================================================
# 1. Game Engine Integration Tests
# ============================================================================

class TestGameEngineIntegration:
    def test_complete_hand_flow_6max(self):
        table = Table(num_players=6, stack_bb=100)
        state = table.start_hand()
        assert state is not None
        assert state.hand_number == 1
        assert len(state.players) == 6
        assert state.round == "preflop"

    def test_various_stack_depths(self):
        stack_depths = [20, 100, 250]
        for depth in stack_depths:
            table = Table(num_players=6, stack_bb=depth)
            # Check table initialization without starting hand (so blinds not posted)
            assert table.bb_amount == 10
            assert len(table.state.players) == 6
            # All players should have initial stack before blinds
            for p in table.state.players:
                assert p.stack == depth * table.bb_amount


# ============================================================================
# 2. Bot Integration Tests
# ============================================================================

class TestBotIntegration:
    def test_bot_decision_pipeline(self, strategy_loader):
        table = Table(num_players=6, stack_bb=100)
        table.start_hand()
        bot = GTOBot(table.state.players[1], loader=strategy_loader)
        available = table.get_available_actions()
        if available:
            action = bot.decide(table.state, available)
            assert action is not None


# ============================================================================
# 3. Database Integration Tests
# ============================================================================

class TestDatabaseIntegration:
    def test_session_complete_lifecycle(self, initialized_db):
        session = GameSession(db_path=initialized_db, num_players=6, stack_depth="100bb")
        for i in range(3):
            hand_id = session.start_hand()
            assert hand_id > 0
            session.record_decision(player_seat=0, position="BTN", street="preflop", action_taken="raise", action_amount=200)
            session.end_hand(winner="Hero", pot_size=1000)
        conn = get_connection(initialized_db)
        hands = query_hands(conn, limit=10)
        assert len(hands) == 3
        conn.close()
        session.close()

    def test_database_integrity_check(self, temp_db_path):
        conn = get_connection(temp_db_path)
        init_db(conn)
        conn.close()
        manager = DatabaseManager(db_path=temp_db_path)
        result = manager.validate_integrity()
        assert result["valid"] is True


# ============================================================================
# 4. Analytics Integration Tests
# ============================================================================

class TestAnalyticsIntegration:
    def test_stats_calculator_integration(self, initialized_db):
        session = GameSession(db_path=initialized_db, num_players=6, stack_depth="100bb")
        for i in range(10):
            session.start_hand()
            session.record_decision(player_seat=0, position="BTN", street="preflop", action_taken="raise", action_amount=200)
            session.end_hand(winner="Hero", pot_size=1000)
        session.close()
        calculator = StatsCalculator(db_path=initialized_db)
        stats = calculator.calculate_all_stats()
        assert "vpip_pfr" in stats

    def test_report_generator_integration(self, initialized_db):
        session = GameSession(db_path=initialized_db, num_players=6, stack_depth="100bb")
        session.start_hand()
        session.record_decision(player_seat=0, position="BTN", street="preflop", action_taken="raise", action_amount=200)
        session.end_hand(winner="Hero", pot_size=1000)
        session.close()
        generator = ReportGenerator(db_path=initialized_db)
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            report_path = os.path.join(tmpdir, "test_report.txt")
            generator.export_to_text(report_path)
            assert os.path.exists(report_path)


# ============================================================================
# 5. End-to-End Flow Tests
# ============================================================================

class TestEndToEndFlows:
    def test_complete_training_session(self, initialized_db, strategy_loader):
        table = Table(num_players=6, stack_bb=100)
        session = GameSession(db_path=initialized_db, num_players=6, stack_depth="100bb")
        for _ in range(2):
            session.start_hand()
            table.start_hand()
            available = table.get_available_actions()
            if available:
                hero_action = available[0]
                table.process_action(hero_action)
            session.end_hand(winner="Hero", pot_size=table.state.pot)
        calculator = StatsCalculator(db_path=initialized_db)
        stats = calculator.calculate_all_stats()
        assert stats is not None
        session.close()


# ============================================================================
# 6. Performance Tests
# ============================================================================

class TestPerformanceIntegration:
    def test_many_hands_performance(self, initialized_db):
        import time
        session = GameSession(db_path=initialized_db, num_players=6, stack_depth="100bb")
        start_time = time.time()
        for _ in range(50):
            session.start_hand()
            session.record_decision(player_seat=0, position="BTN", street="preflop", action_taken="call", action_amount=100)
            session.end_hand()
        elapsed = time.time() - start_time
        assert elapsed < 5.0
        session.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
