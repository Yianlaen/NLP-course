import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from openai import OpenAI

import meter
from collections import Counter

from curate import DATA, score, format_sample, quota
from generate import Example, Pair, candidate, line, plan, read_rows, run
from prepare import CALCULUS, linear_sections, probability_sections


class PipelineTest(unittest.TestCase):
    def setUp(self):
        html = r"""
        <main><section class="section" id="test"><h1>Test</h1>
        <article class="definition" id="d"><h3 class="heading"><span class="codenumber">1</span></h3>\(Ax=0\)</article>
        <div class="para" id="p">Example follows</div>
        <details class="example" id="e">A worked example</details>
        <article class="theorem" id="t"><h3 class="heading"><span class="codenumber">3</span></h3>Theorem</article>
        <details class="hiddenproof" id="proof">A proof</details>
        <article class="definition" id="bad">\int_0^1 f(x) dx</article>
        <article class="definition" id="fig"><img src="diagram.svg"/></article>
        </section></main>"""
        tex = r"""\section{Probability}
%\begin{onebox}{Comment} ignored \end{onebox}
\begin{onebox}{Conditional probability}
For P(B)>0, divide the probability of A and B together by the probability of B.
\end{onebox}
\begin{nexample}{What is the complement?}
Look at \Figure{unknown} for the missing percentages. This is incomplete without the figure.
\end{nexample}"""
        self.chunks = list(linear_sections(html, "test")) + list(probability_sections(tex, 3, "test.tex"))

    def test_boundaries(self):
        self.assertEqual([r["parts"] for r in self.chunks if r["subject"] == "linear_algebra"],
                         [["d", "p", "e"], ["t", "proof"]])
        self.assertIn(r"\(Ax=0\)", self.chunks[0]["text"])
        self.assertEqual(len(self.chunks), 3)
        self.assertTrue(self.chunks[-1]["source"].endswith("#L3-L5"))

    def test_balance(self):
        jobs = list(plan(self.chunks, 20, 42, "English", "preference"))
        for subject in {c["subject"] for c in self.chunks}:
            selected = [job for job in jobs if job["subject"] == subject]
            self.assertEqual(Counter(job["task"] for job in selected),
                             dict(concept=5, solution=5, quiz=4, feedback=3, dialogue=3))
            self.assertEqual(len({job["task"] for job in selected[:5]}), 5)

    def test_preference_history(self):
        job = list(plan(self.chunks, 5, 42, "English", "preference"))[-1]
        example = Pair(history=[{"student": "A", "tutor": "B"}], student="C",
                       answer="First reply", alternative="Second reply")
        row = candidate(job, example)
        self.assertEqual([m["content"] for m in row["prompt"]], ["A", "B", "C"])
        self.assertEqual(row["responses"], ["First reply", "Second reply"])
        self.assertNotIn("chosen", row)
        self.assertNotIn("messages", row)
        example.alternative = "first  reply"
        with self.assertRaises(ValueError):
            candidate(job, example)
        example.alternative = "different"
        example.student = '{"subject": "linear_algebra"}'
        with self.assertRaises(ValueError):
            candidate(job, example)

    def test_selection(self):
        self.assertEqual(sum(quota().values()), 1500)
        row = dict(kind="preference", prompt=[], responses=["first", "second"])
        review = dict(usable_prompt=True, winner=1,
                      scores=[dict(correct=True, score=6), dict(correct=True, score=9)])
        self.assertIsNotNone(score(review))
        self.assertEqual(format_sample(row, review)["chosen"], "second")
        for winner in (0, None):
            self.assertIsNone(score(dict(review, winner=winner)))
        review["scores"][1]["correct"] = False
        self.assertIsNone(score(review))

    def test_budget(self):
        with tempfile.TemporaryDirectory() as temp, patch("meter.CAP", meter.RESERVE):
            first = {"amount": meter.RESERVE, "event": "reserve"}
            meter.record(Path(temp), first)
            with self.assertRaises(RuntimeError):
                meter.record(Path(temp), first)

    @unittest.skipUnless((DATA / "selection.json").exists(), "No exported dataset yet")
    def test_export(self):
        meta = list(read_rows(DATA / "metadata.jsonl"))
        self.assertEqual(len({r["id"] for r in meta}), 1500)
        self.assertEqual(Counter((r["kind"], r["subject"], r["task"]) for r in meta), quota())
        questions = set()
        for kind, expected in (("sft", 1000), ("preference", 500)):
            samples = list(read_rows(DATA / f"{kind}.jsonl"))
            self.assertEqual(len(samples), expected)
            for i, (sample, info) in enumerate(zip(samples, (m for m in meta if m["kind"] == kind),
                                                    strict=True), 1):
                self.assertEqual(info["line"], i)
                self.assertFalse(CALCULUS.search(str(sample)))
                self.assertTrue(all(rating["correct"] for rating in info["scores"]))
                if kind == "sft":
                    self.assertEqual(set(sample), {"messages"})
                    prompt, replies = sample["messages"][:-1], [sample["messages"][-1]]
                else:
                    self.assertEqual(set(sample), {"prompt", "chosen", "rejected"})
                    self.assertNotEqual(sample["chosen"], sample["rejected"])
                    prompt = sample["prompt"]
                    replies = [dict(role="assistant", content=sample[k]) for k in ("chosen", "rejected")]
                self.assertEqual(len(prompt) > 1, info["task"] == "dialogue")
                self.assertEqual(len(prompt) % 2, 1)
                self.assertNotIn(line(prompt), questions)
                questions.add(line(prompt))
                for turn in prompt + replies:
                    self.assertTrue(turn["content"].strip())
                self.assertTrue(all(t["role"] == ("assistant" if j % 2 else "user")
                                    for j, t in enumerate(prompt)))
                self.assertTrue(all(t["role"] == "assistant" for t in replies))

    def test_offline_api_and_resume(self):
        calls = []

        def reply(request):
            body = json.loads(request.content)
            calls.append(body)
            self.assertEqual(body["response_format"]["type"], "json_schema")
            content = Example(history=[], student="Question", answer="Answer").model_dump_json()
            return httpx.Response(200, json={
                "id": "test", "object": "chat.completion", "created": 1, "model": "mock",
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": content}}],
            })

        with tempfile.TemporaryDirectory() as temp, httpx.Client(transport=httpx.MockTransport(reply)) as http:
            path = Path(temp) / "preview.jsonl"
            path.write_text("".join(map(line, plan(self.chunks, 1, 42, "English", "sft"))))
            client = OpenAI(api_key="dummy", http_client=http, base_url="https://mock.invalid/v1")
            with patch("meter.client", return_value=client), patch("generate.WORK", Path(temp)):
                run(path, 1)
                run(path, 2)
            rows = list(read_rows(Path(temp) / "candidates.jsonl"))
            self.assertEqual(len(calls), 2)
            self.assertEqual(len(rows), 2)
            self.assertEqual([t["role"] for t in rows[0]["messages"]], ["user", "assistant"])


if __name__ == "__main__":
    unittest.main()
