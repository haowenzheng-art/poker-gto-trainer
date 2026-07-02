"""SQLite data models for hand history, decisions, game snapshots, and player stats.

Uses direct sqlite3 for simplicity with no ORM dependency.
"""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path("data/poker_training.db")

_CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS hand_record (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hand_number INTEGER NOT NULL,
    timestamp TEXT NOT NULL,
    num_players INTEGER NOT NULL,
    stack_depth TEXT NOT NULL,
    winner TEXT,
    pot_size INTEGER DEFAULT 0,
    hero_stack_change INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS decision_record (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hand_id INTEGER NOT NULL,
    player_seat INTEGER NOT NULL,
    position TEXT NOT NULL,
    street TEXT NOT NULL,
    hand TEXT,
    action_taken TEXT NOT NULL,
    action_amount INTEGER DEFAULT 0,
    gto_strategy TEXT,
    gto_ev REAL DEFAULT 0,
    actual_ev REAL DEFAULT 0,
    decision_source TEXT,
    timestamp TEXT NOT NULL,
    FOREIGN KEY (hand_id) REFERENCES hand_record(id)
);

CREATE TABLE IF NOT EXISTS game_snapshot (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hand_id INTEGER NOT NULL,
    community_cards TEXT,
    pot INTEGER DEFAULT 0,
    current_bet INTEGER DEFAULT 0,
    players_state TEXT,
    FOREIGN KEY (hand_id) REFERENCES hand_record(id)
);

CREATE TABLE IF NOT EXISTS player_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_name TEXT NOT NULL UNIQUE,
    total_hands INTEGER DEFAULT 0,
    vpip REAL DEFAULT 0,
    pfr REAL DEFAULT 0,
    af REAL DEFAULT 0,
    win_rate REAL DEFAULT 0,
    total_won INTEGER DEFAULT 0
);
"""


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Get a database connection with row factory enabled."""
    if db_path is None:
        db_path = DB_PATH

    # Ensure db_path is a string or Path, not a connection object
    if isinstance(db_path, sqlite3.Connection):
        # If a connection object was passed, return it directly
        return db_path

    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(conn: sqlite3.Connection | None = None) -> sqlite3.Connection:
    """Create all tables if they don't exist. Returns the connection."""
    if conn is None:
        conn = get_connection()
    conn.executescript(_CREATE_TABLES_SQL)
    conn.commit()
    return conn


def insert_hand(conn: sqlite3.Connection, hand_number: int, num_players: int,
                stack_depth: str, timestamp: str | None = None,
                winner: str | None = None, pot_size: int = 0,
                hero_stack_change: int = 0) -> int:
    """Insert a hand record. Returns the hand id."""
    if timestamp is None:
        from datetime import datetime
        timestamp = datetime.now().isoformat()
    cur = conn.execute(
        """INSERT INTO hand_record
           (hand_number, timestamp, num_players, stack_depth, winner, pot_size, hero_stack_change)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (hand_number, timestamp, num_players, stack_depth, winner, pot_size, hero_stack_change),
    )
    conn.commit()
    return cur.lastrowid


def insert_decision(conn: sqlite3.Connection, hand_id: int, player_seat: int,
                    position: str, street: str, action_taken: str,
                    action_amount: int = 0, hand: str | None = None,
                    gto_strategy: dict | None = None, gto_ev: float = 0,
                    actual_ev: float = 0, decision_source: str | None = None,
                    timestamp: str | None = None) -> int:
    """Insert a decision record. Returns the decision id."""
    if timestamp is None:
        from datetime import datetime
        timestamp = datetime.now().isoformat()
    strategy_json = json.dumps(gto_strategy) if gto_strategy else None
    cur = conn.execute(
        """INSERT INTO decision_record
           (hand_id, player_seat, position, street, hand, action_taken,
            action_amount, gto_strategy, gto_ev, actual_ev, decision_source, timestamp)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (hand_id, player_seat, position, street, hand, action_taken,
         action_amount, strategy_json, gto_ev, actual_ev, decision_source, timestamp),
    )
    conn.commit()
    return cur.lastrowid


def insert_snapshot(conn: sqlite3.Connection, hand_id: int,
                    community_cards: list | None = None, pot: int = 0,
                    current_bet: int = 0, players_state: list | None = None) -> int:
    """Insert a game snapshot. Returns the snapshot id."""
    cards_json = json.dumps(community_cards) if community_cards else None
    state_json = json.dumps(players_state) if players_state else None
    cur = conn.execute(
        """INSERT INTO game_snapshot
           (hand_id, community_cards, pot, current_bet, players_state)
           VALUES (?, ?, ?, ?, ?)""",
        (hand_id, cards_json, pot, current_bet, state_json),
    )
    conn.commit()
    return cur.lastrowid


def upsert_player_stats(conn: sqlite3.Connection, player_name: str,
                        total_hands: int = 0, vpip: float = 0, pfr: float = 0,
                        af: float = 0, win_rate: float = 0,
                        total_won: int = 0) -> int:
    """Insert or update player stats. Returns the stats id."""
    cur = conn.execute(
        """INSERT INTO player_stats
           (player_name, total_hands, vpip, pfr, af, win_rate, total_won)
           VALUES (?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(player_name) DO UPDATE SET
               total_hands=excluded.total_hands,
               vpip=excluded.vpip,
               pfr=excluded.pfr,
               af=excluded.af,
               win_rate=excluded.win_rate,
               total_won=excluded.total_won""",
        (player_name, total_hands, vpip, pfr, af, win_rate, total_won),
    )
    conn.commit()
    return cur.lastrowid


def query_hands(conn: sqlite3.Connection, limit: int = 100,
                offset: int = 0) -> list[dict]:
    """Query recent hand records."""
    rows = conn.execute(
        "SELECT * FROM hand_record ORDER BY id DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    return [dict(r) for r in rows]


def query_decisions_for_hand(conn: sqlite3.Connection,
                             hand_id: int) -> list[dict]:
    """Query all decisions for a specific hand."""
    rows = conn.execute(
        "SELECT * FROM decision_record WHERE hand_id = ? ORDER BY id",
        (hand_id,),
    ).fetchall()
    results = []
    for r in rows:
        d = dict(r)
        if d.get("gto_strategy"):
            d["gto_strategy"] = json.loads(d["gto_strategy"])
        results.append(d)
    return results


def query_player_stats(conn: sqlite3.Connection,
                       player_name: str) -> dict | None:
    """Query stats for a specific player."""
    row = conn.execute(
        "SELECT * FROM player_stats WHERE player_name = ?",
        (player_name,),
    ).fetchone()
    return dict(row) if row else None
