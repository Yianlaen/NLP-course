"""Streamlit reader and exercise desk for Linear Algebra Done Right."""

import asyncio
import os
import re

import httpx
import streamlit as st
from agent_framework.exceptions import AgentFrameworkException
from ladr.animation import player_url
from ladr.book import CACHE, Book
from ladr.companion import PROFILE, Conflict, Store, study
from ladr.harness import VERDICTS, transient
from ladr.roles import Team
from openai import OpenAIError

LEVELS = {"auto": "Auto", "easy": "Easy", "medium": "Medium", "hard": "Hard"}
KINDS = {"explain": "Explanation", "submit": "Submission", "hint": "Hint", "reveal": "Solution", "variant": "Variant"}

st.set_page_config(page_title="LADRC", layout="wide")


@st.cache_resource
def resources():
    return Book(), Store(CACHE / "memory.sqlite3")


book, db = resources()
state = db.get()
entries = state["entries"]
s = st.session_state


def go(page, exercise="", variant=0):
    if exercise:
        page = book.ex[exercise]["page"]
    else:
        s.read_page = page
    s.update(page=page, chapter=book.section(page)["id"], exercise=exercise,
             variant=variant, mode="Practice" if exercise else "Read")


def switch_mode():
    if s.mode == "Read":
        go(s.read_page)
    else:
        items = book.section(s.page)["items"]
        go(s.page, next((e for e in items if book.ex[e]["page"] == s.page), items[0]))


def save(clear=False):
    try:
        db.put({"rev": state["rev"]} if clear else state)
    except Conflict:
        st.warning("This history changed in another tab. Refresh the page.")
        st.stop()


async def respond(action, text, level, notify):
    team = Team()
    try:
        return await study(book, team, state, action, s.page, exercise, s.variant, text, level, notify)
    finally:
        await team.close()


def show_steps(area, steps):
    area.caption("  \n".join(f"· {step}" for step in steps))


def math_text(text):
    # Streamlit needs display-math delimiters on separate lines.
    text = re.sub(r"\\\((.+?)\\\)", lambda m: f"${m[1].strip()}$", text, flags=re.S)
    text = re.sub(r"\\\[(.+?)\\\]", r"$$\1$$", text, flags=re.S)
    return re.sub(r"\$\$(.+?)\$\$", lambda m: f"\n\n$$\n{m[1].strip()}\n$$\n\n", text, flags=re.S)


def feedback(row):
    st.chat_message("user").markdown(math_text(row["student"] or KINDS[row["kind"]]))
    with st.chat_message("assistant"):
        show_steps(st, row.get("steps") or [" → ".join(row["trace"])])
        label = VERDICTS.get(row["verdict"], KINDS[row["kind"]])
        route = row.get("route", {})
        if route.get("action") in ("check", "explain"):
            label = "Step check" if route["action"] == "check" else "Explanation"
        st.markdown(f'**{label}** ' + math_text(row["feedback"]))
        if row["example"]:
            st.info("**Example** " + math_text(row["example"]))
        if row.get("animation_js"):
            st.iframe(player_url(row["animation_js"]), height=282, alt="Animated example with playback controls")
        if row["follow_up"]:
            st.markdown("**Try it** " + math_text(row["follow_up"]))
        if "drill" in row:
            drill = row["drill"]
            st.markdown(math_text(drill["question"]))
            st.button("Try the warm-up", key=f'drill-{row["turn"]}', on_click=go,
                      args=(s.page, exercise, drill["variant"]))


if "page" not in s:
    s.read_page = next((r["page"] for r in reversed(entries) if not r["exercise"]), 1)
    if entries:
        last = entries[-1]
        go(last["page"], last["exercise"], last["variant"])
    else:
        go(1)

with st.container(horizontal=True, vertical_alignment="center"):
    st.subheader("LADRC · Linear Algebra Done Right Companion", anchor=False)
    with st.popover("History"):
        if not entries:
            st.caption("No activity yet.")
        for row in reversed(entries):
            title = row["exercise"] or f'p. {row["page"]}'
            preview = (row["student"] or row["feedback"])[:32]
            st.button(f'{title} · {KINDS[row["kind"]]} {preview}', key=f'turn-{row["turn"]}',
                      on_click=go, args=(row["page"], row["exercise"], row["variant"]))
        if st.checkbox("Delete my history and profile") and st.button("Clear"):
            save(clear=True)
            s.clear()
            st.rerun()
    with st.popover("Profile"):
        profile = state["profile"]
        st.caption("LADRC saves the background, goals and teaching preferences you share in chat.")
        for field, title in PROFILE.items():
            if profile.get(field):
                st.write(f"**{title}**")
                for i, note in enumerate(profile[field]):
                    with st.container(horizontal=True, vertical_alignment="center"):
                        st.text(note)
                        if st.button("Remove", key=f"forget-{field}-{i}", type="tertiary"):
                            profile[field].remove(note)
                            save()
                            st.rerun()
        for section, progress in state["progress"].items():
            st.write(f'{section} · Correct without help on the first try {progress["correct"]}/{progress["first"]}'
                     f' · Suggested level · {LEVELS[progress["level"]]}')
            for note in progress["observations"]:
                st.caption(note)

