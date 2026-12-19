"""Index the numbered pages and exercise boundaries in Axler's fourth edition."""

import hashlib
import json
import re
import unicodedata
from pathlib import Path

import httpx
import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "work/q3/ladr"
FILE = CACHE / "LADR4e.pdf"
INDEX = CACHE / "book.json"
URL = "https://linear.axler.net/LADR4e.pdf"


def page_lines(page):
    """Use the original glyphs. Recover common superscripts from the baseline."""
    for block in page.get_text("dict", flags=pdf.TEXTFLAGS_DICT & ~pdf.TEXT_PRESERVE_IMAGES)[
        "blocks"
    ]:
        for line in block.get("lines", []):
            spans = line["spans"]
            head = spans[0]
            x, y = head["origin"]
            if y < 37 or y > 610:
                continue
            text = ""
            anchor = y
            for s in spans:
                t = s["text"]
                if not t.strip():
                    text += " "
                    continue
                if s["size"] < 8.5 and abs(s["origin"][1] - anchor) > 1:
                    t = ("^" if s["origin"][1] < anchor else "_") + t.strip()
                else:
                    anchor = s["origin"][1]
                if text and not text.endswith(" ") and t[0].isalpha() and text[-1].isalpha():
                    text += " "
                text += t
            text = " ".join(unicodedata.normalize("NFC", text).split())
            if text:
                num = (
                    x < 35
                    and "Bold" in head["font"]
                    and 10.4 < head["size"] < 10.6
                    and re.fullmatch(r"[1-9]\d?", text)
                )
                yield (round(y, 1), text, bool(num))


def build():
    CACHE.mkdir(parents=True, exist_ok=True)
    if not FILE.exists():
        resp = httpx.get(URL, timeout=60, follow_redirects=True)
        resp.raise_for_status()
        if not resp.content.startswith(b"%PDF"):
            raise ValueError("Expected LADR4e.pdf")
        FILE.write_bytes(resp.content)
    with pdf.open(FILE) as doc:
        toc = [
            (depth, title, n - 1)
            for depth, title, n in doc.get_toc()
            if depth <= 2 or title.startswith("Exercises ")
        ]
        offset = next(i for d, t, i in toc if t == "Vector Spaces")
        end = next(i for d, t, i in toc if t == "Photo Credits")
        pages, sections, exercises = {}, [], {}
        for i in range(offset, end):
            rows = list(page_lines(doc[i]))
            pages[i - offset + 1] = rows
        for idx, (_, title, start) in enumerate(toc):
            if not title.startswith("Exercises "):
                continue
            key = title.split()[1]
            depth = 1 if key == "4" else 2
            _, name, first = next(item for item in reversed(toc[:idx]) if item[0] == depth)
            first = first - offset + 1
            start, stop = start - offset + 1, toc[idx + 1][2] - offset
            section = dict(id=key, title=name, start=first, exercises=start, end=stop, items=[])
            sections.append(section)
            current = None
            for p in range(start, stop + 1):
                for y, line, is_number in pages[p]:
                    if is_number:
                        num = int(line)
                        if num != len(section["items"]) + 1:
                            raise ValueError(f"Exercise numbering mismatch at {key}.{num}")
                        if current and current["page"] == p:
                            current["bottom"] = y - 13
                        eid = f"{key}.{num}"
                        current = dict(id=eid, page=p, top=y - 13, bottom=606, text="")
                        section["items"].append(eid)
                        exercises[eid] = current
                    elif current:
                        current["text"] += line + "\n"
            if not section["items"]:
                raise ValueError(f"No exercises in {key}")
        for e in exercises.values():
            e["text"] = e["text"].strip()
        payload = dict(
            offset=offset,
            pages={p: "\n".join(t for _, t, _ in lines) for p, lines in pages.items()},
            sections=sections,
            exercises=exercises,
            sha256=hashlib.sha256(FILE.read_bytes()).hexdigest(),
        )
        INDEX.write_text(json.dumps(payload, ensure_ascii=False))
        print(len(pages), "pages,", len(sections), "exercise sets,", len(exercises), "exercises")


class Book:
    def __init__(self):
        if not INDEX.exists() or not FILE.exists():
            build()
        self.data = json.loads(INDEX.read_text())
        if self.data["sha256"] != hashlib.sha256(FILE.read_bytes()).hexdigest():
            raise ValueError("Book changed, run ladr/book.py to rebuild its index.")
        self.pages = self.data["pages"]
        self.sections = self.data["sections"]
        self.ex = self.data["exercises"]
        self.contents = {}
        with pdf.open(FILE) as doc:
            for depth, title, sheet in doc.get_toc():
                page = sheet - self.data["offset"]
                if str(page) not in self.pages:
                    continue
                section = self.section(page)
                chapter = section["id"][0]
                if depth == 1:
                    title = f"Chapter {chapter} · {title}"
                elif title == section["title"]:
                    title = f'{section["id"]} {title}'
                self.contents.setdefault(chapter, []).append(f"{title} (p. {page})")

    def section(self, page):
        if str(page) not in self.pages:
            raise ValueError("Invalid page number")
        return next(s for s in self.sections if page <= s["end"])

    def image(self, page, exercise=""):
        with pdf.open(FILE) as doc:
            sheet = doc[page + self.data["offset"] - 1]
            if exercise:
                item = self.ex[exercise]
                box = pdf.Rect(14, item["top"], sheet.rect.width - 14, item["bottom"])
                sheet.draw_rect(box, color=(.85, .55, .1), fill=(1, .8, .2), fill_opacity=.15)
            return sheet.get_pixmap(matrix=pdf.Matrix(3, 3)).tobytes("png")

    def context(self, page, exercise=""):
        section = self.section(page)
        if exercise and exercise not in section["items"]:
            raise ValueError("The exercise is outside the selected section")
        return dict(
            section=section["id"] + " " + section["title"],
            chapter_contents=self.contents[section["id"][0]],
            page=page, exercise=exercise,
            excerpt=self.ex[exercise]["text"] if exercise else self.pages[str(page)],
        )

    def lookup(self, query):
        """Return indexed LADR excerpts keyed by printed page number."""
        q = " ".join(query.split()).casefold()
        if not q or len(q) > 100:
            return {}
        if match := re.search(r"\b(?:exercise\s+\d|\d[a-z])\.\d+\b", q):
            item = self.ex.get(match[0].split()[-1].upper())
            return {str(item["page"]): item["text"]} if item else {}
        if ref := re.search(r"\b\d+\.\d+\b", q):
            for page, text in self.pages.items():
                hit = re.search(r"(?m)^" + re.escape(ref[0]) + r"$", text)
                if hit:
                    return {page: text[hit.start():]}
            return {}
        if match := re.search(r"\bp(?:age)?\.?\s*(\d+)\b|^(\d+)$", q):
            page = match[1] or match[2]
            return {page: self.pages[page]} if page in self.pages else {}
        for section in self.sections:
            if q.removeprefix("section ").upper() == section["id"]:
                page = str(section["start"])
                return {page: self.pages[page]}

        # Prefer pages with several occurrences of the phrase.
        matches = []
        for page, text in self.pages.items():
            flat = " ".join(text.split())
            lower = flat.casefold()
            if q in lower:
                start = max(0, lower.index(q) - 150)
                matches.append((lower.count(q), page, flat[start:start+900]))
        matches.sort(key=lambda m: -m[0])
        return {page: text for _, page, text in matches[:3]}


if __name__ == "__main__":
    build()
