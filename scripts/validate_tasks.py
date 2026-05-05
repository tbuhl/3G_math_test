from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from matgame.db import DEFAULT_TASK_COUNT
from matgame.evaluator import evaluate_answer_detailed
from matgame.task_generator import create_task_bank


BAD_TEXT_PATTERNS = [
    re.compile(r"\+\s*-"),
    re.compile(r"--"),
    re.compile(r"\b0x\b"),
    re.compile(r"\b1x\b"),
]

BAD_PROMPT_PATTERNS = [
    re.compile(r"\s\*\s"),
    re.compile(r"sqrt\("),
    re.compile(r"\^\("),
]


def _task_text_fields(task: Dict[str, Any]) -> Iterable[str]:
    yield str(task["prompt"])
    yield from (str(hint) for hint in task["hints"])
    yield from (str(step["prompt"]) for step in task["step_checks"])
    yield from (str(line) for line in task["solution"])
    if task["answer"].get("type") == "choice":
        yield from (str(option["text"]) for option in task["answer"].get("options", []))


def _response_for(answer: Dict[str, Any]) -> str:
    answer_type = answer.get("type")
    if answer_type == "number":
        return str(answer["value"])
    if answer_type in {"pair", "tuple"}:
        return "|".join(str(value) for value in answer["values"])
    if answer_type == "set":
        return ",".join(str(value) for value in answer["values"])
    if answer_type == "choice":
        return str(answer["correct"])
    if answer_type == "text":
        return str(answer["value"])
    raise ValueError(f"Ukendt svartype: {answer_type}")


def validate(tasks: List[Dict[str, Any]]) -> List[str]:
    errors: List[str] = []
    ids = [task["id"] for task in tasks]
    if len(ids) != len(set(ids)):
        errors.append("Task-id'er er ikke unikke.")

    for task in tasks:
        for pattern in BAD_TEXT_PATTERNS:
            for field in _task_text_fields(task):
                if pattern.search(field):
                    errors.append(f"{task['id']}: dårlig notation matcher {pattern.pattern!r}: {field}")
                    break

        for pattern in BAD_PROMPT_PATTERNS:
            if pattern.search(str(task["prompt"])):
                errors.append(f"{task['id']}: prompt ligner programmernotation: {task['prompt']}")

        result = evaluate_answer_detailed(task["answer"], _response_for(task["answer"]))
        if not result["is_correct"]:
            errors.append(f"{task['id']}: facit kan ikke valideres: {result}")

    return errors


if __name__ == "__main__":
    tasks = create_task_bank(total_tasks=DEFAULT_TASK_COUNT, seed=20260228)
    errors = validate(tasks)
    topic_counts = Counter(task["topic"] for task in tasks)
    print(f"Validerede opgaver: {len(tasks)}")
    print("Emner:")
    for topic, count in sorted(topic_counts.items()):
        print(f"  {topic}: {count}")

    if errors:
        print("\nFejl:")
        for error in errors[:50]:
            print(f"  - {error}")
        if len(errors) > 50:
            print(f"  ... og {len(errors) - 50} flere")
        raise SystemExit(1)

    print("Alle opgaver bestod notations- og facitkontrol.")
