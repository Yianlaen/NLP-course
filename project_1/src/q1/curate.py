"""Select reviewed candidates by quality, distinctness, subject and teaching task."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from generate import SUBJECTS, TASKS, WORK, line, read_rows

DATA = Path(__file__).resolve().parents[2] / "data/q1"
QUOTAS = {
    ("sft", SUBJECTS[0]): (125, 125, 100, 75, 75),
    ("sft", SUBJECTS[1]): (125, 125, 100, 75, 75),
    ("preference", SUBJECTS[0]): (63, 62, 50, 38, 37),
    ("preference", SUBJECTS[1]): (62, 63, 50, 37, 38),
}


def quota():
    return {(kind, subject, task): n for (kind, subject), counts in QUOTAS.items()
            for task, n in zip(TASKS, counts)}


def words(text):
    return re.findall(r"[a-z]+|\d+", text.casefold())


def shingles(tokens, n):
    return set(zip(*(tokens[i:] for i in range(n))))


def fingerprint(text):
    tokens = ["#" if word.isnumeric() else word for word in words(text)]
    return shingles(tokens, 3) or {tuple(tokens)}


def similar(a, b):
    return len(a & b) >= 0.72 * len(a | b)


def score(review):
    if not review["usable_prompt"]:
        return None
    scores = review["scores"]
    if len(scores) == 1:
        best = scores[0]
        if best["correct"] and best["score"] >= 7:
            return best["score"]
        return None
    winner = review["winner"]
    if winner is None:
        return None
    best, other = scores[winner], scores[1 - winner]
    gap = best["score"] - other["score"]
    if not (best["correct"] and other["correct"] and best["score"] >= 7 and gap > 0):
        return None
    # Prefer informative teaching differences to trivial or extreme contrasts.
    return best["score"] + int(2 <= gap <= 3)


def format_sample(row, review):
    if row["kind"] == "sft":
        return {"messages": row["messages"]}
    winner = review["winner"]
    return {"prompt": row["prompt"], "chosen": row["responses"][winner],
            "rejected": row["responses"][1 - winner]}


def load_reviews():
    reviews = {r["id"]: r for r in read_rows(WORK / "reviews.jsonl")}
    if (WORK / "rechecks.jsonl").exists():
        reviews.update((r["id"], r) for r in read_rows(WORK / "rechecks.jsonl"))
    return reviews


def select(rows, reviews, sources, audited):
    remaining = quota()
    stats = Counter()
    groups = defaultdict(list)
    for row in rows:
        review = reviews.get(row["id"])
        if review is None:
            stats["unreviewed"] += 1
            continue
        quality = score(review)
        if quality is None:
            stats["failed_review"] += 1
            continue
        if row["id"] not in audited:
            stats["failed_or_missing_audit"] += 1
            continue
        prompt = row.get("messages", [])[:-1] or row.get("prompt")
        question = " ".join(turn["content"] for turn in prompt if turn["role"] == "user")
        responses = row.get("responses") or [row["messages"][-1]["content"]]
        ref = sources[row["chunk"]]
        if any(shingles(words(text), 14) & ref for text in [question] + responses):
            stats["source_overlap"] += 1
            continue
        if len(responses) == 2 and similar(*map(fingerprint, responses)):
            stats["near_identical_replies"] += 1
            continue
        key = row["kind"], row["subject"], row["task"]
        groups[key].append((quality, row, fingerprint(question)))

    # Take scarce groups first. Within a grade prefer less-represented topics.
    used = Counter()
    index = defaultdict(list)
    selected = []
    for key in sorted(remaining, key=lambda k: len(groups[k]) / remaining[k]):
        pool = groups[key]
        pool.sort(key=lambda v: (-v[0], used[v[1]["chunk"]], v[1]["id"]))
        for _, row, fp in pool:
            if not remaining[key]:
                stats["over_quota"] += 1
                continue
            hits = Counter(i for gram in fp for i in index[gram])
            if any(similar(fp, selected[i][1]) for i in hits if hits[i] >= .72 * len(fp)):
                stats["near_duplicate_prompt"] += 1
                continue
            for gram in fp:
                index[gram].append(len(selected))
            selected.append((row, fp))
            used[row["chunk"]] += 1
            remaining[key] -= 1
    return [row for row, _ in selected], remaining, stats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", action="store_true")
    args = parser.parse_args()
    rows = list(read_rows(WORK / "candidates.jsonl"))
    reviews = load_reviews()
    audited = {r["id"] for r in read_rows(WORK / "audit.jsonl") if r["valid"]}
    sources = {r["id"]: shingles(words(r["text"]), 14) for r in read_rows(WORK / "chunks.jsonl")}
    selected, remaining, counts = select(rows, reviews, sources, audited)
    print("Candidates", len(rows), "selected", len(selected), dict(counts))
    missing = {" ".join(k): n for k, n in remaining.items() if n}
    print("Still needed", missing)
    if not args.export:
        return
    if missing:
        raise SystemExit("All quotas must be met before export")
    DATA.mkdir(exist_ok=True, parents=True)
    metadata = []
    for kind in ("sft", "preference"):
        subset = sorted((r for r in selected if r["kind"] == kind), key=lambda r: r["id"])
        with (DATA / f"{kind}.jsonl").open("w", encoding="utf-8") as f:
            for number, row in enumerate(subset, 1):
                review = reviews[row["id"]]
                f.write(line(format_sample(row, review)))
                meta = {k: row[k] for k in ("id", "kind", "subject", "task", "level", "chunk", "source", "model")}
                metadata.append(dict(meta, line=number, scores=review["scores"], winner=review["winner"]))
    (DATA / "metadata.jsonl").write_text("".join(map(line, metadata)), encoding="utf-8")
    stats = {"candidates": len(rows), "selected": len(selected), "excluded": counts,
             "by_group": {" ".join(k): n for k, n in quota().items()},
             "distinct_sources": len({r["chunk"] for r in selected}),
             "levels": Counter(r["level"] for r in selected)}
    (DATA / "selection.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
