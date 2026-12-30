"""Build js/search-index.json, the passages behind pages/search.html.

    python3 tools/search/build_index.py           # rebuild after editing content
    python3 tools/search/build_index.py --check   # exit 1 if the index is out of date
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "js" / "search-index.json"
WORK = ["experience", "skills", "education", "architecture", "frameworks", "cdc-demo"]
SKIP = {"script", "style", "svg", "pre", "nav", "footer", "noscript", "button", "head"}
BLOCKS = {"p", "li", "div", "dd", "tr", "ul", "ol", "table", "section", "details", "summary"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5"}
MIN_CHARS = 100  # drops bare tag lists and stray labels
MAX_CHARS = 900


class Passages(HTMLParser):
    """Splits a page into passages at headings, keeping the nearest anchor for deep links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.passages, self.trail, self.text = [], {}, []
        self.anchor, self.skip, self.heading, self.main = "", 0, None, False

    def flush(self):
        text = re.sub(r"\s+", " ", "".join(self.text)).strip()
        self.text = []
        if len(text) >= MIN_CHARS:
            title = " › ".join(self.trail[k] for k in sorted(self.trail) if k != "h1")
            self.passages.append((self.anchor, title, text))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "main":
            self.main = True
        if tag in SKIP:
            self.skip += 1
        if self.skip or not self.main:
            return
        if tag in HEADINGS:
            self.flush()
            self.heading = [tag, ""]
            self.trail = {k: v for k, v in self.trail.items() if k < tag}
        elif tag == "section" and attrs.get("id"):
            self.flush()
            self.trail = {k: v for k, v in self.trail.items() if k == "h1"}
        if attrs.get("id") and tag in HEADINGS | {"section"}:
            self.anchor = attrs["id"]
        if tag in {"br", "td", "th", "dt", "span"}:
            self.text.append(" ")

    def handle_endtag(self, tag):
        if tag == "main":
            self.flush()
            self.main = False
        if tag in SKIP and self.skip:
            self.skip -= 1
            return
        if self.skip or not self.main:
            return
        if self.heading and tag == self.heading[0]:
            name = re.sub(r"\s+", " ", self.heading[1]).strip()
            self.trail[tag] = re.sub(r"^\d\d(?=[A-Z])", "", name)
            self.heading = None
        elif tag == "dt":
            self.text.append(": ")
        elif tag in BLOCKS and not self.heading:
            self.text.append(" ")
            if sum(map(len, self.text)) > MAX_CHARS:
                self.flush()

    def handle_data(self, data):
        if self.skip or not self.main:
            return
        if self.heading:
            self.heading[1] += data
        else:
            self.text.append(data)


def build():
    files = [ROOT / "pages" / f"{name}.html" for name in WORK]
    files += sorted((ROOT / "pages" / "case-studies").glob("*.html"))
    files += [f for f in sorted((ROOT / "knowledge").glob("*/*.html"))
              if f.name != "index.html" and f.parent.name != "history"]
    pages, passages = [], []
    for number, path in enumerate(files):
        parser = Passages()
        parser.feed(path.read_text(encoding="utf-8"))
        url = path.relative_to(ROOT).as_posix()
        kind = "Article" if url.startswith("knowledge") else "Case study" if "case-studies" in url else "Work"
        pages.append([url, parser.trail.get("h1") or path.stem, kind])
        passages += [[number, *p] for p in parser.passages]
    return json.dumps({"pages": pages, "passages": passages}, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    index = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != index:
            sys.exit("js/search-index.json is out of date. Run: python3 tools/search/build_index.py")
        print("Search index is up to date.")
    else:
        OUT.write_text(index, encoding="utf-8")
        data = json.loads(index)
        print(f"{len(data['pages'])} pages, {len(data['passages'])} passages, {len(index) // 1024} KB")
