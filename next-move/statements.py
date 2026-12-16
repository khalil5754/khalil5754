"""Build a local corpus of policy statements from verified snapshots."""

import json
from html.parser import HTMLParser

from baseline import read_rates
from fetch_releases import ROOT, snapshot


class StatementParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.parts = None
        self.paragraphs = []
        self.finished = False

    def handle_starttag(self, tag, attrs):
        if self.finished:
            return
        if tag == "div":
            if self.depth or "post-content" in dict(attrs).get("class", "").split():
                self.depth += 1
        elif self.depth and tag in ("p", "h2", "li"):
            self.parts = []

    def handle_data(self, data):
        if self.parts is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if not self.depth or self.finished:
            return
        if tag == "div":
            self.depth -= 1
        elif tag in ("p", "h2", "li") and self.parts is not None:
            text = " ".join("".join(self.parts).split())
            self.parts = None
            if text.casefold().strip("\ufeff\u200b :") in ("information note", "information notes"):
                self.finished = True
            elif text:
                self.paragraphs.append(text)


def extract(html):
    parser = StatementParser()
    parser.feed(html)
    parser.close()
    if not parser.finished or not parser.paragraphs:
        raise ValueError("Missing statement body or information note")
    if "overnight rate" not in parser.paragraphs[0].lower():
        raise ValueError("Unexpected opening paragraph")
    return "\n\n".join(parser.paragraphs)


def corpus():
    for day, _ in read_rates(ROOT / "decisions.csv"):
        record = snapshot(day, ROOT / ".cache", offline=True)
        html = record.pop("html")
        yield dict(record, date=day.isoformat(), text=extract(html))


if __name__ == "__main__":
    rows = list(corpus())
    output = ROOT / ".cache" / "statements.jsonl"
    output.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                      encoding="utf8")
    print(f"Wrote {len(rows)} statements to {output.name}")
