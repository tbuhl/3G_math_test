from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .task_generator import create_task_bank

DEFAULT_DB_PATH = Path("data/delprove1_tasks.db")
CONTENT_VERSION = "2026-04-clean-exam-bank-v1"
DEFAULT_TASK_COUNT = 1200


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            topic TEXT NOT NULL,
            subtype TEXT NOT NULL,
            difficulty INTEGER NOT NULL,
            points INTEGER NOT NULL,
            prompt TEXT NOT NULL,
            answer_json TEXT NOT NULL,
            hints_json TEXT NOT NULL,
            step_checks_json TEXT NOT NULL,
            solution_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            name TEXT PRIMARY KEY,
            xp INTEGER NOT NULL DEFAULT 0,
            streak INTEGER NOT NULL DEFAULT 0,
            best_streak INTEGER NOT NULL DEFAULT 0,
            solved_count INTEGER NOT NULL DEFAULT 0,
            total_points REAL NOT NULL DEFAULT 0,
            max_points REAL NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            task_id TEXT NOT NULL,
            ts TEXT NOT NULL,
            is_correct INTEGER NOT NULL,
            earned_points REAL NOT NULL,
            max_points REAL NOT NULL,
            hints_used INTEGER NOT NULL,
            response_text TEXT,
            xp_gain INTEGER NOT NULL,
            FOREIGN KEY(user_name) REFERENCES users(name),
            FOREIGN KEY(task_id) REFERENCES tasks(id)
        );

        CREATE INDEX IF NOT EXISTS idx_attempts_user ON attempts(user_name);
        CREATE INDEX IF NOT EXISTS idx_attempts_user_task ON attempts(user_name, task_id);

        CREATE TABLE IF NOT EXISTS metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )
    conn.commit()


