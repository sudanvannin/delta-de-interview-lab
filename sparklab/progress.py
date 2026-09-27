"""Progresso do aluno em SQLite (data/progress.db)."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime

from sparklab.paths import PROGRESS_DB

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_id TEXT NOT NULL,
    passed INTEGER NOT NULL,
    message TEXT,
    ts TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS solutions_seen (
    exercise_id TEXT PRIMARY KEY,
    ts TEXT NOT NULL
);
"""


def _conn() -> sqlite3.Connection:
    PROGRESS_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(PROGRESS_DB)
    conn.executescript(SCHEMA)
    return conn


def record_attempt(exercise_id: str, passed: bool, message: str = "") -> None:
    with closing(_conn()) as c, c:
        c.execute(
            "INSERT INTO attempts (exercise_id, passed, message, ts) VALUES (?, ?, ?, ?)",
            (exercise_id, int(passed), message[:2000], datetime.now().isoformat(timespec="seconds")),
        )


def record_solution_seen(exercise_id: str) -> None:
    with closing(_conn()) as c, c:
        c.execute(
            "INSERT OR IGNORE INTO solutions_seen (exercise_id, ts) VALUES (?, ?)",
            (exercise_id, datetime.now().isoformat(timespec="seconds")),
        )


def status() -> dict[str, dict]:
    """exercise_id -> {passed, attempts, last_ts, first_pass_ts, solution_seen}."""
    with closing(_conn()) as c:
        rows = c.execute(
            """
            SELECT exercise_id,
                   MAX(passed),
                   COUNT(*),
                   MAX(ts),
                   MIN(CASE WHEN passed = 1 THEN ts END)
            FROM attempts GROUP BY exercise_id
            """
        ).fetchall()
        seen = {r[0] for r in c.execute("SELECT exercise_id FROM solutions_seen")}
    out = {
        ex: {"passed": bool(p), "attempts": n, "last_ts": last, "first_pass_ts": first, "solution_seen": ex in seen}
        for ex, p, n, last, first in rows
    }
    for ex in seen - out.keys():
        out[ex] = {"passed": False, "attempts": 0, "last_ts": None, "first_pass_ts": None, "solution_seen": True}
    return out


def active_days() -> list[str]:
    """Dias (YYYY-MM-DD) com pelo menos uma tentativa, do mais recente ao mais antigo."""
    with closing(_conn()) as c:
        return [r[0] for r in c.execute("SELECT DISTINCT substr(ts, 1, 10) d FROM attempts ORDER BY d DESC")]


def reset(exercise_id: str | None = None) -> None:
    with closing(_conn()) as c, c:
        if exercise_id:
            c.execute("DELETE FROM attempts WHERE exercise_id = ?", (exercise_id,))
            c.execute("DELETE FROM solutions_seen WHERE exercise_id = ?", (exercise_id,))
        else:
            c.execute("DELETE FROM attempts")
            c.execute("DELETE FROM solutions_seen")
