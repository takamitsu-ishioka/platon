"""Parse the HTML body of a note article into blocks. Imported by other scripts."""
import re
from html.parser import HTMLParser

HASHTAGS = re.compile(r"^(?:[#＃]\S+\s*)+$")


class Body(HTMLParser):
    """blocks: ("heading", text) | ("lines", [(text, all_bold)]) | ("image", url, name)"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.runs, self.kind = [], [], None
        self.bold = self.caption = 0
        self.item = False

    def flush(self):
        text = "".join(run for run, _ in self.runs)
        if self.kind == "heading":
            if text.strip():
                self.blocks.append(("heading", text.strip()))
        elif self.kind:
            lines, line = [], []
            for run, bold in self.runs:
                for index, piece in enumerate(run.split("\n")):
                    if index:
                        lines.append(line); line = []
                    if piece:
                        line.append((piece, bold))
            lines.append(line)
            out = []
            for line in lines:
                joined = "".join(piece for piece, _ in line).strip()
                solid = [bold for piece, bold in line if piece.strip()]
                out.append((("・" + joined) if joined and self.item else joined, bool(solid) and all(solid)))
            while out and not out[0][0]:
                out.pop(0)
            while out and not out[-1][0]:
                out.pop()
            if out:
                self.blocks.append(("lines", out))
        self.runs, self.kind = [], None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4"):
            self.flush(); self.kind = "heading"
        elif tag in ("p", "pre", "blockquote"):
            self.flush(); self.kind = "lines"
        elif tag == "li":
            self.flush(); self.item = True; self.kind = "lines"
        elif tag == "br":
            self.runs.append(("\n", False))
        elif tag in ("strong", "b"):
            self.bold += 1
        elif tag == "figcaption":
            self.caption += 1
        elif tag == "img":
            self.flush(); self.blocks.append(("image", attrs.get("src", ""), attrs.get("alt", "")))

    def handle_endtag(self, tag):
        if tag in ("h1", "h2", "h3", "h4", "p", "pre", "blockquote", "li"):
            self.flush()
            if tag == "li":
                self.item = False
        elif tag in ("strong", "b"):
            self.bold -= 1
        elif tag == "figcaption":
            self.caption -= 1

    def handle_data(self, data):
        if self.caption or (self.kind is None and not data.strip()):
            return
        if self.kind is None:
            self.kind = "lines"
        self.runs.append((data, bool(self.bold)))


def blocks(article):
    parser = Body()
    parser.feed(article["body"])
    parser.close()
    parser.flush()
    return parser.blocks


def is_hashtags(text):
    return bool(HASHTAGS.match(text))


def label(heading):
    return heading.strip().rstrip("：:").strip()
