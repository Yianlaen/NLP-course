"""Download Q2 source articles. Requires requests and beautifulsoup4."""
import json
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
SOURCES = [
    ("Associated Press via CityNews", "https://winnipeg.citynews.ca/2026/12/19/small-crowds-in-france-defy-bans-on-cost-of-living-protests-as-70000-police-are-deployed/",
     ".content-col > p", 'meta[property="article:published_time"]'),
    ("The Guardian", "https://www.theguardian.com/world/2026/dec/19/police-courts-crack-down-on-france-pre-christmas-protests",
     ".article-body-viewer-selector > p", 'meta[property="article:published_time"]'),
    ("Deutsche Welle", "https://amp.dw.com/en/paris-protests-police-france/a-80266005",
     ".rich-text > p", "time"),
]
AP_HEADINGS = {
    "Protesters gather following calls on social media",
    "Activists say restrictions are undemocratic",
    "Unions urge the government to do more to address the cost of living",
}


def fetch(source, url, selector, date_selector):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, "html.parser")
    stamp = soup.select_one(date_selector)
    date = stamp.get("content", stamp.get_text(strip=True))
    if not (date.startswith("2026-12-19") or "12/19/2026" in date):
        raise ValueError(f"Check publication date for {source}: {date}")
    paragraphs = []
    for node in soup.select(selector):
        text = " ".join(node.get_text().split())
        if text == "___":  # AP contributor credits follow this separator.
            break
        if text and text not in AP_HEADINGS:
            paragraphs.append(text)
    body = "\n\n".join(paragraphs)
    if not 450 <= len(body.split()) <= 800 or "73,000" not in body:
        raise ValueError(f"Check article extraction for {source}")
    return dict(source=source, title=" ".join(soup.h1.text.split()), url=url,
                date="2026-12-19", paragraphs=paragraphs)


if __name__ == "__main__":
    docs = [fetch(*source) for source in SOURCES]
    for i, doc in enumerate(docs, 1):
        print(f"D{i}", doc["source"], sum(len(p.split()) for p in doc["paragraphs"]))
    (ROOT / "articles.json").write_text(
        json.dumps(docs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
