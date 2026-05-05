from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from matgame.db import DEFAULT_DB_PATH, DEFAULT_TASK_COUNT, connect, init_schema, seed_tasks
from matgame.task_generator import create_task_bank


if __name__ == "__main__":
    conn = connect(DEFAULT_DB_PATH)
    init_schema(conn)
    tasks = create_task_bank(total_tasks=DEFAULT_TASK_COUNT, seed=20260228)
    seed_tasks(conn, tasks)
    count = len(tasks)

    rows = conn.execute(
        "SELECT id, topic, subtype, difficulty, points, prompt, answer_json, hints_json, step_checks_json, solution_json FROM tasks ORDER BY id"
    ).fetchall()

    payload = []
    for row in rows:
        payload.append(
            {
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
        )

    export_path = ROOT / "data" / "delprove1_tasks.json"
    export_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Database klar: {DEFAULT_DB_PATH}")
    print(f"Antal opgaver: {count}")
    print(f"JSON eksport: {export_path}")
