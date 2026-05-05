from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Tuple


NUM_SPLIT_RE = re.compile(r"[;,\s]+")
NUM_RE = re.compile(r"[-+]?(?:\d+(?:[.,]\d+)?|[.,]\d+)")
MATH_WORD_RE = re.compile(r"[a-zA-Z]+")


def _to_float(text: str) -> float:
    value = text.strip().replace(",", ".")
    return float(value)


def _safe_eval_number(text: str) -> float:
    expr = text.strip().lower().replace(",", ".").replace("π", "pi")
    expr = expr.replace("^", "**")
    words = set(MATH_WORD_RE.findall(expr))
    if not words.issubset({"pi", "sqrt"}):
        raise ValueError("Unsupported expression")
    if not re.fullmatch(r"[0-9+\-*/().\s*piqsqrt]+", expr):
        raise ValueError("Unsafe expression")

    expr = re.sub(r"(?<=\d)\s*pi", "*pi", expr)
    expr = re.sub(r"pi\s*(?=\d)", "pi*", expr)
    expr = re.sub(r"(?<=\d)\s*sqrt", "*sqrt", expr)

    value = eval(expr, {"__builtins__": {}}, {"pi": math.pi, "sqrt": math.sqrt})
    if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise ValueError("Not a finite number")
    return float(value)


def _parse_single_number(text: str) -> float:
    candidate = (text or "").strip()
    if not candidate:
        raise ValueError("Empty value")

    if "=" in candidate and candidate.count("=") == 1:
        candidate = candidate.split("=", maxsplit=1)[1].strip()

    try:
        return _to_float(candidate)
    except ValueError:
        pass

    try:
        return _safe_eval_number(candidate)
    except ValueError:
        pass

    extracted = _extract_numbers(candidate)
    if len(extracted) == 1:
        return extracted[0]

    raise ValueError("Could not parse one number")


def _extract_numbers(text: str) -> List[float]:
    matches = NUM_RE.findall(text or "")
    return [_to_float(m) for m in matches]


def _parse_number_list(text: str) -> List[float]:
    if not text or not text.strip():
        return []

    # Robust parsing af fx "m=0, b=6" eller "A: 4 ; T: 6.283".
    extracted = _extract_numbers(text)
    if extracted:
        return extracted

    parts = [p for p in NUM_SPLIT_RE.split(text.strip()) if p]
    return [_to_float(p) for p in parts]


def _parse_set_values(text: str, expected_count: int) -> List[float]:
    if expected_count > 1 and ("," in text or ";" in text):
        parts = [part.strip() for part in re.split(r"[;,]", text) if part.strip()]
        if len(parts) >= expected_count:
            return [_parse_single_number(part) for part in parts]
    return _parse_number_list(text)


def _norm_text(value: str) -> str:
    return value.lower().replace(" ", "").replace("*", "")


def _is_close(a: float, b: float, tol: float) -> bool:
    return math.isclose(a, b, abs_tol=tol, rel_tol=0.0)


def _evaluate_sequence(answer_spec: Dict[str, Any], raw_input: str) -> Dict[str, Any]:
    expected_values = [float(x) for x in answer_spec["values"]]
    tol = float(answer_spec.get("tolerance", 0.01))
    labels = answer_spec.get("labels", [f"værdi {i + 1}" for i in range(len(expected_values))])
    per_part: List[bool] = [False for _ in expected_values]

    if "|" in raw_input:
        raw_parts = raw_input.split("|")
        while len(raw_parts) < len(expected_values):
            raw_parts.append("")
        for idx in range(len(expected_values)):
            part = raw_parts[idx].strip()
            if not part:
                per_part[idx] = False
                continue
            try:
                value = _parse_single_number(part)
            except ValueError:
                per_part[idx] = False
                continue
            per_part[idx] = _is_close(value, expected_values[idx], tol)
    else:
        try:
            values = _parse_number_list(raw_input)
        except ValueError:
            return {
                "is_correct": False,
                "score_ratio": 0.0,
                "message": "Svarformat: skriv to tal (evt. med labels som m= og b=).",
            }

        if len(values) == 0:
            return {
                "is_correct": False,
                "score_ratio": 0.0,
                "message": "Intet svar fundet endnu.",
            }

        if len(values) > len(expected_values):
            values = values[: len(expected_values)]

        for idx, expected in enumerate(expected_values):
            if idx < len(values):
                per_part[idx] = _is_close(values[idx], expected, tol)
            else:
                per_part[idx] = False

    correct_count = sum(1 for ok in per_part if ok)
    score_ratio = correct_count / len(expected_values)
    is_correct = correct_count == len(expected_values)

    if is_correct:
        message = "Korrekt."
    elif correct_count == 1:
        correct_label = labels[per_part.index(True)]
        message = f"Delvist korrekt: {correct_label} er rigtig, men resten mangler/er forkert."
    elif correct_count > 1:
        message = f"Delvist korrekt: {correct_count} af {len(expected_values)} værdier er rigtige."
    else:
        message = "Ikke korrekt endnu. Tjek værdierne igen."

    return {"is_correct": is_correct, "score_ratio": score_ratio, "message": message}


