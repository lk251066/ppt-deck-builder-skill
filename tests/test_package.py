import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
from pptx import Presentation

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/ppt-deck-builder/scripts"


class PackageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.plan = self.folder / "plan.json"
        self.deck = self.folder / "slides.pptx"
        for n in (2, 10):
            Image.new("RGB", (160, 90), (n, 0, 0)).save(self.folder / f"slide-{n:02}.png")

    def run_pack(self, numbers):
        self.plan.write_text(json.dumps({"slides": [{"slide_number": n} for n in numbers]}))
        return subprocess.run([sys.executable, str(SCRIPTS / "build_pptx_from_images.py"),
                               "--indir", str(self.folder), "--out", str(self.deck),
                               "--plan", str(self.plan)], capture_output=True, text=True)

    def test_numeric_order(self):
        result = self.run_pack([2, 10])
        self.assertEqual(result.returncode, 0, result.stderr)
        slides = Presentation(self.deck).slides
        self.assertEqual([s.shapes[0].image.blob for s in slides],
                         [(self.folder / f"slide-{n:02}.png").read_bytes() for n in (2, 10)])

    def test_invalid_sets_leave_existing_deck_untouched(self):
        self.deck.write_bytes(b"previous")
        for numbers, detail in [([2], "Unexpected"), ([2, 10, 11], "Missing"),
                                ([2, 2, 10], "Duplicate"), ([0], "Invalid"), ([], "No slides")]:
            with self.subTest(numbers=numbers):
                result = self.run_pack(numbers)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(detail, result.stderr)
                self.assertEqual(self.deck.read_bytes(), b"previous")

    def test_aliases(self):
        (self.folder / "slide-2.png").write_bytes((self.folder / "slide-02.png").read_bytes())
        self.assertIn("Duplicate", self.run_pack([2, 10]).stderr)
        self.assertFalse(self.deck.exists())
