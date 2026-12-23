#!/usr/bin/env python3
"""
Restore Habit Journal records from a Habit Journal JSON export.

Run from the project root:
  python restore_habit_journal_from_json.py /path/to/habit-tracker-export.json

The script:
- backs up the target SQLite database first;
- preserves existing habit records;
- inserts missing habits, schedules, exercise sessions, and sleep sessions;
- preserves source IDs and timestamps;
- skips records whose IDs already exist (safe to re-run for the same export).
"""
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
DB_PATH = PROJECT / "backend" / "storage" / "habit_tracker.db"

def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")

def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python restore_habit_journal_from_json.py /path/to/habit-tracker-export.json")

    export_path = Path(sys.argv[1]).expanduser().resolve()
    if not export_path.is_file():
        fail(f"JSON export not found: {export_path}")
    if not DB_PATH.is_file():
        fail(f"SQLite database not found: {DB_PATH}")

    try:
        payload = json.loads(export_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"Could not read JSON export: {exc}")

    for key in ("habits", "sessions", "sleep_sessions"):
        if not isinstance(payload.get(key), list):
            fail(f"Export is missing a valid '{key}' array.")

    backup_dir = DB_PATH.parent / "recovery_backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / (
        f"habit_tracker_before_restore_{datetime.now():%Y%m%d_%H%M%S_%f}.db"
    )

    # Use SQLite's online backup API to include committed WAL data.
    source = sqlite3.connect(DB_PATH)
    try:
        with sqlite3.connect(backup_path) as backup:
            source.backup(backup)
    finally:
        source.close()

    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA foreign_keys=ON")
    try:
        required_tables = {
            row[0] for row in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        expected = {"habits", "habit_schedules", "habit_sessions", "sleep_sessions"}
        missing = expected - required_tables
        if missing:
            fail(f"Database schema is missing tables: {', '.join(sorted(missing))}")

        if isinstance(payload.get("habit_rest_days"), list):
            inserted_rest_count = con.execute("SELECT COUNT(*) FROM habit_rest_days").fetchone()[0]
        before = {
            "habits": con.execute("SELECT COUNT(*) FROM habits").fetchone()[0],
            "habit_schedules": con.execute("SELECT COUNT(*) FROM habit_schedules").fetchone()[0],
            "habit_sessions": con.execute("SELECT COUNT(*) FROM habit_sessions").fetchone()[0],
            "sleep_sessions": con.execute("SELECT COUNT(*) FROM sleep_sessions").fetchone()[0],
        }

        inserted = {"habits": 0, "habit_schedules": 0, "habit_sessions": 0, "sleep_sessions": 0, "habit_rest_days": 0}

        with con:
            if isinstance(payload.get("habit_rest_days"), list):
                con.execute("""CREATE TABLE IF NOT EXISTS habit_rest_days (
                    id INTEGER PRIMARY KEY,
                    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
                    rest_date DATE NOT NULL,
                    note TEXT NOT NULL DEFAULT '',
                    CONSTRAINT uq_habit_rest_day UNIQUE (habit_id, rest_date)
                )""")
            for h in payload["habits"]:
                hid = int(h["id"])
                existing = con.execute(
                    "SELECT name FROM habits WHERE id=?", (hid,)
                ).fetchone()
                if existing and existing[0] != h["name"]:
                    fail(
                        f"Habit ID {hid} conflicts: database has '{existing[0]}', "
                        f"export has '{h['name']}'. No import was committed."
                    )
                cur = con.execute(
                    """INSERT OR IGNORE INTO habits
                    (id,name,category,measurement_type,target_frequency,active,description)
                    VALUES (?,?,?,?,?,?,?)""",
                    (
                        hid, h["name"], h.get("category", "Exercise"),
                        h.get("measurement_type", "count"),
                        int(h.get("target_frequency", 1)),
                        int(bool(h.get("active", True))),
                        h.get("description", ""),
                    ),
                )
                inserted["habits"] += cur.rowcount

            for h in payload["habits"]:
                hid = int(h["id"])
                for s in h.get("schedules", []) or []:
                    sid = s.get("id")
                    columns = "(id,habit_id,mode,slot_name,preferred_time,required)"
                    values = (
                        (sid, hid, s.get("mode", "flexible"), s.get("slot_name", ""),
                         s.get("preferred_time"), int(bool(s.get("required", False))))
                        if sid is not None else
                        (hid, s.get("mode", "flexible"), s.get("slot_name", ""),
                         s.get("preferred_time"), int(bool(s.get("required", False))))
                    )
                    sql = (
                        f"INSERT OR IGNORE INTO habit_schedules {columns} VALUES (?,?,?,?,?,?)"
                        if sid is not None else
                        "INSERT INTO habit_schedules (habit_id,mode,slot_name,preferred_time,required) VALUES (?,?,?,?,?)"
                    )
                    cur = con.execute(sql, values)
                    inserted["habit_schedules"] += cur.rowcount

            for s in payload["sessions"]:
                cur = con.execute(
                    """INSERT OR IGNORE INTO habit_sessions
                    (id,habit_id,occurred_at,duration_seconds,repetitions,
                     reached_failure,failure_type,effort,discomfort,notes)
                    VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (
                        int(s["id"]), int(s["habit_id"]), s["occurred_at"],
                        s.get("duration_seconds"), s.get("repetitions"),
                        None if s.get("reached_failure") is None else int(bool(s["reached_failure"])),
                        s.get("failure_type"), s.get("effort"),
                        s.get("discomfort", ""), s.get("notes", ""),
                    ),
                )
                inserted["habit_sessions"] += cur.rowcount

            for r in payload.get("habit_rest_days", []):
                cur = con.execute(
                    """INSERT OR IGNORE INTO habit_rest_days
                    (id,habit_id,rest_date,note) VALUES (?,?,?,?)""",
                    (int(r["id"]), int(r["habit_id"]), r["rest_date"], r.get("note", "")),
                )
                inserted["habit_rest_days"] = inserted.get("habit_rest_days", 0) + cur.rowcount

            for s in payload["sleep_sessions"]:
                cur = con.execute(
                    """INSERT OR IGNORE INTO sleep_sessions
                    (id,sleep_type,started_at,ended_at,quality,notes)
                    VALUES (?,?,?,?,?,?)""",
                    (
                        int(s["id"]), s["sleep_type"], s["started_at"],
                        s["ended_at"], s.get("quality"), s.get("notes", ""),
                    ),
                )
                inserted["sleep_sessions"] += cur.rowcount

        after = {
            "habits": con.execute("SELECT COUNT(*) FROM habits").fetchone()[0],
            "habit_rest_days": con.execute("SELECT COUNT(*) FROM habit_rest_days").fetchone()[0] if isinstance(payload.get("habit_rest_days"), list) else 0,
            "habit_schedules": con.execute("SELECT COUNT(*) FROM habit_schedules").fetchone()[0],
            "habit_sessions": con.execute("SELECT COUNT(*) FROM habit_sessions").fetchone()[0],
            "sleep_sessions": con.execute("SELECT COUNT(*) FROM sleep_sessions").fetchone()[0],
        }

    finally:
        con.close()

    print("\nRESTORE COMPLETED")
    print(f"Database: {DB_PATH}")
    print(f"Pre-restore backup: {backup_path}")
    print("\nTable counts:")
    tables = ["habits", "habit_schedules", "habit_sessions", "sleep_sessions"]
    if isinstance(payload.get("habit_rest_days"), list):
        tables.append("habit_rest_days")
    for table in tables:
        print(
            f"  {table}: {before[table]} -> {after[table]} "
            f"(inserted {inserted[table]})"
        )
    print("\nRestart the backend and refresh the frontend.")
    print("This restores only the records present in the selected JSON export.")

if __name__ == "__main__":
    main()
