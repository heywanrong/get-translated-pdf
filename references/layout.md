# Layout and fonts

## Lines and protection

Each row in `pages/NNN.txt` lists its index, flag, bounding box, type size and original text. R marks presumed references. H marks repeated margins. Both are skipped in compact input, but H lines can be translated explicitly. Verify proposed groups against the page image. Use `4 * = retained material` to keep a whole page. Never assign a source line twice.

Edit only the necessary fields in the job’s `layout.json`. Coordinates are in PDF points from the top-left, ordered left, top, right, bottom. Convert preview pixels to the original page dimensions. Replace sample coordinates and line IDs with the ones from the actual job.

```json
{
  "references": {"7":"63-*","8":"*","9":"2-31"},
  "protect": {"7":[[305,168,554,728]]},
  "styles": {
    "1:0-2":{"box":[48,96,547,159],"size":18,"font":"bold","align":"center"},
    "2:7-9":{"first":10,"rest":0,"flow":true},
    "3:42":{"box":[48,260,136,283],"align":"center","size":8,"cite":false}
  },
  "labels": [
    {"page":4,"box":[90,202,184,224],"mask":[91,203,183,223],"fill":[1,1,1],"text":"Translated label","size":10}
  ]
}
```

- `references` replaces the entire detected set. List all relevant pages. An empty object removes automatic protection. Consult original line IDs and the latest audit after editing, since initial flags and briefs do not change. Keep references protected unless explicitly requested otherwise.
- `protect` adds pixel-checked rectangles. Unchanged pages and reference text on mixed pages are checked automatically. Keep rectangles inside their columns and clear of translated text.
- `styles` matches the exact page and line expression. A manual box disables automatic flow by default. Font choices are regular, bold or sans. Alignment can be left, center, right or justify. Size is the initial point size. First and rest control indents in the line renderer. Flow shares space between consecutive paragraphs. Use RGB components from 0 to 1 for color and fill. Use available cell space and better line breaks before reducing type size.
- `cite` normally follows blue numeric citations. The line renderer can color these and restore internal links to numbered references. Disable for bracketed numbers unrelated to the paper’s bibliography. Other links, special footnotes and shaped text can require separate review. To set the complete outline manually, supply `"bookmarks":[[1,"Title",1],[2,"Introduction",2]]`.
- `labels` adds text at a fixed position. For raster or outlined labels, keep the mask inside a uniform background and away from arrows and numerical data. Manual styles may also use `erase` to remove PDF text missed during extraction, or `mask` and `fill` for non-text objects. Keep these areas small.

## Extraction and typography

- If visible sentences extract as stray numbers, read the image and translate the complete passage using those line IDs plus a manual box and erase area. If there are no lines, use labels. Scans need local OCR or visual transcription. Preserve figures. Report gaps in complex backgrounds, rotated text, formulas or scan-heavy documents.
- Normalize rotations with PyMuPDF `page.remove_rotation()` on a separate copy. For encrypted files use an unlocked copy the user is authorized to access.
- Use Python 3.9+ and the packages in `requirements.txt`. The script checks the current and bundled environments for ReportLab. Set `PDF_REPORTLAB_PYTHON` to an alternate interpreter if necessary. Prefer an existing environment or a task-local virtual environment.
- `python3 scripts/paper.py languages` lists supported target codes and names. The agent translates directly, so verify idioms and terms in the requested variety. Normalize codes to lowercase in work files. Without `--target`, the CLI retains v1.0 Chinese defaults for existing automation. Always pass the intended target on new jobs.
- Automatic fonts vary by OS. Choose an embeddable TrueType font that covers the output. Set `PDF_FONT=/path/to/font.ttf` for a single font or `PDF_FONT='/path/to/font.ttc#0'` for a ReportLab collection index. The older `PDF_ZH_FONT` still works for Chinese. The line renderer simulates bold for custom fonts and cannot read CFF outlines.
- Complex scripts and missing glyphs can trigger MuPDF text shaping with built-in fallback fonts. For this renderer leave `PDF_FONT` unset or use a single font file without an index. Check right-to-left ordering, punctuation, joined glyphs and search in the final viewer. The renderer fits blocks individually, so automatic flow, indents, blue citation styling and exact line breaks can differ. Leave extra room above and below tall glyphs.
- Use `pdftoppm -png -singlefile -f 3 -l 3 -r 150 "$W/preview.pdf" "$W/check-3"` to inspect a page. Look up individual boxes in `plan.json` and actual placements in `places.json` as needed. Publish refuses pending lines, failed checks, stale previews and existing destinations.
