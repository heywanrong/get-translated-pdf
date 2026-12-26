"""Independent post-save checks on the source, layout log and rendered PDF."""
import re
from collections import Counter, defaultdict
from unicodedata import normalize

try:
    import pymupdf as fitz
except ImportError:
    import fitz


def _plain(text):
    # Ignore line wraps, discretionary hyphens and spacing introduced by extraction.
    return ''.join(normalize('NFKC', text).translate(
        {0xad: None, 0x200b: None, 0xfeff: None}).split())


def _text_check(page, spec, rows, fail, warn):
    bold = re.compile(r'(?<!\*)\*\*([^*]+?)\*\*(?!\*)')
    intended = {str(i['id']): _plain(bold.sub(r'\1', i['text'])) for i in spec['items']}
    laid = defaultdict(list)
    for line in rows:
        laid[str(line['id'])].append(line['text'])
    for key in intended.keys() | laid.keys():
        if key not in intended or _plain(''.join(laid[key])) != intended[key]:
            fail('plan/layout mismatch', key)
    if not rows:
        return

    # Check the saved file, not just the strings passed to the drawing API.
    flags = fitz.TEXTFLAGS_TEXT & ~getattr(fitz, 'TEXT_CID_FOR_UNKNOWN_UNICODE', 0)
    extracted = _plain(page.get_text('text', flags=flags))
    missing = Counter(''.join(intended.values())) - Counter(extracted)
    if missing:
        fail('missing searchable characters', ' '.join('U+%04X' % ord(c) for c in list(missing)[:5]))
    if all(line.get("shaped") for line in rows):
        # Shaping joins and reorders glyphs. Check their actual ink rectangles,
        # keeping the logical /ActualText check above independent of glyph order.
        bounds = page.rect * page.derotation_matrix
        ink = []
        for row in rows:
            area = fitz.Rect(row["box"])
            key = str(row["id"])
            if area.is_empty or not (bounds + (-.5,-.5,.5,.5)).contains(area):
                fail('invalid or clipped text block', key)
            for other, earlier in ink:
                joint = area & other
                if joint.width > 1 and joint.height > 1:
                    fail('translated blocks overlap', key + '/' + earlier)
            for keep in spec['keep']:
                left, _, right, _ = keep['rect']
                center, half = keep['cy'], .32 * keep['size']
                joint = area & fitz.Rect(left, center-half, right, center+half)
                if joint.width > 1 and joint.height > 1:
                    warn('check block against retained text', key)
            ink.append((area,key))
        return

    # get_texttrace identifies .notdef even if the ToUnicode map looks correct.
    glyphs = []
    for span in page.get_texttrace():
        if span['type'] in (1, 3) or span['opacity'] == 0:
            continue
        for cp, gid, _, (x, y, r, b) in span['chars']:
            if cp < 0 or cp > 0x10ffff:
                cp = 0xfffd
            glyphs.append(((x+r)/2, (y+b)/2, chr(cp), gid))

    bounds = page.rect * page.derotation_matrix
    previous = []
    for line in rows:
        key, size = str(line['id']), line['size']
        x, y, r, b = line['box']
        cy = (y+b)/2
        if x < -0.5 or r > bounds.width+0.5 or y < -0.5 or b > bounds.height+0.5 or x >= r or y >= b:
            fail('invalid or clipped line', key)
        word = _plain(line['text'])
        local = [(u, c, gid) for u, v, c, gid in glyphs
                 if x-0.6 <= u <= r+0.6 and abs(v-cy) <= 0.58*size]
        if any(c in '\x00\ufffd' or (gid == 0 and not c.isspace()) for _, c, gid in local):
            fail('missing glyph', key)
        if word and word not in _plain(''.join(c for _, c, _ in local)):
            # Some producers write Latin and CJK runs in separate operations.
            ordered = _plain(''.join(c for _, c, _ in sorted(local)))
            if word not in ordered:
                (warn if word in extracted else fail)('line text/position mismatch', key)

        # Full font bboxes often overlap even for perfectly spaced lines.
        # Compare the interior of the ink bands, allowing minor overhangs.
        for u, w, mid, sz, other in previous:
            if (min(r, w)-max(x, u) > max(0.5, 0.08*min(size, sz)) and
                    abs(cy-mid) < 0.36*(size+sz)):
                fail('translated lines overlap', key + '/' + other)
        for keep in spec['keep']:
            u, _, w, _ = keep['rect']
            sz = keep['size']
            if not keep['t'].strip() or min(r, w)-max(x, u) <= max(0.5, 0.08*min(size, sz)):
                continue
            gap = abs(cy-keep['cy']) / (size+sz)
            if gap < 0.38:
                (fail if gap < 0.30 else warn)('overlap with retained text', key)
        previous.append((x, r, cy, size, key))


