from __future__ import annotations

import time
from typing import Dict

import streamlit as st

from matgame.db import (
    DEFAULT_DB_PATH,
    DEFAULT_TASK_COUNT,
    connect,
    ensure_seeded,
    fetch_random_task,
    get_recent_attempts,
    get_topic_mastery,
    get_topics,
    get_user_aggregate,
    get_user_stats,
    init_schema,
    record_attempt,
    upsert_user,
)
from matgame.evaluator import evaluate_answer, evaluate_answer_detailed, expected_as_text
from matgame.grading import estimate_grade, level_from_xp, xp_for_next_level


HINT_COSTS = [0, 2, 3]
DEFAULT_GRADE_PROFILE = "Typisk stx MA A (2021-2024)"
DIFFICULTY_OPTIONS = {
    "Alle niveauer": None,
    "Basis": 2,
    "Udfordring": 3,
}
GAME_MODES = ["Træning", "Sprint", "Bossrunde"]


@st.cache_resource
def get_connection():
    conn = connect(DEFAULT_DB_PATH)
    init_schema(conn)
    ensure_seeded(conn, min_tasks=DEFAULT_TASK_COUNT)
    return conn


def _reset_task_state(new_task: Dict) -> None:
    st.session_state.current_task = new_task
    st.session_state.hints_shown = 0
    st.session_state.hint_penalty = 0
    st.session_state.task_done = False
    st.session_state.task_feedback = ""
    st.session_state.task_success = False
    st.session_state.task_partial = False
    st.session_state.step_feedback = {}
    st.session_state.task_started_at = time.time()


def _hint_penalty_for(count: int) -> int:
    if count <= 0:
        return 0
    penalty = 0
    for i in range(count):
        penalty += HINT_COSTS[min(i, len(HINT_COSTS) - 1)]
    return penalty


def _load_new_task(
    conn,
    user_name: str,
    topic: str,
    unseen_only: bool,
    difficulty: int | None,
) -> None:
    task = fetch_random_task(
        conn,
        user_name=user_name,
        topic=topic,
        difficulty=difficulty,
        unseen_only=unseen_only,
    )
    _reset_task_state(task)


def _badge_text(stats: Dict, grade: str) -> str:
    solved = int(stats["solved_count"])
    streak = int(stats["best_streak"])

    if solved >= 200:
        return "Mester: 200+ løste opgaver"
    if grade in {"10", "12"} and solved >= 20:
        return "Eksamen-klar"
    if streak >= 10:
        return "Streak-runner"
    if solved >= 50:
        return "Stabil træning"
    if solved >= 10:
        return "God start"
    return "Nybegynder"