def evaluate_answer_detailed(answer_spec: Dict[str, Any], raw_input: str) -> Dict[str, Any]:
    answer_type = answer_spec.get("type")

    if answer_type == "number":
        try:
            value = _parse_single_number(raw_input)
        except ValueError:
            return {
                "is_correct": False,
                "score_ratio": 0.0,
                "message": "Svarformat: skriv et tal.",
            }
        expected = float(answer_spec["value"])
        tol = float(answer_spec.get("tolerance", 0.01))
        if _is_close(value, expected, tol):
            return {"is_correct": True, "score_ratio": 1.0, "message": "Korrekt."}
        return {
            "is_correct": False,
            "score_ratio": 0.0,
            "message": f"Ikke helt. Svaret er tæt på {expected:.3f}.",
        }

    if answer_type == "pair":
        return _evaluate_sequence(answer_spec, raw_input)

    if answer_type == "tuple":
        return _evaluate_sequence(answer_spec, raw_input)

    if answer_type == "set":
        try:
            expected = [float(x) for x in answer_spec["values"]]
            values = _parse_set_values(raw_input, len(expected))
        except ValueError:
            return {
                "is_correct": False,
                "score_ratio": 0.0,
                "message": "Svarformat: skriv tal adskilt af komma.",
            }
        tol = float(answer_spec.get("tolerance", 0.01))

        if not expected:
            return {"is_correct": True, "score_ratio": 1.0, "message": "Korrekt."}

        matched = 0
        remaining = expected.copy()
        for value in values:
            for idx, exp in enumerate(remaining):
                if _is_close(value, exp, tol):
                    matched += 1
                    remaining.pop(idx)
                    break

        score_ratio = min(1.0, matched / len(expected))
        is_correct = score_ratio == 1.0 and len(values) == len(expected)

        if is_correct:
            return {"is_correct": True, "score_ratio": 1.0, "message": "Korrekt."}
        if matched > 0:
            return {
                "is_correct": False,
                "score_ratio": score_ratio,
                "message": "Delvist korrekt. Du har fundet nogle af løsningerne.",
            }
        return {
            "is_correct": False,
            "score_ratio": 0.0,
            "message": "Ikke helt. Tjek alle løsninger igen.",
        }

    if answer_type == "choice":
        guess = raw_input.strip().upper()
        correct = str(answer_spec.get("correct", "")).upper()
        if guess == correct:
            return {"is_correct": True, "score_ratio": 1.0, "message": "Korrekt valg."}
        return {
            "is_correct": False,
            "score_ratio": 0.0,
            "message": "Forkert valg. Prøv en anden mulighed.",
        }

    if answer_type == "text":
        expected = _norm_text(str(answer_spec.get("value", "")))
        guess = _norm_text(raw_input)
        if guess == expected:
            return {"is_correct": True, "score_ratio": 1.0, "message": "Korrekt."}
        return {
            "is_correct": False,
            "score_ratio": 0.0,
            "message": "Ikke korrekt endnu.",
        }

    return {
        "is_correct": False,
        "score_ratio": 0.0,
        "message": "Ukendt svarformat.",
    }


def evaluate_answer(answer_spec: Dict[str, Any], raw_input: str) -> Tuple[bool, str]:
    result = evaluate_answer_detailed(answer_spec, raw_input)
    return bool(result["is_correct"]), str(result["message"])


def expected_as_text(answer_spec: Dict[str, Any]) -> str:
    answer_type = answer_spec.get("type")

    if answer_type == "number":
        return f"{float(answer_spec['value']):.4f}"

    if answer_type == "pair":
        values = [float(x) for x in answer_spec["values"]]
        return ", ".join(f"{v:.4f}" for v in values)

    if answer_type == "tuple":
        values = [float(x) for x in answer_spec["values"]]
        return ", ".join(f"{v:.4f}" for v in values)

    if answer_type == "set":
        values = [float(x) for x in answer_spec["values"]]
        return "{" + ", ".join(f"{v:.4f}" for v in values) + "}"

    if answer_type == "choice":
        return str(answer_spec.get("correct", ""))

    if answer_type == "text":
        return str(answer_spec.get("value", ""))

    return "(ukendt)"
