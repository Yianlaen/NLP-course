"""Coordinate reading, free-form exercise turns and learner memory."""

import json
import sqlite3
from contextlib import closing

from .harness import Harness

LEVELS = ["easy", "medium", "hard"]
GRADES = {"correct", "partial", "incorrect"}
PROFILE = {"background": "Background", "goal": "Goals", "preference": "Teaching preferences"}


class Conflict(Exception):
    pass


class Store:
    """One local study record. The revision protects edits from other tabs."""
    def __init__(self, path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS memory (rev INTEGER, data TEXT)")
            db.execute("INSERT INTO memory SELECT 0, '{}' WHERE NOT EXISTS (SELECT 1 FROM memory)")

    def get(self):
        with closing(sqlite3.connect(self.path)) as db:
            rev, data = db.execute("SELECT rev, data FROM memory").fetchone()
        return dict(entries=[], progress={}, profile={}) | json.loads(data) | {"rev": rev}

    def put(self, state):
        data = state.copy()
        rev = data.pop("rev")
        with closing(sqlite3.connect(self.path)) as db, db:
            update = db.execute("UPDATE memory SET rev=rev+1, data=? WHERE rev=?",
                                (json.dumps(data, ensure_ascii=False), rev))
            if not update.rowcount:
                raise Conflict("History changed in another tab.")
        state["rev"] = rev + 1


def remember(profile, notes, text, harness):
    for note in notes:
        field, quote = note["category"], note["quote"].strip()
        if not quote or len(quote) > 90 or quote not in text:
            continue
        values = profile.setdefault(field, [])
        if quote in values:
            continue
        if note["replaces"] in values:
            values.remove(note["replaces"])
        values.append(quote)
        del values[:-5]
        harness.log("Profile · Updated " + PROFILE[field])


async def study(book, team, state, action, page, exercise="", variant=0, text="", level="auto", notify=None):
    """Build a single turn. Only the caller commits a completed turn to SQLite."""
    reading = action == "explain"
    ex = "" if reading else exercise
    source = book.context(page, ex)
    section = book.section(page)["id"]
    records = state["entries"]
    progress = state["progress"].setdefault(
        section, dict(first=0, correct=0, streak=0, level="medium", observations=[])
    )
    student = dict(state["profile"], observations=progress["observations"])
    keys = state.setdefault("keys", {})
    numbers = (int(k.split("/")[1]) for k in keys if k.startswith(ex + "/"))
    next_id = 1 + max(numbers, default=0)
    if action == "variant":
        variant = next_id
    tag = f"{ex}/{variant}"
    quiz = keys.get(tag)
    if variant and action != "variant" and not quiz:
        raise ValueError("Variant not found.")

    previous = [r for r in records if r["page"] == page and r["exercise"] == ex
                and r["variant"] == variant]
    history = [
        dict(student=r["student"][:300], tutor=r["feedback"][:180],
             example=r["example"][:160], prompt=r["follow_up"][:100])
        for r in previous[-3:]
    ]
    record = dict(
        turn=len(records)+1, page=page, section=section, exercise=ex, variant=variant,
        student=text, kind=action, trace=[], verdict="", feedback="",
        follow_up="", example="", related=[],
    )
    harness = Harness(team, record, book, notify)
    harness.log(f"LADR · p. {page}" + (f" · Exercise {ex}" if ex else ""))
    context = dict(profile=student, history=history, student=text)
    question = quiz["question"] if quiz else source["excerpt"]
    if action == "submit":
        action = await harness.route(question, context)

    context["chapter_contents"] = source["chapter_contents"]

    # Solve only when a key is needed. The Setter never sees this submission.
    if not reading:
        level = progress["level"] if level == "auto" else level
        if quiz and action in ("grade", "reveal"):
            harness.log("Loaded the reviewed solution")
        if not quiz and action in ("grade", "reveal", "variant"):
            mode = "variant" if variant else "original"
            quiz = await harness.checked("Setter", source, profile=student, mode=mode, level=level)
            if variant:
                question = quiz["question"]
            quiz.update(question=question, level=level)
            keys[tag] = quiz
        record.update(level=quiz["level"] if quiz else level, question=question)
        if quiz and "parent" in quiz:
            record["parent"] = quiz["parent"]
        source = dict(source, excerpt=question)

    if action in ("variant", "reveal"):
        record["feedback"] = question if action == "variant" else quiz["solution"]
        return record

    evidence = ""
    method = "coach"
    if action == "hint":
        record["verdict"] = "hint"
    elif action == "check":
        record["verdict"] = "question"
        evidence = await harness.ask("Reviewer", "Check the proposed step", {"question": question, "step": text})
    elif action == "explain":
        record["verdict"] = "" if reading else "question"
        method = "example"
    elif action == "grade":
        decision = await harness.ask("Grader", "Check the proof against the rubric", dict(context, quiz=quiz))
        record["verdict"] = decision["verdict"]
        evidence = decision["evidence"]
        if decision["verdict"] in GRADES and "parent" not in record:
            _score(record, previous, progress, decision)
            harness.log("Recorded the first attempt" if record["first"] else "Saved the revision and kept the first score")
            issues = state.setdefault("issues", {})
            if decision["verdict"] == "correct":
                issues.pop(tag, None)
            else:
                method = await harness.intervention(issues.setdefault(tag, []), decision, question)

    if method == "coach":
        payload = dict(context, question=question, verdict=record["verdict"], evidence=evidence)
        guidance = await harness.ask("Coach", "Give feedback and a follow-up question", payload)
        remember(state["profile"], guidance.pop("notes", []), text, harness)
        record.update(guidance)
        return record

    request = text if action == "explain" else dict(student=text, gap=evidence)
    lesson = await harness.checked("Tutor", source, profile=student, history=history,
                                   mode="explain" if reading else "remedy", request=request)
    drawing = lesson.pop("animation_js", "").strip()
    if drawing:
        record["animation_js"] = drawing
        harness.log("Animation · Ready")
    remember(state["profile"], lesson.pop("notes", []), text, harness)
    record.update(feedback=lesson["explanation"], example=lesson["example"],
                  follow_up=lesson["follow_up"])
    if method == "practice":
        drill = await harness.checked("Setter", source, mode="prerequisite", level="easy",
                                       profile=student, request=dict(gap=evidence, lesson=lesson))
        keys[f"{ex}/{next_id}"] = dict(drill, level="easy", parent=variant)
        record["drill"] = dict(variant=next_id, question=drill["question"])
    return record


def _score(record, previous, progress, decision):
    verdict = decision["verdict"]
    prior = any(r["verdict"] in GRADES for r in previous)
    assisted = any(
        r["kind"] in ("hint", "reveal") or r["verdict"] in ("question", "hint")
        for r in previous
    )
    record.update(first=not prior, assisted=assisted)
    if not prior:
        progress["first"] += 1
        independent = verdict == "correct" and not assisted
        progress["correct"] += int(independent)
        progress["streak"] = progress["streak"] + 1 if independent else 0
        shift = 1 if progress["streak"] >= 2 else (-1 if verdict == "incorrect" else 0)
        progress["level"] = LEVELS[max(0, min(2, LEVELS.index(record["level"]) + shift))]
        if shift > 0:
            progress["streak"] = 0
    note = decision["observation"].strip()[:140]
    if note:
        progress["observations"] = (progress["observations"] + [note])[-3:]
