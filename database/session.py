"""Session management: tracks the current game session and persists data."""
import json
import sqlite3
import shutil
import threading
from datetime import datetime
from pathlib import Path
from database.models import get_connection, init_db, insert_hand, insert_decision


class GameSession:
    """Manages a single game session, recording hands and decisions to the database."""

    def __init__(self, db_path: str | None = None, num_players: int = 6,
                 stack_depth: str = "100bb"):
        self.conn = get_connection(db_path)
        init_db(self.conn)
        self.num_players = num_players
        self.stack_depth = stack_depth
        self.session_start = datetime.now().isoformat()
        self._current_hand_id: int | None = None
        self._hand_number = 0

    def start_hand(self) -> int:
        """Record the start of a new hand. Returns the hand database id."""
        self._hand_number += 1
        self._current_hand_id = insert_hand(
            self.conn,
            hand_number=self._hand_number,
            num_players=self.num_players,
            stack_depth=self.stack_depth,
            timestamp=datetime.now().isoformat(),
        )
        return self._current_hand_id

    def record_decision(self, player_seat: int, position: str, street: str,
                        action_taken: str, action_amount: int = 0,
                        hand: str | None = None,
                        gto_strategy: dict | None = None,
                        gto_ev: float = 0, actual_ev: float = 0,
                        decision_source: str | None = None) -> int:
        """Record a player's decision within the current hand."""
        if self._current_hand_id is None:
            raise RuntimeError("No active hand. Call start_hand() first.")
        return insert_decision(
            self.conn, hand_id=self._current_hand_id,
            player_seat=player_seat, position=position, street=street,
            action_taken=action_taken, action_amount=action_amount,
            hand=hand, gto_strategy=gto_strategy, gto_ev=gto_ev,
            actual_ev=actual_ev, decision_source=decision_source,
        )

    def end_hand(self, winner: str | None = None, pot_size: int = 0,
                 hero_stack_change: int = 0):
        """Update the current hand record with results."""
        if self._current_hand_id is None:
            return
        self.conn.execute(
            """UPDATE hand_record SET winner=?, pot_size=?, hero_stack_change=?
               WHERE id=?""",
            (winner, pot_size, hero_stack_change, self._current_hand_id),
        )
        self.conn.commit()
        self._current_hand_id = None

    @property
    def current_hand_id(self) -> int | None:
        return self._current_hand_id

    @property
    def hand_number(self) -> int:
        return self._hand_number

    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def batch_record_decisions(self, decisions: list[dict]) -> list[int]:
        """Batch record multiple decisions in a single transaction.

        Args:
            decisions: List of decision dicts with keys: player_seat, position,
                       street, action_taken, action_amount, hand, gto_strategy,
                       gto_ev, actual_ev, decision_source

        Returns:
            List of decision IDs in the same order as input.
        """
        if self._current_hand_id is None:
            raise RuntimeError("No active hand. Call start_hand() first.")

        ids = []
        try:
            self.conn.execute("BEGIN TRANSACTION")
            for dec in decisions:
                cur = self.conn.execute(
                    """INSERT INTO decision_record
                       (hand_id, player_seat, position, street, hand,
                        action_taken, action_amount, gto_strategy,
                        gto_ev, actual_ev, decision_source, timestamp)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        self._current_hand_id,
                        dec["player_seat"],
                        dec["position"],
                        dec["street"],
                        dec.get("hand"),
                        dec["action_taken"],
                        dec["action_amount"],
                        dec.get("gto_strategy"),
                        dec.get("gto_ev", 0),
                        dec.get("actual_ev", 0),
                        dec.get("decision_source"),
                        datetime.now().isoformat(),
                    ),
                )
                ids.append(cur.lastrowid)
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        return ids

    @staticmethod
    def create_indexes(conn: sqlite3.Connection):
        """Create indexes for common query patterns."""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_decision_hand ON decision_record(hand_id)",
            "CREATE INDEX IF NOT EXISTS idx_decision_seat ON decision_record(player_seat)",
            "CREATE INDEX IF NOT EXISTS idx_decision_position ON decision_record(position)",
            "CREATE INDEX IF NOT EXISTS idx_decision_street ON decision_record(street)",
            "CREATE INDEX IF NOT EXISTS idx_decision_timestamp ON decision_record(timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_hand_timestamp ON hand_record(timestamp)",
        ]
        for sql in indexes:
            conn.execute(sql)
        conn.commit()


class DatabaseManager:
    """Manages database backup, restore, and maintenance.

    Supports full backups, incremental backups, automatic scheduled backups,
    and restore operations.
    """

    def __init__(self, db_path: str | Path | None = None):
        if db_path is None:
            from database.models import DB_PATH
            db_path = DB_PATH
        self.db_path = Path(db_path)
        self.backup_dir = self.db_path.parent / "backups"
        self.backup_dir.mkdir(exist_ok=True)
        self.incremental_dir = self.backup_dir / "incremental"
        self.incremental_dir.mkdir(exist_ok=True)

        # Auto-backup state
        self._auto_backup_enabled = False
        self._auto_backup_interval = None  # seconds
        self._auto_backup_thread = None
        self._auto_backup_stop_event = None
        self._max_backups = 10
        self._max_incremental_backups = 50

    def backup_database(self, backup_name: str | None = None, backup_type: str = "full") -> Path:
        """Create a backup of the database.

        Args:
            backup_name: Name for backup file. If None, uses timestamp.
            backup_type: Type of backup - "full" or "incremental"

        Returns:
            Path to the backup file.
        """
        if backup_type == "incremental":
            return self._create_incremental_backup(backup_name)

        # Full backup
        if backup_name is None:
            backup_name = f"poker_training_full_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"

        backup_path = self.backup_dir / backup_name
        shutil.copy2(self.db_path, backup_path)

        # Create backup metadata
        metadata = {
            "type": "full",
            "created_at": datetime.now().isoformat(),
            "original_size": self.db_path.stat().st_size,
            "backup_size": backup_path.stat().st_size,
            "db_path": str(self.db_path),
        }
        metadata_path = backup_path.with_suffix(".json")
        metadata_path.write_text(json.dumps(metadata, indent=2))

        # Cleanup old backups
        self._cleanup_old_backups()

        return backup_path

    def _create_incremental_backup(self, backup_name: str | None = None) -> Path:
        """Create an incremental backup by recording only changes.

        Since SQLite doesn't support native incremental backups, we use a
        custom approach: record new hand IDs since last backup.

        Args:
            backup_name: Name for backup file. If None, uses timestamp.

        Returns:
            Path to the incremental backup file.
        """
        if backup_name is None:
            backup_name = f"incremental_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        backup_path = self.incremental_dir / backup_name

        # Get last backup reference
        last_full_backup = self._get_latest_full_backup()
        last_hand_id = 0

        if last_full_backup:
            # Load metadata from last backup
            metadata_path = last_full_backup.with_suffix(".json")
            if metadata_path.exists():
                metadata = json.loads(metadata_path.read_text())
                last_hand_id = metadata.get("last_hand_id", 0)

        # Query new data since last backup
        conn = get_connection(self.db_path)
        try:
            # Get new hands
            new_hands = conn.execute(
                """SELECT * FROM hand_record WHERE id > ? ORDER BY id""",
                (last_hand_id,),
            ).fetchall()

            # Get new decisions
            new_decisions = conn.execute(
                """SELECT * FROM decision_record WHERE hand_id > ? ORDER BY id""",
                (last_hand_id,),
            ).fetchall()

            # Get new snapshots
            new_snapshots = conn.execute(
                """SELECT * FROM game_snapshot WHERE hand_id > ? ORDER BY id""",
                (last_hand_id,),
            ).fetchall()

            # Convert to dicts for JSON serialization
            incremental_data = {
                "metadata": {
                    "type": "incremental",
                    "created_at": datetime.now().isoformat(),
                    "last_hand_id": last_hand_id,
                    "new_hands_count": len(new_hands),
                    "new_decisions_count": len(new_decisions),
                    "new_snapshots_count": len(new_snapshots),
                },
                "hands": [dict(h) for h in new_hands],
                "decisions": [dict(d) for d in new_decisions],
                "snapshots": [dict(s) for s in new_snapshots],
            }

            backup_path.write_text(json.dumps(incremental_data, indent=2))

            # Update last full backup metadata
            if last_full_backup:
                metadata_path = last_full_backup.with_suffix(".json")
                if metadata_path.exists():
                    metadata = json.loads(metadata_path.read_text())
                    metadata["last_hand_id"] = max([h["id"] for h in new_hands], default=last_hand_id)
                    metadata_path.write_text(json.dumps(metadata, indent=2))

        finally:
            conn.close()

        # Cleanup old incremental backups
        self._cleanup_old_incremental_backups()

        return backup_path

    def _get_latest_full_backup(self) -> Path | None:
        """Get the path to the latest full backup."""
        backups = sorted(
            self.backup_dir.glob("poker_training_full_*.db"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        return backups[0] if backups else None

    def _cleanup_old_backups(self):
        """Remove old full backups, keeping only the most recent."""
        backups = sorted(
            self.backup_dir.glob("poker_training_full_*.db"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        # Remove excess backups
        for backup in backups[self._max_backups:]:
            backup.unlink()
            # Also remove metadata
            metadata = backup.with_suffix(".json")
            if metadata.exists():
                metadata.unlink()

    def _cleanup_old_incremental_backups(self):
        """Remove old incremental backups, keeping only the most recent."""
        backups = sorted(
            self.incremental_dir.glob("incremental_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        # Remove excess backups
        for backup in backups[self._max_incremental_backups:]:
            backup.unlink()

    def restore_database(self, backup_path: Path | str, include_incremental: bool = True) -> bool:
        """Restore database from a backup.

        Args:
            backup_path: Path to the backup file.
            include_incremental: If True and backup is full, applies incremental backups.

        Returns:
            True if successful.
        """
        backup_path = Path(backup_path)
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup not found: {backup_path}")

        # Create a safety backup of current database
        safety_backup = self.backup_dir / f"pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        if self.db_path.exists():
            shutil.copy2(self.db_path, safety_backup)

        try:
            if backup_path.suffix == ".json":
                # Restoring from incremental backup - need full backup first
                full_backup = self._get_latest_full_backup()
                if not full_backup:
                    raise RuntimeError("Cannot restore incremental backup without full backup")
                shutil.copy2(full_backup, self.db_path)
                self._apply_incremental_backup(backup_path)
            else:
                # Full backup restore
                shutil.copy2(backup_path, self.db_path)

                # Apply incremental backups if requested
                if include_incremental:
                    self._apply_all_incremental_backups()

            return True
        except Exception as e:
            # Restore from safety backup on error
            if safety_backup.exists():
                shutil.copy2(safety_backup, self.db_path)
            raise RuntimeError(f"Restore failed: {e}. Rolled back to previous state.") from e

    def _apply_incremental_backup(self, incremental_path: Path):
        """Apply an incremental backup to the database."""
        data = json.loads(incremental_path.read_text())
        conn = get_connection(self.db_path)

        try:
            # Insert new hands
            for hand_data in data.get("hands", []):
                conn.execute(
                    """INSERT OR IGNORE INTO hand_record
                       (id, hand_number, timestamp, num_players, stack_depth, winner, pot_size, hero_stack_change)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        hand_data["id"],
                        hand_data["hand_number"],
                        hand_data["timestamp"],
                        hand_data["num_players"],
                        hand_data["stack_depth"],
                        hand_data.get("winner"),
                        hand_data.get("pot_size", 0),
                        hand_data.get("hero_stack_change", 0),
                    ),
                )

            # Insert new decisions
            for dec_data in data.get("decisions", []):
                conn.execute(
                    """INSERT OR IGNORE INTO decision_record
                       (id, hand_id, player_seat, position, street, hand, action_taken,
                        action_amount, gto_strategy, gto_ev, actual_ev, decision_source, timestamp)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        dec_data["id"],
                        dec_data["hand_id"],
                        dec_data["player_seat"],
                        dec_data["position"],
                        dec_data["street"],
                        dec_data.get("hand"),
                        dec_data["action_taken"],
                        dec_data.get("action_amount", 0),
                        dec_data.get("gto_strategy"),
                        dec_data.get("gto_ev", 0),
                        dec_data.get("actual_ev", 0),
                        dec_data.get("decision_source"),
                        dec_data["timestamp"],
                    ),
                )

            # Insert new snapshots
            for snap_data in data.get("snapshots", []):
                conn.execute(
                    """INSERT OR IGNORE INTO game_snapshot
                       (id, hand_id, community_cards, pot, current_bet, players_state)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        snap_data["id"],
                        snap_data["hand_id"],
                        snap_data.get("community_cards"),
                        snap_data.get("pot", 0),
                        snap_data.get("current_bet", 0),
                        snap_data.get("players_state"),
                    ),
                )

            conn.commit()
        finally:
            conn.close()

    def _apply_all_incremental_backups(self):
        """Apply all incremental backups in chronological order."""
        incremental_backups = sorted(
            self.incremental_dir.glob("incremental_*.json"),
            key=lambda p: p.stat().st_mtime,
        )

        for backup in incremental_backups:
            try:
                self._apply_incremental_backup(backup)
            except Exception as e:
                print(f"Warning: Failed to apply incremental backup {backup.name}: {e}")

    def list_backups(self, backup_type: str | None = None) -> list[dict]:
        """List available backups.

        Args:
            backup_type: Filter by type - "full", "incremental", or None for all

        Returns:
            List of backup info dicts.
        """
        backups = []

        if backup_type is None or backup_type == "full":
            for backup in self.backup_dir.glob("poker_training_full_*.db"):
                metadata_path = backup.with_suffix(".json")
                metadata = {}
                if metadata_path.exists():
                    metadata = json.loads(metadata_path.read_text())

                backups.append({
                    "name": backup.name,
                    "path": str(backup),
                    "type": "full",
                    "size_mb": backup.stat().st_size / (1024 * 1024),
                    "created_at": datetime.fromtimestamp(backup.stat().st_mtime).isoformat(),
                    "metadata": metadata,
                })

        if backup_type is None or backup_type == "incremental":
            for backup in self.incremental_dir.glob("incremental_*.json"):
                data = json.loads(backup.read_text())
                metadata = data.get("metadata", {})

                backups.append({
                    "name": backup.name,
                    "path": str(backup),
                    "type": "incremental",
                    "size_mb": backup.stat().st_size / (1024 * 1024),
                    "created_at": metadata.get("created_at"),
                    "metadata": metadata,
                })

        # Sort by creation date (newest first)
        backups.sort(key=lambda b: b["created_at"], reverse=True)
        return backups

    def enable_auto_backup(self, interval_seconds: int = 3600, backup_type: str = "incremental"):
        """Enable automatic periodic backups.

        Args:
            interval_seconds: Backup interval in seconds (default: 1 hour)
            backup_type: Type of auto-backup - "full" or "incremental"
        """
        if self._auto_backup_enabled:
            self.disable_auto_backup()

        self._auto_backup_enabled = True
        self._auto_backup_interval = interval_seconds
        self._auto_backup_stop_event = threading.Event()

        def auto_backup_loop():
            while not self._auto_backup_stop_event.is_set():
                try:
                    self.backup_database(backup_type=backup_type)
                    print(f"Auto-backup created at {datetime.now()}")
                except Exception as e:
                    print(f"Auto-backup failed: {e}")

                # Wait for next interval or stop event
                self._auto_backup_stop_event.wait(interval_seconds)

        self._auto_backup_thread = threading.Thread(target=auto_backup_loop, daemon=True)
        self._auto_backup_thread.start()

    def disable_auto_backup(self):
        """Disable automatic periodic backups."""
        if self._auto_backup_stop_event:
            self._auto_backup_stop_event.set()
        if self._auto_backup_thread:
            self._auto_backup_thread.join(timeout=5)
            self._auto_backup_thread = None

        self._auto_backup_enabled = False
        self._auto_backup_stop_event = None

    @property
    def auto_backup_enabled(self) -> bool:
        """Check if auto-backup is enabled."""
        return self._auto_backup_enabled

    def cleanup_old_data(self, days: int = 90):
        """Delete hands older than specified days.

        Args:
            days: Keep data from the last N days.
        """
        cutoff = (datetime.now() - datetime.timedelta(days=days)).isoformat()

        conn = get_connection(self.db_path)
        try:
            # Get old hand IDs
            old_hand_ids = [
                r["id"] for r in conn.execute(
                    "SELECT id FROM hand_record WHERE timestamp < ?",
                    (cutoff,),
                ).fetchall()
            ]

            if old_hand_ids:
                # Delete dependent records
                for hand_id in old_hand_ids:
                    conn.execute("DELETE FROM decision_record WHERE hand_id = ?",
                               (hand_id,))
                    conn.execute("DELETE FROM game_snapshot WHERE hand_id = ?",
                               (hand_id,))

                # Delete hands
                conn.execute("DELETE FROM hand_record WHERE timestamp < ?",
                           (cutoff,))

                conn.commit()
                return len(old_hand_ids)
            return 0
        finally:
            conn.close()

    def validate_integrity(self) -> dict:
        """Check database integrity and foreign key constraints.

        Returns:
            {"valid": bool, "errors": list[str], "stats": dict}
        """
        conn = get_connection(self.db_path)
        try:
            # Check integrity
            integrity_check = conn.execute("PRAGMA integrity_check").fetchone()
            valid = integrity_check[0] == "ok"

            errors = []
            if not valid:
                errors.append(f"Integrity check: {integrity_check[0]}")

            # Check foreign keys
            fk_check = conn.execute("PRAGMA foreign_key_check").fetchall()
            if fk_check:
                for row in fk_check:
                    errors.append(
                        f"FK error: table={row[0]}, rowid={row[1]}, "
                        f"parent={row[2]}, fkid={row[3]}"
                    )

            # Statistics
            stats = {
                "hands": conn.execute("SELECT COUNT(*) FROM hand_record").fetchone()[0],
                "decisions": conn.execute("SELECT COUNT(*) FROM decision_record").fetchone()[0],
                "snapshots": conn.execute("SELECT COUNT(*) FROM game_snapshot").fetchone()[0],
                "file_size_mb": self.db_path.stat().st_size / (1024 * 1024) if self.db_path.exists() else 0,
            }

            return {"valid": valid, "errors": errors, "stats": stats}
        finally:
            conn.close()

    def fix_corrupted_data(self) -> dict:
        """Attempt to fix common data issues.

        Returns:
            {"fixed": int, "issues": list[str]}
        """
        conn = get_connection(self.db_path)
        issues = []
        fixed = 0

        try:
            # Remove decisions with invalid hand_id (orphaned)
            valid_hand_ids = set(
                r["id"] for r in conn.execute("SELECT id FROM hand_record").fetchall()
            )

            orphaned = conn.execute(
                """SELECT id FROM decision_record
                   WHERE hand_id NOT IN ({})""".format(
                    ",".join("?" * len(valid_hand_ids)) if valid_hand_ids else "NULL"
                ),
                tuple(valid_hand_ids) if valid_hand_ids else (),
            ).fetchall()

            if orphaned:
                conn.execute("DELETE FROM decision_record WHERE hand_id IS NULL")
                conn.commit()
                fixed += len(orphaned)
                issues.append(f"Removed {len(orphaned)} orphaned decisions")

            # Remove decisions with null required fields
            null_actions = conn.execute(
                """SELECT id FROM decision_record
                   WHERE action_taken IS NULL OR action_taken = ''"""
            ).fetchall()

            if null_actions:
                for r in null_actions:
                    conn.execute("DELETE FROM decision_record WHERE id = ?", (r["id"],))
                conn.commit()
                fixed += len(null_actions)
                issues.append(f"Removed {len(null_actions)} decisions with null action")

            return {"fixed": fixed, "issues": issues}
        finally:
            conn.close()

    def vacuum(self):
        """Vacuum the database to reclaim space."""
        conn = get_connection(self.db_path)
        try:
            conn.execute("VACUUM")
            conn.commit()
        finally:
            conn.close()