def _same_pixels(a, b, box):
    # Compare whole-page renders to avoid clip-dependent antialiasing.
    if a.irect != b.irect:
        return False
    x, y, r, bot = box
    av, bv = a.samples_mv, b.samples_mv
    return all(av[i*a.stride+x*a.n:i*a.stride+r*a.n] ==
               bv[i*b.stride+x*b.n:i*b.stride+r*b.n] for i in range(y, bot))


def check(source, result, plan, places, qc_dir):
    """Check every page and write numbered contact sheets of up to six pages."""
    qc_dir.mkdir(parents=True, exist_ok=True)
    errors, warnings, sheets, protected = [], [], [], 0
    with fitz.open(str(source)) as src, fitz.open(str(result)) as dst:
        if not len(src) == len(dst) == len(plan) == len(places):
            errors.append(f'page counts: source={len(src)}, result={len(dst)}, '
                          f'plan={len(plan)}, layout={len(places)}')
        for n, page in enumerate(dst):
            issues = defaultdict(list)
            def fail(msg, detail):
                issues['error', msg].append(str(detail))
            def warn(msg, detail):
                issues['warning', msg].append(str(detail))
            if n % 6 == 0:
                count = min(6, len(dst)-n)
                cols = min(2, count)
                sheet = fitz.Pixmap(fitz.csRGB, fitz.IRect(
                    0, 0, 650*cols, 900*((count+1)//2)), False)
                sheet.clear_with(221)
            try:
                scale = min(2.0, 3600/max(page.rect.width, page.rect.height))
                mat = fitz.Matrix(scale, scale)
                pix = page.get_pixmap(matrix=mat, alpha=False)
                shrink = min(630/pix.width, 880/pix.height)
                thumb = fitz.Pixmap(pix, max(1,round(pix.width*shrink)), max(1,round(pix.height*shrink)), None)
                if thumb.alpha:
                    thumb = fitz.Pixmap(thumb, 0)
                thumb.set_origin((n%cols)*650+(650-thumb.width)//2,
                                 (n%6//cols)*900+(900-thumb.height)//2)
                sheet.copy(thumb, thumb.irect)
                if n < min(len(src), len(plan), len(places)):
                    old, spec = src[n], plan[n]
                    if (old.rotation != page.rotation or
                            any(abs(i-j) > 0.01 for i, j in zip(old.rect, page.rect))):
                        fail('page dimensions/rotation changed', n+1)
                    untouched = not spec['items'] and not places[n]
                    areas = spec.get('protect', [])
                    if untouched or areas:
                        ref = old.get_pixmap(matrix=mat, alpha=False)
                        if untouched:
                            protected += 1
                            if ref.irect != pix.irect or ref.digest != pix.digest:
                                fail('unedited page changed', n+1)
                        for j, rect in enumerate(areas, 1):
                            box = (fitz.Rect(rect) * old.rotation_matrix * mat).irect
                            if box.is_empty or not fitz.IRect(ref.irect).contains(box):
                                fail('invalid protected area', j)
                                continue
                            protected += 1
                            if not _same_pixels(ref, pix, box):
                                fail('protected pixels changed', j)
                    _text_check(page, spec, places[n], fail, warn)
            except Exception as exc:
                fail('check failed', f'{type(exc).__name__} {str(exc)[:100]}')
            for (level, msg), details in issues.items():
                values = list(dict.fromkeys(details))
                sample = ', '.join(values[:5]) + (' …' if len(values) > 5 else '')
                (errors if level == 'error' else warnings).append(f'p{n+1} {msg}: {sample}')
            if n % 6 == 5 or n == len(dst)-1:
                path = qc_dir / f'sheet-{n//6+1:03}.png'
                sheet.save(str(path))
                sheets.append(str(path))
    return dict(errors=errors, warnings=warnings, sheets=sheets, protected=protected)
