"""Allowed handoffs for exercise turns. The Director never owns the counters or keys."""

import asyncio

import httpx
from agent_framework.exceptions import AgentFrameworkException
from openai import APIConnectionError, OpenAIError

from .roles import BOOK_ROLES

# Route, solve, grade, compare, teach, set a drill, including all allowed repairs.
MAX_CALLS = 15
ACTIONS = {"hint": "hint", "explain": "explanation", "check": "step check", "grade": "grade proof"}
DRAFTS = {"original": "reference solution", "variant": "variant", "prerequisite": "warm-up",
          "explain": "explanation and example", "remedy": "targeted example"}
VERDICTS = {"correct": "Correct", "partial": "Partial", "incorrect": "Incorrect",
            "hint": "Hint", "question": "Follow-up"}


def transient(error):
    # The agent framework wraps OpenAI errors, which may themselves wrap httpx errors.
    while error:
        if isinstance(error, (APIConnectionError, httpx.TransportError, ConnectionError, TimeoutError)):
            return True
        status = getattr(error, "status_code", None)
        if status:
            return status == 408 or 500 <= status < 600 or (
                status == 429 and getattr(error, "code", "") not in ("insufficient_quota", "billing_hard_limit_reached")
            )
        error = error.__cause__
    return False


class Harness:
    def __init__(self, team, record, book, notify=None):
        self.book = book
        self.team, self.record = team, record
        self.notify = notify
        record["steps"] = []

    def log(self, line="", active=""):
        if line:
            self.record["steps"].append(line)
        if self.notify:
            self.notify(self.record["steps"], active)

    async def lookup_ladr(self, query: str) -> str:
        """Search LADR by printed page ('page 18'), result ('1.34'), exercise ('exercise 1C.8') or short phrase."""
        hits = self.book.lookup(query)
        for page in hits:
            if page not in self.record["related"]:
                self.record["related"].append(page)
        pages = ", ".join(f"p. {p}" for p in hits) or "no match"
        role = self.record["trace"][-1]
        self.log(f"{role} · Textbook lookup · {pages}", f"{role} · Preparing reply")
        return "\n\n".join(f"LADR p. {p}\n{text}" for p, text in hits.items()) or "No match in LADR."

    async def ask(self, role, task, payload):
        trace = self.record["trace"]
        label = f"{role} · {task}"
        tools = [self.lookup_ladr] if role in BOOK_ROLES else None
        for attempt in range(3):
            if len(trace) >= MAX_CALLS:
                raise ValueError("Call limit reached. No score recorded.")
            trace.append(role)
            self.log(active=label)
            try:
                result = await self.team.ask(role, payload, tools=tools)
                break
            except (AgentFrameworkException, OpenAIError, httpx.HTTPError, ConnectionError, TimeoutError) as err:
                if not transient(err) or attempt == 2 or len(trace) >= MAX_CALLS:
                    self.log(label + " · Request failed")
                    raise
                delay = 2 ** attempt
                self.log(f"{label} · Connection lost. Retry {attempt+1}/2",
                         f"{role} · Reconnecting {attempt+1}/2 · in {delay}s")
                await asyncio.sleep(delay)

        # Only publish task outcomes. Drafts, answer keys and prompts stay private.
        if role == "Director" and payload["phase"] == "route":
            label += " → " + ACTIONS.get(result["action"], "unknown action")
        elif role == "Reviewer":
            label += " → " + ("pass" if result["valid"] else "revise")
        elif role == "Grader":
            label += " → " + VERDICTS[result["verdict"]]
        self.log(label + (" · Reconnected" if attempt else ""))
        return result

    async def checked(self, role, source, **task):
        subject = DRAFTS[task["mode"]]
        for _ in range(2):
            verb = "Revise " if "repair" in task else "Prepare "
            draft = await self.ask(role, verb + subject, dict(source=source, **task))
            # Let the reviewer see only what the student would read.
            if role == "Tutor":
                material = {k: draft[k] for k in ("explanation", "example", "follow_up")}
            else:
                question = source["excerpt"] if task["mode"] == "original" else draft["question"]
                material = {"question": question, "solution": draft["solution"]}
            review = await self.ask("Reviewer", "Review " + subject, material)
            if review["valid"]:
                return draft
            task["repair"] = review["reason"][:280]
        raise ValueError("Review failed. Rephrase the question or check the page number. No score recorded.")

    async def route(self, question, context):
        choice = await self.ask("Director", "Choose an action", dict(phase="route", question=question, **context))
        action = choice["action"]
        if action not in ACTIONS:
            raise ValueError("No valid action selected. Please try again.")
        self.record["route"] = {"action": action}
        return action

    async def intervention(self, issues, assessment, question):
        # Only confirmed mathematical errors from this exercise and variant are eligible.
        gap = assessment["evidence"][:200] or assessment["observation"][:140]
        count = 1
        if issues:
            choice = await self.ask(
                "Director", "Compare earlier mistakes",
                dict(
                    phase="compare",
                    question=question,
                    evidence=gap,
                    errors=[dict(id=i, evidence=r["gap"]) for i, r in enumerate(issues, 1)],
                ),
            )
            match = choice["related_error"]
            if choice["action"] == "compare" and 1 <= match <= len(issues):
                prior = issues.pop(match - 1)
                count = prior["count"] + 1
                self.record["route"]["matched_turn"] = prior["turn"]
        issues.append(dict(gap=gap, count=count, turn=self.record["turn"]))
        del issues[:-3]
        method = "coach" if count == 1 else "example" if count == 2 else "practice"
        self.record["route"].update(occurrence=count, method=method)
        strategy = {"coach": "hint", "example": "example", "practice": "example and warm-up"}[method]
        self.log(f"Mistake count · {count} → {strategy}")
        return method
