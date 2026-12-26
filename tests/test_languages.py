"""Check target selection and text recovery. This is not a translation quality benchmark."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unicodedata import normalize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import paper
import shaping

LANGUAGES = paper.load(ROOT / "scripts/languages.json")


def plain(text):
    return "".join(normalize("NFKC", text).replace("\u200b", "").split())


class LanguageTests(unittest.TestCase):
    def test_names(self):
        self.assertGreater(len(LANGUAGES), 160)
        for code, labels in LANGUAGES.items():
            for value in [code, *labels]:
                self.assertEqual(paper.language(value), code)
        self.assertEqual(paper.language("zh-Hant"), "zh-hant")
        with self.assertRaises(ValueError):
            paper.language("../file")

    def test_site_matches_skill(self):
        script = (ROOT / "docs/targets.js").read_text(encoding="utf-8")
        self.assertEqual(json.loads(script.split("const languages = ")[1].strip()[:-1]), LANGUAGES)

    def test_target_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for filename in ["translation.ja.txt", "translation.ko.txt", "translation.zh"]:
                (work / filename).touch()
            self.assertEqual(paper.translations(work, {"target": "ko"}), [work / "translation.ko.txt"])
            self.assertEqual(paper.translations(work, {}), [work / "translation.zh"])

    def test_native_labels(self):
        # Exercise shaping, glyph checks and PDF readback using native language names.
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for code, (_, name) in LANGUAGES.items():
                with self.subTest(code=code):
                    item = dict(id="0", text=name, box=[20, 15, 380, 95], size=14,
                                font="regular", color=[0, 0, 0], flow=True, align="left")
                    shaping.typeset([dict(size=[400, 100], items=[item])], code, work)
                    with paper.fitz.open(work / "overlay.pdf") as pdf:
                        self.assertEqual(plain(pdf[0].get_text()), plain(name))


if __name__ == "__main__":
    unittest.main()
