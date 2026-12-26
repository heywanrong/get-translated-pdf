"""Shaped-script PDF overlays using MuPDF Story's HarfBuzz and bidi layout."""
from html import escape
import json
import math
import os
from pathlib import Path
import re
from unicodedata import bidirectional

try:
    import pymupdf as fitz
except ImportError:
    import fitz


BOLD = re.compile(r'(?<!\*)\*\*([^*]+?)\*\*(?!\*)')
CITE = re.compile(r'\[\s*\d+(?:\s*[,，–—-]\s*\d+)*\s*\]')
RTL = {'ar', 'fa', 'he', 'ks', 'lrc', 'mzn', 'ps', 'sd', 'ug', 'ur', 'yi'}


def _font():
    path = os.environ.get("PDF_FONT")
    if not path:
        return None, ""
    # Expose one local file to the HTML renderer, never the user's directory.
    data = Path(path).expanduser().read_bytes()
    archive = fitz.Archive()
    archive.add((data, "userfont"))
    return archive, '@font-face{font-family:custom;src:url(userfont)}'


def _place(out, item, target, archive, font_css):
    box, size = fitz.Rect(item["box"]), float(item["size"])
    if box.is_empty or not out.rect.contains(box) or not math.isfinite(size) or size <= 0:
        raise ValueError("invalid box or font size")
    text = BOLD.sub(r'\1', item["text"])
    if not text.strip() or "\ufffd" in text or "\0" in text:
        raise ValueError("empty text or invalid character")
    body = BOLD.sub(r'<b>\1</b>', escape(item["text"])).replace("\n", "<br>")
    if item["font"] == "bold":
        body = "<b>" + body + "</b>"
    rtl = target.split("-")[0] in RTL or next(
        (bidirectional(c) in ("R", "AL") for c in text if bidirectional(c) in ("R", "AL", "L")), False)
    if rtl:
        # Isolate bracketed numeric references so [1, 2] retains its reading order.
        body = CITE.sub(lambda m: "\u2066" + m[0] + "\u2069", body)
    direction = "rtl" if rtl else "ltr"
    html = f'<div lang="{escape(target)}" dir="{direction}">{body}</div>'
    align = item["align"]
    if align not in ("left", "right", "center", "justify"):
        raise ValueError("unknown alignment")
    # Story treats left/right as start/end inside dir=rtl.
    if rtl and align == "right":
        align = "left"
    family = "sans-serif" if item["font"] == "sans" else "serif"
    if font_css:
        family = "custom," + family
    color = "#%02x%02x%02x" % tuple(round(float(c)*255) for c in item["color"])
    leading = 1.32 if item["flow"] else 1.16
    # Expand the inner margin only if the font's accents would be clipped.
    for pad in (0.045, 0.16, 0.36, 0.6):
        css = (font_css + f"body{{margin:{pad}em;font-family:{family};color:{color};"
               f"font-size:{size}pt;line-height:{leading+pad*2};text-align:{align}}}")
        with fitz.open() as tmp:
            page = tmp.new_page(width=box.width, height=box.height)
            spare, scale = page.insert_htmlbox(page.rect, html, css=css, archive=archive)
            if spare < 0 or scale <= 0:
                raise ValueError("text cannot fit in box")
            glyphs = [g for span in page.get_texttrace() for g in span["chars"]]
            if not glyphs or any(g[1] == 0 for g in glyphs):
                raise ValueError("empty layout or missing glyph; check PDF_FONT")
            ink = fitz.Rect()
            for op, bounds in page.get_bboxlog():
                if op in ("fill-text", "stroke-text"):
                    # MuPDF adds one point of antialiasing allowance on each edge.
                    ink |= fitz.Rect(bounds) + (1, 1, -1, -1)
            if ink.is_empty or not page.rect.contains(ink):
                continue
            zoom = min(2, 2048 / max(ink.width, ink.height))
            pix = page.get_pixmap(colorspace=fitz.csGRAY, alpha=True,
                                  matrix=fitz.Matrix(zoom, zoom), clip=ink)
            if not any(pix.samples[1::2]):
                raise ValueError("empty rendered block")
            # Store logical Unicode rather than the reordered glyph sequence.
            # A trailing separator keeps extractors from duplicating matching suffixes.
            actual = ("\ufeff" + text + "\u200b").encode("utf-16-be").hex()
            xref = page.get_contents()[-1]
            marked = f"/Span <</ActualText <{actual}>>> BDC\n".encode()
            tmp.update_stream(xref, marked + tmp.xref_stream(xref) + b"\nEMC")
            out.show_pdf_page(box, tmp, 0)
            ink += (box.x0, box.y0, box.x0, box.y0)
            return dict(id=item["id"], text=text, size=round(size*scale, 4),
                        shaped=True, box=[round(v, 4) for v in ink])
    raise ValueError("ink exceeds box; adjust layout or font")


def typeset(plan, target, w):
    archive, css = _font()
    places = []
    with fitz.open() as doc:
        for n, spec in enumerate(plan, 1):
            page = doc.new_page(width=spec["size"][0], height=spec["size"][1])
            blocks = []
            for item in spec["items"]:
                try:
                    blocks.append(_place(page, item, target, archive, css))
                except Exception as exc:
                    raise ValueError(f"p{n} id={item['id']}: {exc}") from exc
            places.append(blocks)
        doc.save(w / "overlay.pdf", garbage=4, deflate=True)
    (w / "places.json").write_text(json.dumps(places, ensure_ascii=False), encoding="utf-8")
