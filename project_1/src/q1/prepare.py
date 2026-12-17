"""Build local source passages. No model calls or credentials needed."""

import json
import re
from collections import Counter
from pathlib import Path

import requests
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / "work/q1"
LADR = "https://ladr.pretext.plus/"
SECTIONS = (
    "x1DefVS", "x1Subspaces", "x2spli", "bases", "dimension",
    "vslinear", "x3nullspace", "matrices", "invertible", "x5invar",
    "x6ipn", "orthobases", "OrthoMin",
)
OPENINTRO = "OpenIntroStat/openintro-statistics"
REVISION = "fee25091fb24e89c36296fd67c48c1fcf7a93b6e"
CHAPTERS = ("probability", "distributions", "foundations_for_inf",
            "inference_for_props", "inference_for_means")
# Reviewed against the pinned TeX revision. These examples need missing context.
DEPENDENT_EXAMPLES = {3: {1641, 1669, 1740, 1766, 2150}, 5: {1681, 2425, 2661},
                      6: {952, 1016, 1384, 1645}, 7: {765, 1555, 1637, 2795, 2837}}
CALCULUS = re.compile(
    r"\b(?:derivatives?|differentiat\w*|integrals?|integrat\w*|calculus|antiderivatives?)\b"
    r"|\\(?:int|iint|oint|partial)(?![a-z])|∫|微积分|求导|导数|积分", re.I
)
DEPENDENT = re.compile(r"previous (?:example|result|theorem)|(?:defined|mentioned) above", re.I)
TEX_COMMANDS = set("""
    quad qquad neq geq leq le ge rightarrow text sqrt sum mu pm mathbf sigma var
    itemsep emph us heartsuit cdots lambda hiddenterm bar MakeLowercase frac textbf
    alpha color pmb choose setlength term item approx resp end star hat begin mbox
    times textit par to stdvspace
""".split())


def plain(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def linear_sections(html, slug):
    page = BeautifulSoup(html, "html.parser")
    section = page.select_one("main section.section")
    if section is None or section.get("id") != slug:
        raise ValueError(f"Unexpected section in {slug}.html")
    for tag in section.select(".autopermalink, .aside, script, style"):
        tag.decompose()
    for node in section.select("article.definition[id], article.theorem[id]"):
        if node.find_parent(["article", "details"]) or node.find_parent(class_="exercises"):
            continue
        parts = [node]
        # PreTeXt puts the proof in a sibling <details>. Never slice it in half.
        bridge = []
        for sibling in node.find_next_siblings():
            classes = set(sibling.get("class", []))
            if "para" in classes:
                if plain(sibling):
                    bridge.append(sibling)
                continue
            if not {"hiddenproof", "example"} & classes or len(bridge) > 1:
                break
            if "example" in classes and DEPENDENT.search(plain(sibling)):
                break
            parts.extend(bridge)
            bridge.clear()
            parts.append(sibling)

        passage = "\n".join(map(plain, parts))
        if any(p.select_one("img, svg, video") for p in parts):
            continue
        if len(passage) > 5000 or CALCULUS.search(passage) or DEPENDENT.search(passage):
            continue
        number = node.select_one(".codenumber").get_text(strip=True)
        yield {
            "id": f"ladr-{number}",
            "subject": "linear_algebra",
            "topic": plain(section.h1) + " / " + plain(node.select_one(".heading")),
            "source": f"{LADR}{slug}.html#{node['id']}",
            "parts": [p["id"] for p in parts],
            "text": passage,
        }


def download(path, url):
    if not path.exists():
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)
    return path.read_bytes()


def probability_sections(tex, chapter, filename):
    # Leave newlines in place so excerpts link to the original source lines.
    clean = re.sub(r"(?<!\\)%[^\n]*", "", tex)
    blocks = re.compile(r"\\begin\{(onebox|nexample)\}(.*?)\\end\{\1\}", re.S)
    headings = list(re.finditer(r"^\\(sub)?section\{(.+?)\}", clean, re.M))
    for match in blocks.finditer(clean):
        first = clean.count("\n", 0, match.start()) + 1
        if first in DEPENDENT_EXAMPLES.get(chapter, set()):
            continue
        last = first + match[0].count("\n")
        section = next((h[2] for h in reversed(headings) if h.start() < match.start()), "")
        body = re.sub(r"\\(?:label|index|vspace|hspace)\{[^{}]*\}", "", match[2])
        body = " ".join(body.split())
        # Dataset-specific macros often hide the actual sample sizes or probabilities.
        if set(re.findall(r"\\([a-zA-Z]+)", body)) - TEX_COMMANDS:
            continue
        if (len(body) < 70 or len(body) > 4000 or CALCULUS.search(body)
                or re.search(r"\\(?:[vV]?ref|Figure|includegraphics|cite|input|footnotemark)\b"
                             r"|(?:previous|preceding) (?:example|exercise|section)|\\begin\{tabular", body)):
            continue
        yield {
            "id": f"os4-{chapter}-{first}",
            "subject": "probability_statistics",
            "topic": f"OpenIntro {chapter} / {section}",
            "source": f"https://github.com/{OPENINTRO}/blob/{REVISION}/{filename}#L{first}-L{last}",
            "parts": [match[1]],
            "text": body,
        }


def main():
    cache = WORK / "html"
    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    for slug in SECTIONS:
        path = cache / f"{slug}.html"
        html = download(path, LADR + path.name)
        blocks = list(linear_sections(html, slug))
        if not blocks:
            raise ValueError(f"Check source format for {slug}")
        rows.extend(blocks)
    for chapter, slug in enumerate(CHAPTERS, 3):
        name = f"ch_{slug}.tex"
        filename = f"ch_{slug}/TeX/{name}"
        tex = download(WORK / "tex" / name,
                       f"https://raw.githubusercontent.com/{OPENINTRO}/{REVISION}/{filename}")
        blocks = list(probability_sections(tex.decode(), chapter, filename))
        if not blocks:
            raise ValueError(f"No usable passages for {filename}")
        rows.extend(blocks)
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate source id")
    out = WORK / "chunks.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                   encoding="utf-8")
    print(out, dict(Counter(r["subject"] for r in rows)))


if __name__ == "__main__":
    main()