def _inject_style() -> None:
    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.4rem; }
        div[data-testid="stMetric"] {
            border: 1px solid rgba(49, 51, 63, 0.16);
            border-radius: 8px;
            padding: 0.65rem 0.8rem;
            background: rgba(250, 250, 250, 0.65);
        }
        div[data-testid="stExpander"] { border-radius: 8px; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _mission_text(mastery: list[Dict], stats: Dict) -> str:
    attempted = [row for row in mastery if int(row["attempts"]) > 0]
    if not attempted:
        return "Dagens mission: Løs 3 opgaver uden hint for at åbne din første streak."

    weakest = min(attempted, key=lambda row: (float(row["pct"]), -int(row["attempts"])))
    if int(stats["streak"]) >= 3:
        return f"Dagens mission: Hold streaken i live, og tag en udfordringsopgave i {weakest['topic']}."
    return f"Dagens mission: Vind et point tilbage i {weakest['topic']}."


def _difficulty_label(value: int) -> str:
    return "Basis" if int(value) <= 2 else "Udfordring"


def main() -> None:
    st.set_page_config(page_title="Mat A Quest", layout="wide")
    _inject_style()
    st.title("Mat A Quest")
    st.caption("Eksamenslignende delprøve-1-træning med rene opgaver, hints og progression")

    conn = get_connection()

    with st.sidebar:
        st.header("Elevprofil")
        user_name = st.text_input("Navn", value=st.session_state.get("user_name", "Elev"))
        user_name = user_name.strip() or "Elev"
        st.session_state.user_name = user_name
        upsert_user(conn, user_name)

        topic_options = ["Alle emner"] + get_topics(conn)
        topic = st.selectbox("Emnefilter", options=topic_options)
        difficulty_name = st.selectbox("Sværhedsgrad", options=list(DIFFICULTY_OPTIONS.keys()))
        difficulty = DIFFICULTY_OPTIONS[difficulty_name]
        game_mode = st.radio("Spiltype", GAME_MODES, horizontal=False)
        unseen_only = st.checkbox("Foretræk nye opgaver", value=True)
        st.caption(
            "Sprint giver bonus for hurtige korrekte svar uden hint. "
            "Bossrunde låser hints og giver ekstra XP."
        )

    user_stats = get_user_stats(conn, user_name)
    aggregate = get_user_aggregate(conn, user_name)
    mastery = get_topic_mastery(conn, user_name)

    est = estimate_grade(
        earned_points=aggregate["earned"],
        max_points=aggregate["max_points"],
        profile_name=DEFAULT_GRADE_PROFILE,
    )

    level = level_from_xp(int(user_stats["xp"]))
    level_start_xp = xp_for_next_level(level - 1) if level > 1 else 0
    level_end_xp = xp_for_next_level(level)
    level_progress = (int(user_stats["xp"]) - level_start_xp) / (level_end_xp - level_start_xp)

    stats_cols = st.columns(6)
    stats_cols[0].metric("Level", level)
    stats_cols[1].metric("XP", int(user_stats["xp"]))
    stats_cols[2].metric("Streak", int(user_stats["streak"]))
    stats_cols[3].metric("Løste", int(user_stats["solved_count"]))
    stats_cols[4].metric("Karakter", est["grade"])
    stats_cols[5].metric("Point / 250", est["points_250"])

    st.progress(min(1.0, max(0.0, level_progress)), text=f"XP mod level {level + 1}")
    st.progress(
        min(1.0, int(user_stats["streak"]) / 10),
        text=f"Streak-meter: {int(user_stats['streak'])}/10",
    )

    badge = _badge_text(user_stats, str(est["grade"]))
    st.info(
        f"Badge: {badge} | {_mission_text(mastery, user_stats)} | "
        f"Samlet score: {aggregate['earned']:.1f}/{aggregate['max_points']:.1f} point "
        f"({est['pct']:.1f}%)"
    )

    need_task = "current_task" not in st.session_state
    topic_changed = st.session_state.get("current_topic") != topic
    unseen_changed = st.session_state.get("current_unseen") != unseen_only
    difficulty_changed = st.session_state.get("current_difficulty") != difficulty
    mode_changed = st.session_state.get("current_game_mode") != game_mode

    if need_task or topic_changed or unseen_changed or difficulty_changed or mode_changed:
        _load_new_task(conn, user_name, topic, unseen_only, difficulty)

    st.session_state.current_topic = topic
    st.session_state.current_unseen = unseen_only
    st.session_state.current_difficulty = difficulty
    st.session_state.current_game_mode = game_mode

    current_task = st.session_state.current_task

    button_cols = st.columns(2)
    if button_cols[0].button("Ny opgave", use_container_width=True):
        _load_new_task(conn, user_name, topic, unseen_only, difficulty)
        st.rerun()

    hint_disabled = game_mode == "Bossrunde"
    if button_cols[1].button("Vis hint", use_container_width=True, disabled=hint_disabled):
        if st.session_state.hints_shown < len(current_task["hints"]):
            st.session_state.hints_shown += 1
            st.session_state.hint_penalty = _hint_penalty_for(st.session_state.hints_shown)
            st.rerun()

    max_points = int(current_task["points"])
    current_penalty = int(st.session_state.hint_penalty)
    achievable = max(0, max_points - current_penalty)

    st.markdown(
        f"**Aktuel opgave:** `{current_task['id']}` | Emne: **{current_task['topic']}** | "
        f"Niveau: **{_difficulty_label(current_task['difficulty'])}** | "
        f"Spiltype: **{game_mode}** | Mulige point nu: **{achievable}/{max_points}**"
    )

    elapsed = int(time.time() - float(st.session_state.get("task_started_at", time.time())))
    if game_mode == "Sprint" and not st.session_state.get("task_done"):
        st.caption(f"Sprint-tid: {elapsed} sekunder. Bonus ved korrekt svar uden hint inden 90 sekunder.")
    if game_mode == "Bossrunde":
        st.caption("Bossrunde: ingen hints, men ekstra XP ved korrekt svar.")

    st.markdown("### Opgavetekst")
    with st.container(border=True):
        st.markdown(current_task["prompt"])

    if st.session_state.hints_shown > 0:
        st.markdown("### Hint")
        for i in range(st.session_state.hints_shown):
            cost = HINT_COSTS[min(i, len(HINT_COSTS) - 1)]
            tag = "gratis" if cost == 0 else f"-{cost} point"
            st.write(f"Hint {i + 1} ({tag}): {current_task['hints'][i]}")

    with st.expander("Mellemregnings-tjek (valgfrit)", expanded=False):
        for idx, step in enumerate(current_task["step_checks"]):
            key_in = f"step_input_{current_task['id']}_{idx}"
            key_btn = f"step_btn_{current_task['id']}_{idx}"

            step_cols = st.columns([4, 1])
            user_step = step_cols[0].text_input(step["prompt"], key=key_in)
            if step_cols[1].button("Tjek", key=key_btn):
                ok, msg = evaluate_answer(step["answer"], user_step)
                st.session_state.step_feedback[idx] = (ok, msg)

            feedback = st.session_state.step_feedback.get(idx)
            if feedback:
                if feedback[0]:
                    st.success(feedback[1])
                else:
                    st.warning(feedback[1])

    st.markdown("### Aflever svar")
    answer_spec = current_task["answer"]
    answer_type = answer_spec.get("type")

    response_value = ""
    if answer_type == "choice":
        options = answer_spec.get("options", [])
        labels = [f"{opt['id']}: {opt['text']}" for opt in options]
        selected = st.radio("Vælg svar", labels, key=f"answer_{current_task['id']}")
        response_value = selected.split(":", maxsplit=1)[0].strip()
    elif answer_type in {"pair", "tuple"}:
        value_labels = answer_spec.get("labels", ["første", "anden"])
        input_cols = st.columns(len(value_labels))
        values = []
        for idx, label in enumerate(value_labels):
            values.append(
                input_cols[idx].text_input(
                    f"{label}",
                    key=f"answer_{current_task['id']}_{answer_type}_{idx}",
                    placeholder="Skriv tal",
                )
            )
        response_value = "|".join(values)
    else:
        response_value = st.text_input(
            "Svar", key=f"answer_{current_task['id']}", placeholder="Skriv dit svar her"
        )

    submit_disabled = bool(st.session_state.task_done)
    if st.button("Aflever", type="primary", disabled=submit_disabled):
        eval_result = evaluate_answer_detailed(answer_spec, response_value)
        is_correct = bool(eval_result["is_correct"])
        score_ratio = float(eval_result["score_ratio"])
        feedback = str(eval_result["message"])
        elapsed_float = time.time() - float(st.session_state.get("task_started_at", time.time()))

        earned_points = round(float(achievable) * score_ratio, 1)
        no_hint_bonus = 3 if (is_correct and st.session_state.hints_shown == 0) else 0
        sprint_bonus = (
            5
            if game_mode == "Sprint"
            and is_correct
            and st.session_state.hints_shown == 0
            and elapsed_float <= 90
            else 0
        )
        boss_bonus = 8 if (game_mode == "Bossrunde" and is_correct) else 0
        xp_gain = int(earned_points * 4 + no_hint_bonus + sprint_bonus + boss_bonus)

        record_attempt(
            conn=conn,
            user_name=user_name,
            task_id=current_task["id"],
            is_correct=is_correct,
            earned_points=earned_points,
            max_points=max_points,
            hints_used=int(st.session_state.hints_shown),
            response_text=response_value,
            xp_gain=xp_gain,
        )

        st.session_state.task_done = True
        st.session_state.task_success = is_correct
        st.session_state.task_partial = (not is_correct) and earned_points > 0

        if is_correct:
            st.session_state.celebrate = True
            st.session_state.task_feedback = (
                f"Korrekt! Du fik {earned_points:.1f}/{max_points} point og +{xp_gain} XP."
            )
        elif earned_points > 0:
            expected_txt = expected_as_text(answer_spec)
            st.session_state.task_feedback = (
                f"{feedback} Du fik {earned_points:.1f}/{max_points} point og +{xp_gain} XP. "
                f"Facitformat: {expected_txt}."
            )
        else:
            expected_txt = expected_as_text(answer_spec)
            st.session_state.task_feedback = (
                f"{feedback} Rigtigt svarformat/facit: {expected_txt}. "
                f"Denne opgave giver 0/{max_points} point i denne aflevering."
            )

        st.rerun()

    if st.session_state.get("task_done"):
        if st.session_state.pop("celebrate", False):
            st.balloons()

        if st.session_state.get("task_success"):
            st.success(st.session_state.get("task_feedback", ""))
        elif st.session_state.get("task_partial"):
            st.warning(st.session_state.get("task_feedback", ""))
        else:
            st.error(st.session_state.get("task_feedback", ""))

        with st.expander("Løsningsforslag"):
            for i, line in enumerate(current_task["solution"], start=1):
                st.write(f"{i}. {line}")

        if st.button("Næste opgave", key=f"next_{current_task['id']}"):
            _load_new_task(conn, user_name, topic, unseen_only, difficulty)
            st.rerun()

    with st.expander("Emneoversigt", expanded=False):
        if not mastery:
            st.caption("Ingen emnedata endnu.")
        else:
            for row in mastery:
                attempts = int(row["attempts"])
                label = f"{row['topic']} | {attempts} forsøg | {row['pct']:.0f}%"
                st.progress(min(1.0, float(row["pct"]) / 100), text=label)

    st.markdown("### Seneste forsøg")
    recent = get_recent_attempts(conn, user_name, limit=8)
    if not recent:
        st.caption("Ingen forsøg endnu.")
    else:
        for item in recent:
            if item["is_correct"]:
                status = "OK"
            elif float(item["earned_points"]) > 0:
                status = "Delvis"
            else:
                status = "Fejl"
            st.write(
                f"{item['ts'][:19]} | {item['task_id']} | {item['topic']} | {status} | "
                f"{item['earned_points']:.1f}/{item['max_points']:.1f} point | hints: {item['hints_used']}"
            )

    st.markdown("---")
    st.caption(
        "Note: Karakter-estimatet er vejledende. Officielle grænser kan variere mellem konkrete sæt og censorsamarbejde."
    )


if __name__ == "__main__":
    main()