left, right = st.columns(2, gap="large")
with left:
    chapters = {c["id"]: c for c in book.sections}
    toc, pages = st.columns([2, 1])
    toc.selectbox("Contents", list(chapters), key="chapter", label_visibility="collapsed",
                  format_func=lambda k: k + "  " + chapters[k]["title"],
                  on_change=lambda: go(chapters[s.chapter]["start"]))
    pages.number_input("Page", 1, len(book.pages), key="page", label_visibility="collapsed",
                       on_change=lambda: go(s.page))

with right:
    parent = None
    with st.container(horizontal=True, vertical_alignment="center"):
        st.segmented_control("Mode", ["Read", "Practice"], key="mode", required=True,
                             on_change=switch_mode, label_visibility="collapsed")
        exercise = ""
        if s.mode == "Practice":
            exercise = st.selectbox("Select an exercise", chapters[s.chapter]["items"], key="exercise",
                                    format_func=lambda e: "Exercise " + e, label_visibility="collapsed",
                                    on_change=lambda: go(s.page, s.exercise))
        if s.variant:
            quiz = state.get("keys", {}).get(f"{exercise}/{s.variant}")
            if not quiz:
                s.variant = 0
                st.rerun()
            parent = quiz.get("parent")
            st.button("Back to previous exercise" if parent is not None else "Back to original", on_click=go,
                      args=(s.page, exercise, parent or 0))

with left:
    bottom = bool(exercise) and book.ex[exercise]["top"] > 318
    with st.container(height=560, autoscroll=bottom):
        st.image(book.image(s.page, exercise), width="stretch")
    st.caption(f"Page {s.page} · 4th ed. © 2024 Sheldon Axler · CC BY-NC 4.0 · Exercise highlighting added")

with right:
    rows = [r for r in entries if (r["page"], r["exercise"], r["variant"]) ==
            (s.page, exercise, s.variant)]
    chat = st.container(height=380, autoscroll=True)
    with chat:
        intro = st.empty()
        if parent is not None:
            st.info("**Warm-up** " + math_text(quiz["question"]))
        elif not rows:
            intro.write("Write your proof or tell me where you got stuck." if exercise else "Choose a page and ask a question. I’ll explain the idea with a worked example.")
        for row in rows:
            feedback(row)

    enabled = bool(os.getenv("OPENAI_API_KEY"))
    if not enabled:
        st.warning("Set OPENAI_API_KEY to ask questions. You can still browse the book and history.")
    actions = {"submit": "Submit", "hint": "Hint", "reveal": "Solution"} if exercise else {"explain": "Explain with an example"}
    if exercise and parent is None:
        actions["variant"] = "New variant"
    action, level = None, "auto"
    with st.form("response", border=False):
        text = st.text_area("Question or answer", key=f"draft-{s.page}-{exercise}-{s.variant}-{len(rows)}",
                            placeholder=("Type a proof or ask a question." if exercise else "Ask about this page.") + " Use $...$ for math.",
                            label_visibility="collapsed", max_chars=1800).strip()
        with st.container(horizontal=True):
            for name, label in actions.items():
                style = "primary" if name in ("explain", "submit") else "secondary"
                if st.form_submit_button(label, type=style, disabled=not enabled):
                    action = name
            if "variant" in actions:
                level = st.selectbox("Difficulty", list(LEVELS), format_func=LEVELS.get,
                                     label_visibility="collapsed", width=130)
    if action in ("explain", "submit") and not text:
        st.warning("Enter a question or an answer first.")
    elif action:
        intro.empty()
        if action in ("reveal", "variant"):
            text = ""
        chat.chat_message("user").markdown(math_text(text or KINDS[action]))
        with chat.chat_message("assistant"):
            timeline, current = st.empty(), st.empty()

            def notify(steps, active):
                show_steps(timeline, steps)
                if active:
                    current.status(active)
                else:
                    current.empty()

            try:
                turn = asyncio.run(respond(action, text, level if action == "variant" else "auto", notify))
            except (AgentFrameworkException, OpenAIError, httpx.HTTPError, OSError, ValueError, RuntimeError) as err:
                if transient(err):
                    message = "Could not reconnect. Your input is still here. Try again."
                elif type(err) is ValueError:
                    message = str(err)
                else:
                    message = f"Request failed ({type(err).__name__}). Try again."
                current.error(message + " This turn was not saved.")
            else:
                entries.append(turn)
                save()
                s.variant = turn["variant"]
                st.rerun()
