"""Check the CV page: HTML balance, local links and anchors, JSON-LD."""

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://andresrubio.github.io/aboutme/"
VOID = set("area base br col embed hr img input link meta source track wbr".split())


class CV(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open, self.ids, self.refs, self.problems = [], [], [], []
        self.json_ld = None

    def handle_starttag(self, tag, attrs):
        self.collect(dict(attrs))
        if tag not in VOID:
            self.open.append(tag)
        if tag == "script" and dict(attrs).get("type") == "application/ld+json":
            self.json_ld = ""

    def handle_startendtag(self, tag, attrs):
        self.collect(dict(attrs))

    def collect(self, attrs):
        if "id" in attrs:
            self.ids.append(attrs["id"])
        self.refs += [attrs[key] for key in ("href", "src") if key in attrs]
        self.refs += ["#" + name for name in attrs.get("aria-labelledby", "").split()]
        if attrs.get("content", "").startswith(SITE_URL):
            self.refs.append(attrs["content"])

    def handle_data(self, data):
        if self.json_ld is not None:
            self.json_ld += data

    def handle_endtag(self, tag):
        if tag == "script" and self.json_ld is not None:
            try:
                json.loads(self.json_ld)
            except ValueError as error:
                self.problems.append(f"JSON-LD does not parse: {error}")
            self.json_ld = None
        if self.open and self.open[-1] == tag:
            self.open.pop()
        else:
            self.problems.append(f"line {self.getpos()[0]}: unexpected </{tag}>")


def broken(ref, ids):
    ref = ref.removeprefix(SITE_URL) or "index.html"
    if ref.startswith("#"):
        return ref[1:] not in ids
    if re.match(r"[a-z][a-z0-9+.-]*:|//", ref):
        return False
    # The site lives under /aboutme/, so a leading slash would leave it.
    return ref.startswith("/") or not (ROOT / re.split(r"[?#]", ref)[0]).is_file()


def main():
    page = CV()
    page.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    page.close()
    css = (ROOT / "style.css").read_text(encoding="utf-8")
    refs = page.refs + re.findall(r"url\(\s*['\"]?([^'\")]+)", css)
    problems = page.problems + [f"<{tag}> is never closed" for tag in page.open]
    problems += [f"duplicate id '{name}'" for name in sorted(set(page.ids)) if page.ids.count(name) > 1]
    problems += [f"broken reference '{ref}'" for ref in refs if broken(ref, page.ids)]
    for problem in problems:
        print(problem)
    print(f"index.html: {len(refs)} references, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
