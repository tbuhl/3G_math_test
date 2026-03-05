from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class GradeStep:
    grade: str
    min_points_250: int


GRADE_PROFILES: Dict[str, List[GradeStep]] = {
    "Typisk stx MA A (2021-2024)": [
        GradeStep("-3", 0),
        GradeStep("00", 15),
        GradeStep("02", 82),
        GradeStep("4", 100),
        GradeStep("7", 140),
        GradeStep("10", 190),
        GradeStep("12", 225),
    ],
    "Lidt lettere sæt (maj 2025)": [
        GradeStep("-3", 0),
        GradeStep("00", 15),
        GradeStep("02", 65),
        GradeStep("4", 85),
        GradeStep("7", 125),
        GradeStep("10", 175),
        GradeStep("12", 210),
    ],
    "Lidt sværere sæt (dec 2025)": [
        GradeStep("-3", 0),
        GradeStep("00", 15),
        GradeStep("02", 64),
        GradeStep("4", 90),
        GradeStep("7", 130),
        GradeStep("10", 180),
        GradeStep("12", 210),
    ],
}


def normalized_points_250(earned_points: float, max_points: float) -> int:
    if max_points <= 0:
        return 0
    value = round((earned_points / max_points) * 250)
    return max(0, min(250, int(value)))


def grade_from_points_250(points_250: int, profile_name: str) -> str:
    steps = GRADE_PROFILES.get(profile_name)
    if not steps:
        raise ValueError(f"Ukendt profil: {profile_name}")

    current = steps[0].grade
    for step in steps:
        if points_250 >= step.min_points_250:
            current = step.grade
        else:
            break
    return current


def estimate_grade(
    earned_points: float, max_points: float, profile_name: str
) -> Dict[str, float | int | str]:
    points_250 = normalized_points_250(earned_points, max_points)
    grade = grade_from_points_250(points_250, profile_name)
    pct = 0.0 if max_points <= 0 else (earned_points / max_points) * 100

    return {
        "grade": grade,
        "points_250": points_250,
        "pct": pct,
    }


def level_from_xp(xp: int) -> int:
    return max(1, (xp // 120) + 1)


def xp_for_next_level(level: int) -> int:
    return level * 120
