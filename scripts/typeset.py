#!/usr/bin/env python3
"""Typeset a top-left, point-based page plan into a transparent PDF and line map."""
import argparse
import json
import math
import os
import re
import sys
from collections import namedtuple
from functools import lru_cache
from pathlib import Path

try:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
except ImportError:
    sys.exit("typeset: this interpreter needs reportlab (python -m pip install reportlab)")


def fonts(target="zh"):
    """Return the regular, bold, sans and fallback font names registered with ReportLab."""
    language = target.split("-")[0]
    custom = os.environ.get("PDF_FONT") or (os.environ.get("PDF_ZH_FONT") if language == "zh" else None)
    root = Path("/System/Library/Fonts")
    if not custom and language == "ja":
        directory = Path("/System/Library/AssetsV2/com_apple_MobileAsset_Font7")
        custom = next((str(f) for f in directory.glob("*/AssetData/BIZ_UDMincho-regular.ttf")), None)
    if not custom and language == "ko" and (root / "Supplemental/AppleMyungjo.ttf").is_file():
        custom = str(root / "Supplemental/AppleMyungjo.ttf")
    if custom:
        match = re.fullmatch(r"(.+?)(?:#(\d+))?", custom)
        path = Path(match[1]).expanduser()
        if not path.is_file():
            raise ValueError(f"PDF_FONT file not found: {path}")
        pdfmetrics.registerFont(TTFont("Custom", str(path), subfontIndex=int(match[2] or 0)))
        return {"regular": "Custom", "bold": "Custom", "sans": "Custom"}, ["Custom"]

    found = []
    errors = []
    cjk = [
        ("Song", "Supplemental/Songti.ttc", 6),
        ("SongBold", "Supplemental/Songti.ttc", 1),
        ("Hei", "STHeiti Medium.ttc", 1),
        ("Symbols", "Supplemental/Arial Unicode.ttf", 0),
    ]
    other = [
        ("Roman", "Supplemental/Times New Roman.ttf", 0),
        ("RomanBold", "Supplemental/Times New Roman Bold.ttf", 0),
        ("Sans", "Supplemental/Arial.ttf", 0),
        ("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
        ("Win", "C:/Windows/Fonts/arial.ttf", 0),
    ]
    if language in ("zh","ja","ko"):
        candidates = cjk + [("WQY", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 0),
                            ("WinCJK", {"ja":"C:/Windows/Fonts/meiryo.ttc",
                                        "ko":"C:/Windows/Fonts/malgun.ttf"}.get(language,"C:/Windows/Fonts/msyh.ttc"), 0)]
    else:
        candidates = other + [cjk[-1]]
    for name, file, index in candidates:
        if (root / file).is_file():
            try:
                pdfmetrics.registerFont(TTFont(name, str(root / file), subfontIndex=index))
                found.append(name)
            except Exception as exc:
                errors.append(f"{file}: {exc}")
    if not found:
        raise ValueError("No usable fonts. Set PDF_FONT=/path/font.ttf or /path/font.ttc#0. "
                         + " ".join(errors))
    normal, bold, sans = ("Song","SongBold","Hei") if language in ("zh","ja","ko") else ("Roman","RomanBold","Sans")
    return {k: f if f in found else found[0] for k, f in
            [("regular",normal),("bold",bold),("sans",sans)]}, found


@lru_cache(None)
def glyph(ch, style):
    for name in [faces[style], *fallbacks]:
        if pdfmetrics.getFont(name).face.charToGlyph.get(ord(ch)):
            return name, pdfmetrics.stringWidth(ch, name, 1)
    raise ValueError(f"missing glyph {ch!r} (U+{ord(ch):04X}); set PDF_FONT to a TTF/TTC covering it")


OPEN = "（［《〈〔‘“『「【([{"
CLOSE = "，。：；？！、）］》〉〕…’”』」】％‰℃.,!?:;)]}°%～–—"
WORD = re.compile(
    r"(?P<ref>\[ *\d+(?: *[,，–—;；\-] *\d+)* *\])"
    r"|(?:图|表|第) *\d+(?:[–.\-]\d+)*(?:[章节步页])?"
    r"|[<>≤≥=~±+−-]?[A-Za-z0-9À-ÖØ-öø-ʯµK\u0300-\u058f\u10a0-\u10ff\u1e00-\u1fff]+"
    r"(?:[./:+~×<=>–±−‑'’-][A-Za-z0-9À-ÖØ-öø-ʯµ²³\u0300-\u058f\u10a0-\u10ff\u1e00-\u1fff]+)*"
    r"(?:%|‰|°C|℃|²|³)?|.", re.S)
Token = namedtuple("Token", "text style width ref")


def tokenize(text, style):
    # Require paired markers so ordinary asterisks survive.
    parts = re.split(r"(?<!\*)\*\*([^*]+?)\*\*(?!\*)", text.replace("\r\n", "\n").replace("\r", "\n"))
    for i, part in enumerate(parts):
        face = "bold" if i % 2 else style
        for m in WORD.finditer(part.replace("\t", "    ")):
            word = m[0]
            width = 0 if word == "\n" else sum(glyph(c, face)[1] for c in word)
            yield Token(word, face, width, bool(m["ref"]))


class Item:
    def __init__(self, d):
        self.id = d["id"]
        self.x, self.top, self.r, self.bot = map(float, d["box"])
        self.size = float(d["size"])
        self.first, self.rest = float(d.get("first", 0)), float(d.get("rest", 0))
        self.align, self.font = d.get("align", "justify"), d.get("font", "regular")
        self.color = tuple(d.get("color", (0, 0, 0)))
        self.flow, self.cite = d.get("flow", False), d.get("cite", False)
        if self.align not in ("left", "center", "right", "justify") or self.font not in faces:
            raise ValueError("unknown align or font")
        if len(self.color) != 3 or not all(0 <= v <= 1 for v in self.color):
            raise ValueError("color must contain three RGB components in [0, 1]")
        if (not all(math.isfinite(v) for v in (self.x, self.r, self.top, self.bot, self.size,
                                              self.first, self.rest)) or self.size <= 0
                or self.bot <= self.top or self.r-self.x <= max(0, self.first, self.rest)):
            raise ValueError("invalid text box, indent or target size")
        self.tokens = list(tokenize(d["text"], self.font))

    def follows(self, other):
        # Only share space between consecutive paragraphs with the same column boundaries.
        return (self.flow and other.flow and self.font == other.font and self.size == other.size
                and self.align == other.align and self.align in ("justify", "left")
                and abs(self.r-other.r) < 1.5 and abs(self.x-other.x) < 1.5
                and self.top > other.top and self.bot > other.bot
                and -0.16*self.size <= self.top-other.bot <= min(16, 1.6*self.size))


def wrap(o, size):
    """Wrap at word boundaries; keep closing punctuation and citations with preceding text."""
    lines, row = [], []
    indent, used = o.first, 0

    def flush(end):
        nonlocal indent, used, row
        while row and row[-1].text == " ":
            row.pop()
        if row or end:
            lines.append((row, indent, end))
        row, indent, used = [], o.rest, 0

    def words():
        # Split only a token that cannot fit a full line (e.g. a URL in a narrow cell).
        limit = o.r-o.x-max(o.first, o.rest)
        for t in o.tokens:
            if t.width*size <= limit + 1e-6 or len(t.text) == 1:
                yield t
            else:
                for ch in t.text:
                    yield Token(ch, t.style, glyph(ch, t.style)[1], t.ref)

    for token in words():
        if token.text == "\n":
            flush(True)
            continue
        if row and used + token.width*size > o.r-o.x-indent + 1e-6:
            carry = []
            following = token
            while len(row) > 1 and (row[-1].text in OPEN or following.text in CLOSE or (following.ref and not row[-1].ref)
                                    or (carry and following.text == " ")):
                following = row.pop()
                carry.append(following)
            flush(False)
            while carry and carry[-1].text == " ":
                carry.pop()
            row = list(reversed(carry))
            used = sum(t.width for t in row)*size
        if not row and token.text == " ":
            continue
        if used + token.width*size > o.r-o.x-indent + 1e-6:
            return None
        row.append(token)
        used += token.width*size
    if row:
        flush(True)
    return lines


def fit(group):
    """Use common type size per flow group, then distribute spare height within limits."""
    flow, target = group[0].flow, group[0].size
    height = group[-1].bot-group[0].top
    distances = [max(0, b.top-a.bot) for a, b in zip(group, group[1:])]
    lo, hi = 0, target
    best = None
    for attempt in range(16):
        size = target if not attempt else (lo+hi)/2
        parts = [wrap(o, size) for o in group]
        if not all(parts):
            hi = size
            continue
        n = sum(map(len, parts))
        gaps = [min(.45*size, .3*d+.08*size) for d in distances]
        minimum = (1.2 if flow else 1.1)*size
        spare = height-size-(n-1)*minimum-sum(gaps)
        if spare < -1e-6:
            hi = size
            continue
        lo = size
        best = size, parts, gaps, n, minimum, max(0, spare)
        if not attempt:
            break
    if best is None:
        raise ValueError("no fitting size; check the box and forced breaks")
    size, parts, gaps, n, minimum, spare = best
    if gaps:
        add = min(.65*size, spare*.45/len(gaps))
        gaps = [g+add for g in gaps]
        spare -= len(gaps)*add
    lead = min((1.60 if flow else 1.34)*size, minimum+spare/max(1, n-1))
    spare -= (lead-minimum)*(n-1)
    top = group[0].top + max(0, spare)*(.15 if flow else .5)
    return size, parts, gaps+[0], top, lead


def draw_line(canvas, height, o, line, size, top):
    row, indent, end = line
    x = o.x+indent
    leftover = max(0, o.r-x-sum(t.width for t in row)*size)
    x += leftover * {"center": .5, "right": 1}.get(o.align, 0)
    space = min(.12*size, leftover/max(1, len(row)-1)) if o.align == "justify" and not end else 0
    left = x
    # Uniform tracking inside runs of single-character tokens, none inside Latin words.
    runs = []
    for t in row:
        rgb = (0, 0, .83) if t.ref and o.cite else o.color
        tracking = space if len(t.text) == 1 else 0
        for ch in t.text:
            name, width = glyph(ch, t.style)
            key = name, rgb, tracking, t.style == "bold" and name not in ("SongBold","RomanBold")
            if not runs or key != runs[-1][0]:
                runs.append((key, x, []))
            runs[-1][2].append(ch)
            x += width*size + tracking
        x += space-tracking
    for (name, rgb, tracking, faux), start, chars in runs:
        face = pdfmetrics.getFont(name).face
        baseline = top + size*(.5 + (face.ascent+face.descent)/2000)
        canvas.setFillColorRGB(*rgb)
        canvas.setFont(name, size)
        if faux:
            canvas.setStrokeColorRGB(*rgb)
            canvas.setLineWidth(.024*size)
            canvas.setLineJoin(1)
        canvas.drawString(start, height-baseline, "".join(chars),
                          charSpace=tracking, mode=2 if faux else 0)
    return {"id": o.id, "box": [round(v, 4) for v in (left, top, x-space, top+size)],
            "text": "".join(t.text for t in row), "size": round(size, 4)}


def typeset(plan, output, places, target="zh"):
    global faces, fallbacks
    faces, fallbacks = fonts(target)
    canvas = Canvas(output, pageCompression=1)
    pages = []
    for p, page in enumerate(plan, 1):
        width, height = page["size"]
        canvas.setPageSize((width, height))
        lines, groups = [], []
        for d in page["items"]:
            if not d["text"].strip():
                continue
            try:
                item = Item(d)
            except Exception as exc:
                raise ValueError(f"p{p} id={d.get('id')}: {exc}") from exc
            if groups and item.follows(groups[-1][-1]):
                groups[-1].append(item)
            else:
                groups.append([item])
        for group in groups:
            try:
                size, parts, gaps, top, lead = fit(group)
            except ValueError as exc:
                raise ValueError(f"p{p} id={group[0].id}: {exc}") from exc
            for o, rows, gap in zip(group, parts, gaps):
                if size < (.8 - 2**-15)*o.size:
                    print(f"typeset: p{p} id={o.id} shrunk {o.size:g} -> {size:.2f} pt", file=sys.stderr)
                for line in rows:
                    if line[0]:
                        lines.append(draw_line(canvas, height, o, line, size, top))
                    top += lead
                top += gap
        pages.append(lines)
        canvas.showPage()
    canvas.save()
    Path(places).write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default="zh")
    parser.add_argument("plan_json")
    parser.add_argument("output_pdf")
    parser.add_argument("places_json")
    args = parser.parse_args()
    try:
        typeset(json.loads(Path(args.plan_json).read_text(encoding="utf-8")), args.output_pdf, args.places_json, args.target)
    except Exception as exc:
        sys.exit(f"typeset: {exc}")