def seed_tasks(conn: sqlite3.Connection, tasks: List[Dict[str, Any]]) -> None:
    conn.execute("DELETE FROM tasks")
    rows = [
        (
            task["id"],
            task["topic"],
            task["subtype"],
            task["difficulty"],
            task["points"],
            task["prompt"],
            json.dumps(task["answer"], ensure_ascii=False),
            json.dumps(task["hints"], ensure_ascii=False),
            json.dumps(task["step_checks"], ensure_ascii=False),
            json.dumps(task["solution"], ensure_ascii=False),
        )
        for task in tasks
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO tasks (
            id, topic, subtype, difficulty, points, prompt,
            answer_json, hints_json, step_checks_json, solution_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.execute(
        """
        INSERT INTO metadata (key, value)
        VALUES ('content_version', ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (CONTENT_VERSION,),
    )
    conn.commit()


def ensure_seeded(
    conn: sqlite3.Connection, min_tasks: int = DEFAULT_TASK_COUNT, seed: int = 20260228
) -> int:
    row = conn.execute("SELECT COUNT(*) AS c FROM tasks").fetchone()
    current = int(row["c"]) if row else 0
    version_row = conn.execute(
        "SELECT value FROM metadata WHERE key = 'content_version'"
    ).fetchone()
    version = str(version_row["value"]) if version_row else ""
    bad_row = conn.execute(
        """
        SELECT COUNT(*) AS c
        FROM tasks
        WHERE prompt LIKE '%+ -%'
           OR prompt GLOB '*[^0-9]0x*'
           OR prompt GLOB '*[^0-9]1x*'
           OR prompt LIKE '% * %'
        """
    ).fetchone()
    bad_count = int(bad_row["c"]) if bad_row else 0

    if current >= min_tasks and version == CONTENT_VERSION and bad_count == 0:
        return current

    tasks = create_task_bank(total_tasks=min_tasks, seed=seed)
    seed_tasks(conn, tasks)
    return len(tasks)


def get_topics(conn: sqlite3.Connection) -> List[str]:
    rows = conn.execute("SELECT DISTINCT topic FROM tasks ORDER BY topic").fetchall()
    return [row["topic"] for row in rows]


def get_task_count(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COUNT(*) AS c FROM tasks").fetchone()
    return int(row["c"]) if row else 0


def parse_task_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "topic": row["topic"],
        "subtype": row["subtype"],
        "difficulty": row["difficulty"],
        "points": row["points"],
        "prompt": row["prompt"],
        "answer": json.loads(row["answer_json"]),
        "hints": json.loads(row["hints_json"]),
        "step_checks": json.loads(row["step_checks_json"]),
        "solution": json.loads(row["solution_json"]),
    }


def fetch_random_task(
    conn: sqlite3.Connection,
    user_name: str,
    topic: Optional[str] = None,
    difficulty: Optional[int] = None,
    unseen_only: bool = True,
) -> Dict[str, Any]:
    params: List[Any] = [user_name]

    where_parts = []
    if topic and topic != "Alle emner":
        where_parts.append("t.topic = ?")
        params.append(topic)
    if difficulty:
        where_parts.append("t.difficulty = ?")
        params.append(int(difficulty))

    where_sql = ""
    if where_parts:
        where_sql = " AND " + " AND ".join(where_parts)

    if unseen_only:
        row = conn.execute(
            f"""
            SELECT t.*
            FROM tasks t
            WHERE t.id NOT IN (
                SELECT task_id FROM attempts
                WHERE user_name = ? AND is_correct = 1
            ) {where_sql}
            ORDER BY RANDOM()
            LIMIT 1
            """,
            params,
        ).fetchone()
        if row:
            return parse_task_row(row)

    params_all: List[Any] = []
    where_sql_all = ""
    where_parts_all = []
    if topic and topic != "Alle emner":
        where_parts_all.append("topic = ?")
        params_all.append(topic)
    if difficulty:
        where_parts_all.append("difficulty = ?")
        params_all.append(int(difficulty))
    if where_parts_all:
        where_sql_all = "WHERE " + " AND ".join(where_parts_all)

    row = conn.execute(
        f"""
        SELECT * FROM tasks
        {where_sql_all}
        ORDER BY RANDOM()
        LIMIT 1
        """,
        params_all,
    ).fetchone()

    if not row:
        raise RuntimeError("Ingen opgaver fundet i databasen.")

    return parse_task_row(row)


def upsert_user(conn: sqlite3.Connection, user_name: str) -> None:
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO users (name, created_at, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(name) DO UPDATE SET updated_at = excluded.updated_at
        """,
        (user_name, now, now),
    )
    conn.commit()


def get_user_stats(conn: sqlite3.Connection, user_name: str) -> Dict[str, Any]:
    upsert_user(conn, user_name)
    row = conn.execute("SELECT * FROM users WHERE name = ?", (user_name,)).fetchone()
    if not row:
        raise RuntimeError("Kunne ikke hente brugerprofil.")
    return dict(row)


def record_attempt(
    conn: sqlite3.Connection,
    user_name: str,
    task_id: str,
    is_correct: bool,
    earned_points: float,
    max_points: float,
    hints_used: int,
    response_text: str,
    xp_gain: int,
) -> None:
    upsert_user(conn, user_name)

    current = conn.execute(
        "SELECT streak, best_streak, solved_count, total_points, max_points, xp FROM users WHERE name = ?",
        (user_name,),
    ).fetchone()

    if not current:
        raise RuntimeError("Kunne ikke opdatere brugerprofil.")

    streak = int(current["streak"])
    best_streak = int(current["best_streak"])
    solved_count = int(current["solved_count"])
    total_points = float(current["total_points"])
    max_points_sum = float(current["max_points"])
    xp = int(current["xp"])

    streak = streak + 1 if is_correct else 0
    best_streak = max(best_streak, streak)
    solved_count += 1 if is_correct else 0
    total_points += float(earned_points)
    max_points_sum += float(max_points)
    xp += int(xp_gain)

    now = utc_now_iso()

    conn.execute(
        """
        INSERT INTO attempts (
            user_name, task_id, ts, is_correct, earned_points,
            max_points, hints_used, response_text, xp_gain
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_name,
            task_id,
            now,
            1 if is_correct else 0,
            float(earned_points),
            float(max_points),
            int(hints_used),
            response_text,
            int(xp_gain),
        ),
    )

    conn.execute(
        """
        UPDATE users
        SET xp = ?, streak = ?, best_streak = ?, solved_count = ?,
            total_points = ?, max_points = ?, updated_at = ?
        WHERE name = ?
        """,
        (
            xp,
            streak,
            best_streak,
            solved_count,
            total_points,
            max_points_sum,
            now,
            user_name,
        ),
    )

    conn.commit()


def get_recent_attempts(
    conn: sqlite3.Connection, user_name: str, limit: int = 10
) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT a.ts, a.task_id, a.is_correct, a.earned_points, a.max_points,
               a.hints_used, a.xp_gain, t.topic
        FROM attempts a
        JOIN tasks t ON t.id = a.task_id
        WHERE a.user_name = ?
        ORDER BY a.id DESC
        LIMIT ?
        """,
        (user_name, limit),
    ).fetchall()

    return [dict(row) for row in rows]


def get_user_aggregate(conn: sqlite3.Connection, user_name: str) -> Dict[str, Any]:
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS attempts,
            SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct,
            SUM(earned_points) AS earned,
            SUM(max_points) AS max_points
        FROM attempts
        WHERE user_name = ?
        """,
        (user_name,),
    ).fetchone()

    return {
        "attempts": int(row["attempts"] or 0),
        "correct": int(row["correct"] or 0),
        "earned": float(row["earned"] or 0.0),
        "max_points": float(row["max_points"] or 0.0),
    }


def get_topic_mastery(conn: sqlite3.Connection, user_name: str) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT
            t.topic,
            COUNT(DISTINCT t.id) AS task_count,
            COUNT(a.id) AS attempts,
            SUM(CASE WHEN a.is_correct = 1 THEN 1 ELSE 0 END) AS correct,
            SUM(a.earned_points) AS earned,
            SUM(a.max_points) AS max_points
        FROM tasks t
        LEFT JOIN attempts a
          ON a.task_id = t.id AND a.user_name = ?
        GROUP BY t.topic
        ORDER BY t.topic
        """,
        (user_name,),
    ).fetchall()

    result = []
    for row in rows:
        max_points = float(row["max_points"] or 0.0)
        earned = float(row["earned"] or 0.0)
        pct = 0.0 if max_points <= 0 else (earned / max_points) * 100
        result.append(
            {
                "topic": row["topic"],
                "task_count": int(row["task_count"] or 0),
                "attempts": int(row["attempts"] or 0),
                "correct": int(row["correct"] or 0),
                "earned": earned,
                "max_points": max_points,
                "pct": pct,
            }
        )
    return result
