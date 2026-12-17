"""Checks the built site in docs/ for broken links, missing images, missing alt text,
leftover template codes, dashes, and words that should never appear.

Run:  python3 tools/check_site.py
"""
import html
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
BANNED = [r"black\s*bear", r"blackbear", r"—", r"–", r"\{\{", r"\bleverage\b", r"\brobust\b", r"\bseamless",
          r"\bensure\b", r"\bcrucial\b", r"\bholistic\b", r"\bunlock", r"\belevate", r"game.changer", r"synergy",
          r"I'd love to", r"excited to", r"Here's the thing", r"The truth is", r"5\.0", r"\bwe guarantee", r"guaranteed? (you|your|results|sales|a return)", r"\bresults guaranteed"]

# Names that must never show up on the site (clients, brands, personal details) live in
# tools/private-terms.txt, one pattern per line. That file stays on this computer and is
# never uploaded, so the list itself doesn't publish the names it guards against.
PRIVATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "private-terms.txt")
if os.path.exists(PRIVATE):
    BANNED += [ln.strip() for ln in open(PRIVATE, encoding="utf-8") if ln.strip() and not ln.startswith("#")]
else:
    print("Note: tools/private-terms.txt is missing, so client names were not checked.")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.imgs, self.text, self.h1, self.heads = [], [], [], [], []
        self._skip, self._head = 0, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag in ("link",) and a.get("rel") in ("stylesheet", "icon", "apple-touch-icon"):
            self.links.append(a["href"])
        if tag == "script" and "src" in a:
            self.links.append(a["src"])
        if tag == "img":
            self.imgs.append(a)
        if tag in ("h1", "h2", "h3"):
            self._head = [tag, ""]

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip -= 1
        if self._head and tag == self._head[0]:
            self.heads.append((self._head[0], " ".join(self._head[1].split())))
            if tag == "h1":
                self.h1.append(self._head[1])
            self._head = None

    def handle_data(self, data):
        if not self._skip:
            self.text.append(data)
            if self._head:
                self._head[1] += data


def main():
    problems, pages = [], 0
    for dirpath, _, files in os.walk(DOCS):
        for fn in files:
            if not fn.endswith(".html"):
                continue
            pages += 1
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, DOCS)
            src = open(path, encoding="utf-8").read()
            p = Page()
            p.feed(src)
            base = "http://site/" + rel
            if fn == "404.html":
                base = "http://site/"
            for href in p.links:
                if href.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target = urlparse(urljoin(base, href)).path.lstrip("/")
                full = os.path.join(DOCS, target)
                if target.endswith("/") or target == "":
                    full = os.path.join(full, "index.html")
                if not os.path.exists(full.split("?")[0]):
                    problems.append(f"{rel}: broken link {href}")
            for img in p.imgs:
                if "alt" not in img:
                    problems.append(f"{rel}: image without alt {img.get('src')}")
                if not img.get("width") or not img.get("height"):
                    problems.append(f"{rel}: image without width/height {img.get('src')}")
                src_url = img.get("src", "")
                if src_url.startswith(("http://", "https://")):
                    continue
                target = urlparse(urljoin(base, src_url)).path.lstrip("/")
                if not os.path.exists(os.path.join(DOCS, target)):
                    problems.append(f"{rel}: missing image {img.get('src')}")
            if len(p.h1) != 1:
                problems.append(f"{rel}: {len(p.h1)} h1 headings")
            text = html.unescape(" ".join(p.text))
            for pat in BANNED:
                for m in re.finditer(pat, text, flags=re.I):
                    s = max(0, m.start() - 50)
                    problems.append(f"{rel}: banned '{m.group(0)}' in: ...{' '.join(text[s:m.end() + 50].split())}...")
            if not re.search(r'<meta name="description" content="[^"]{50,}', src):
                problems.append(f"{rel}: short or missing description")
            for tag, words in p.heads:
                if tag in ("h1", "h2") and words and not words.endswith((".", "?")) and rel != "404.html":
                    if words not in ("Pages", "Talk to us"):
                        problems.append(f"{rel}: {tag} is not a full sentence: {words}")
    print(f"Checked {pages} pages.")
    for line in problems:
        print(" -", line)
    print("No problems found." if not problems else f"{len(problems)} problems.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
