"""Tests for the database module: connection, table creation, CRUD operations."""
import os
import tempfile
import sqlite3
import pytest
from database.models import (
    get_connection, init_db, insert_hand, insert_decision, insert_snapshot,
    upsert_player_stats, query_hands, query_decisions_for_hand, query_player_stats,
)


@pytest.fixture
def db_conn():
    """Create a temporary database for each test."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    conn = get_connection(path)
    init_db(conn)
    yield conn
    conn.close()
    os.unlink(path)


class TestDatabaseConnection:
    def test_connection_created(self, db_conn):
        assert db_conn is not None

    def test_wal_mode(self, db_conn):
        row = db_conn.execute("PRAGMA journal_mode").fetchone()
        assert row[0] == "wal"

    def test_foreign_keys_enabled(self, db_conn):
        row = db_conn.execute("PRAGMA foreign_keys").fetchone()
        assert row[0] == 1


class TestTableCreation:
    def test_hand_record_table(self, db_conn):
        rows = db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='hand_record'"
        ).fetchall()
        assert len(rows) == 1

    def test_decision_record_table(self, db_conn):
        rows = db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='decision_record'"
        ).fetchall()
        assert len(rows) == 1

    def test_game_snapshot_table(self, db_conn):
        rows = db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='game_snapshot'"
        ).fetchall()
        assert len(rows) == 1

    def test_player_stats_table(self, db_conn):
        rows = db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='player_stats'"
        ).fetchall()
        assert len(rows) == 1

    def test_all_tables_created(self, db_conn):
        tables = db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = {r[0] for r in tables}
        assert {"hand_record", "decision_record", "game_snapshot", "player_stats"}.issubset(table_names)

    def test_idempotent_init(self, db_conn):
        # Calling init_db again should not fail
        init_db(db_conn)
        tables = db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        assert len(tables) >= 4


class TestHandRecord:
    def test_insert_hand(self, db_conn):
        hid = insert_hand(db_conn, hand_number=1, num_players=6, stack_depth="100bb")
        assert hid > 0

    def test_insert_hand_with_result(self, db_conn):
        hid = insert_hand(db_conn, hand_number=1, num_players=6, stack_depth="100bb",
                          winner="You", pot_size=150, hero_stack_change=50)
        row = db_conn.execute("SELECT * FROM hand_record WHERE id=?", (hid,)).fetchone()
        assert row["winner"] == "You"
        assert row["pot_size"] == 150
        assert row["hero_stack_change"] == 50

    def test_query_recent_hands(self, db_conn):
        for i in range(5):
            insert_hand(db_conn, hand_number=i + 1, num_players=6, stack_depth="100bb")
        hands = query_hands(db_conn, limit=3)
        assert len(hands) == 3
        # Most recent first
        assert hands[0]["hand_number"] == 5


class TestDecisionRecord:
    def test_insert_decision(self, db_conn):
        hid = insert_hand(db_conn, hand_number=1, num_players=6, stack_depth="100bb")
        did = insert_decision(db_conn, hand_id=hid, player_seat=0,
                               position="BTN", street="preflop",
                               action_taken="raise", action_amount=30)
        assert did > 0

    def test_insert_decision_with_gto(self, db_conn):
        hid = insert_hand(db_conn, hand_number=1, num_players=6, stack_depth="100bb")
        gto = {"fold": 0.2, "call": 0.5, "raise": 0.3}
        did = insert_decision(db_conn, hand_id=hid, player_seat=0,
                               position="BTN", street="preflop",
                               action_taken="call", gto_strategy=gto,
                               gto_ev=0.15, decision_source="lookup")
        row = db_conn.execute("SELECT * FROM decision_record WHERE id=?", (did,)).fetchone()
        assert row["gto_ev"] == 0.15
        assert row["decision_source"] == "lookup"

    def test_query_decisions_for_hand(self, db_conn):
        hid = insert_hand(db_conn, hand_number=1, num_players=6, stack_depth="100bb")
        insert_decision(db_conn, hand_id=hid, player_seat=0, position="BTN",
                        street="preflop", action_taken="raise")
        insert_decision(db_conn, hand_id=hid, player_seat=1, position="SB",
                        street="preflop", action_taken="call")
        decisions = query_decisions_for_hand(db_conn, hid)
        assert len(decisions) == 2

    def test_gto_strategy_parsed_as_dict(self, db_conn):
        hid = insert_hand(db_conn, hand_number=1, num_players=6, stack_depth="100bb")
        gto = {"fold": 0.2, "call": 0.5, "raise": 0.3}
        insert_decision(db_conn, hand_id=hid, player_seat=0, position="BTN",
                        street="preflop", action_taken="call", gto_strategy=gto)
        decisions = query_decisions_for_hand(db_conn, hid)
        assert isinstance(decisions[0]["gto_strategy"], dict)
        assert decisions[0]["gto_strategy"]["fold"] == 0.2

    def test_foreign_key_constraint(self, db_conn):
        with pytest.raises(sqlite3.IntegrityError):
            insert_decision(db_conn, hand_id=9999, player_seat=0,
                            position="BTN", street="preflop",
                            action_taken="fold")


class TestGameSnapshot:
    def test_insert_snapshot(self, db_conn):
        hid = insert_hand(db_conn, hand_number=1, num_players=6, stack_depth="100bb")
        sid = insert_snapshot(db_conn, hand_id=hid,
                               community_cards=["As", "Kd", "7s"],
                               pot=30, current_bet=10,
                               players_state=[{"seat": 0, "stack": 970}])
        assert sid > 0

    def test_snapshot_json_roundtrip(self, db_conn):
        hid = insert_hand(db_conn, hand_number=1, num_players=6, stack_depth="100bb")
        cards = ["As", "Kd", "7s"]
        state = [{"seat": 0, "stack": 970}]
        insert_snapshot(db_conn, hand_id=hid, community_cards=cards,
                        pot=30, current_bet=10, players_state=state)
        row = db_conn.execute("SELECT * FROM game_snapshot WHERE hand_id=?",
                              (hid,)).fetchone()
        import json
        assert json.loads(row["community_cards"]) == cards
        assert json.loads(row["players_state"]) == state


class TestPlayerStats:
    def test_insert_stats(self, db_conn):
        sid = upsert_player_stats(db_conn, player_name="You",
                                   total_hands=100, vpip=25.0, pfr=18.0,
                                   af=2.5, win_rate=52.0, total_won=1500)
        assert sid > 0

    def test_upsert_updates_existing(self, db_conn):
        upsert_player_stats(db_conn, player_name="You", total_hands=100, vpip=25.0)
        upsert_player_stats(db_conn, player_name="You", total_hands=200, vpip=28.0)
        stats = query_player_stats(db_conn, "You")
        assert stats["total_hands"] == 200
        assert stats["vpip"] == 28.0

    def test_query_nonexistent_player(self, db_conn):
        stats = query_player_stats(db_conn, "Nobody")
        assert stats is None

    def test_unique_player_name(self, db_conn):
        upsert_player_stats(db_conn, player_name="You", total_hands=100)
        # Should not create duplicate
        rows = db_conn.execute(
            "SELECT COUNT(*) FROM player_stats WHERE player_name='You'"
        ).fetchone()
        assert rows[0] == 1


class TestSession:
    def test_session_start_hand(self, db_conn):
        from database.session import GameSession
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        with GameSession(db_path=path) as session:
            hid = session.start_hand()
            assert hid > 0
            assert session.current_hand_id == hid
        os.unlink(path)

    def test_session_record_decision(self, db_conn):
        from database.session import GameSession
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        with GameSession(db_path=path) as session:
            session.start_hand()
            did = session.record_decision(
                player_seat=0, position="BTN", street="preflop",
                action_taken="raise", action_amount=30,
            )
            assert did > 0
        os.unlink(path)

    def test_session_end_hand(self, db_conn):
        from database.session import GameSession
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        with GameSession(db_path=path) as session:
            hid = session.start_hand()
            session.end_hand(winner="You", pot_size=100, hero_stack_change=50)
            assert session.current_hand_id is None
            # Verify data persisted
            row = session.conn.execute(
                "SELECT * FROM hand_record WHERE id=?", (hid,)
            ).fetchone()
            assert row["winner"] == "You"
        os.unlink(path)

    def test_session_no_active_hand_raises(self, db_conn):
        from database.session import GameSession
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        with GameSession(db_path=path) as session:
            with pytest.raises(RuntimeError):
                session.record_decision(
                    player_seat=0, position="BTN", street="preflop",
                    action_taken="fold",
                )
        os.unlink(path)


class TestHandHistory:
    def test_get_recent_hands(self, db_conn):
        from database.history import HandHistory
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        # Insert some test data
        conn = get_connection(path)
        init_db(conn)
        for i in range(5):
            hid = insert_hand(conn, hand_number=i + 1, num_players=6,
                              stack_depth="100bb")
            insert_decision(conn, hand_id=hid, player_seat=0,
                            position="BTN", street="preflop",
                            action_taken="raise")
        conn.close()

        with HandHistory(db_path=path) as hist:
            hands = hist.get_recent_hands(limit=3)
            assert len(hands) == 3
            assert len(hands[0]["decisions"]) >= 1
        os.unlink(path)

    def test_total_hands(self, db_conn):
        from database.history import HandHistory
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        conn = get_connection(path)
        init_db(conn)
        for i in range(3):
            insert_hand(conn, hand_number=i + 1, num_players=6,
                        stack_depth="100bb")
        conn.close()

        with HandHistory(db_path=path) as hist:
            assert hist.total_hands() == 3
        os.unlink(path)

    def test_compute_vpip(self, db_conn):
        from database.history import HandHistory
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        conn = get_connection(path)
        init_db(conn)
        # 3 hands: 2 with voluntary action, 1 fold
        for action in ["call", "raise", "fold"]:
            hid = insert_hand(conn, hand_number=1, num_players=6,
                              stack_depth="100bb")
            insert_decision(conn, hand_id=hid, player_seat=0,
                            position="BTN", street="preflop",
                            action_taken=action)
        conn.close()

        with HandHistory(db_path=path) as hist:
            vpip = hist.compute_vpip(player_seat=0)
            assert 0 < vpip <= 100
        os.unlink(path)
