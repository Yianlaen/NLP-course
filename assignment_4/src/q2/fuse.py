"""Run after fetch_news.py with OPENAI_API_KEY set. Requires requests."""
import json
import os
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
MODEL = "gpt-6-luna"
PROMPT = """You are a news editor. Integrate the following three news articles about the same event into a single coherent English news article.

Preserve important facts and relevant details, eliminate redundancy, and ensure that the resulting article is accurate and logically consistent.

Use only the information provided in the three documents."""


def main():
    docs = json.loads((ROOT / "articles.json").read_text(encoding="utf-8"))
    if len(docs) != 3:
        raise ValueError("Expected three articles")
    parts = [PROMPT]
    for i, doc in enumerate(docs, 1):
        header = f"Document {i} | {doc['source']} | {doc['date']}\n{doc['title']}"
        parts.append("\n\n".join([header, *doc["paragraphs"]]))
    payload = {"model": MODEL, "input": "\n\n".join(parts), "store": False}
    response = requests.post(
        "https://api.openai.com/v1/responses",
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"].strip()},
        json=payload, timeout=180)
    if not response.ok:
        error = response.json().get("error", {})
        raise SystemExit(f"HTTP {response.status_code}: {error.get('code')}")
    data = response.json()
    if data["status"] != "completed":
        raise RuntimeError(data["status"])
    article = "".join(c["text"] for item in data["output"] if item["type"] == "message"
                      for c in item["content"] if c["type"] == "output_text")
    if not article.strip():
        raise ValueError("No article returned")
    (ROOT / "response.json").write_bytes(response.content)
    (ROOT / "fusion.txt").write_text(article, encoding="utf-8")
    print(data["model"], len(article.split()), "whitespace-separated tokens")


if __name__ == "__main__":
    main()
