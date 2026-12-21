"""End-to-end regressions with a local command adapter and no API access."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
from pptx import Presentation

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/ppt-deck-builder/scripts"

ADAPTER = """
from pathlib import Path
import base64, json, sys, tempfile
payload = json.loads(Path(sys.argv[-1]).read_text(encoding="utf-8"))
n = payload["slide_number"]
with tempfile.NamedTemporaryFile(mode="w", dir=".", prefix="call-", delete=False) as calls:
    print(n, file=calls)
if Path("broken").exists():
    print(json.dumps({"status": "SUCCESS", "image_base64": "YmFk"}))
elif Path("busy").exists():
    Path("busy").unlink()
    print(json.dumps({"status": "FAILED", "retryable": True, "reason": "busy"}))
else:
    name = str(n) + ".png"
    if n == 2:
        print(json.dumps({"status": "SUCCESS", "image_path": name}))
    else:
        encoded = base64.b64encode(Path(name).read_bytes()).decode()
        print(json.dumps({"status": "SUCCESS", "image_data_uri": "data:image/png;base64," + encoded}))
"""


class SourceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="deck test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "my slides"
        self.ledger = self.output / "slide_sources.json"
        self.deck = self.root / "result.pptx"
        self.command = f'"{Path(sys.executable).as_posix()}" provider.py'
        (self.root / "provider.py").write_text(ADAPTER, encoding="utf-8")
        self.plan = {"slides": [
            {"slide_number": 10, "content": "检查结果"},
            {"slide_number": "02", "prompt": "原始文案"},
        ]}
        for n in (2, 10):
            Image.new("RGB", (16, 9), (n, 0, 0)).save(self.root / f"{n}.png")

    def run_tool(self, name, *extra, error=None):
        (self.root / "plan.json").write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf-8-sig")
        result = subprocess.run([sys.executable, str(SCRIPTS / name), "--plan", "plan.json", *extra],
                                capture_output=True, cwd=self.root, text=True, encoding="utf-8")
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def generate(self, *extra, error=None):
        return self.run_tool("generate_from_plan.py", "--outdir", self.output, "--provider", "command",
                             "--provider-command", self.command, *extra, error=error)

    def package(self, error=None):
        return self.run_tool("build_pptx_from_images.py", "--indir", self.output, "--out", self.deck,
                             "--require-sources", error=error)

    def call_count(self):
        return len(list(self.root.glob("call-*")))

    def pages(self):
        return json.loads(self.ledger.read_text())["pages"]

    def test_stale_content_blocks_generation_and_packaging_then_single_page_repair(self):
        self.generate()
        first = self.pages()
        self.assertEqual(set(first), {"2", "10"})
        self.assertNotIn("原始文案", self.ledger.read_text(encoding="utf-8"))
        for entry in first.values():
            self.assertEqual(set(entry), {"plan_sha256", "render_sha256", "image_sha256"})
            for value in entry.values():
                self.assertRegex(value, "^[0-9a-f]{64}$")
        self.package()
        old = self.deck.read_bytes()
        self.plan["slides"].reverse()
        self.plan["slides"][0] = {"prompt": "原始文案", "slide_number": 2}
        self.assertIn("skipped=2", self.generate().stdout)
        self.plan["slides"][0]["prompt"] = "新文案"
        self.generate(error="Slide 2: plan changed")
        self.package(error="Slide 2: plan changed")
        self.assertEqual(self.deck.read_bytes(), old)
        self.assertEqual(self.call_count(), 2)
        Image.new("RGB", (16, 9), "blue").save(self.root / "2.png")
        self.generate("--start-slide", "2", "--end-slide", "2", "--overwrite")
        self.assertEqual(first["10"], self.pages()["10"])
        self.assertNotEqual(first["2"]["plan_sha256"], self.pages()["2"]["plan_sha256"])
        self.assertEqual(self.call_count(), 3)
        self.package()
        slides = Presentation(self.deck).slides
        self.assertEqual([s.shapes[0].image.blob for s in slides],
                         [(self.root / f"{n}.png").read_bytes() for n in (2, 10)])

    def test_changed_settings_and_modified_image(self):
        self.generate()
        self.generate("--resolution", "2k", error="render settings changed")
        self.plan["style_preset"] = "new"
        self.package(error="plan changed")
        del self.plan["style_preset"]
        (self.output / "slide-02.png").write_bytes((self.root / "10.png").read_bytes())
        self.package(error="Slide 2: image changed")
        (self.output / "slide-10.png").unlink()
        self.generate(error="Slide 2: image changed")
        self.assertEqual(self.call_count(), 2)

    def test_invalid_image_preserves_previous_page_and_retry(self):
        self.generate("--end-slide", "2")
        saved = self.pages()
        (self.root / "broken").touch()
        self.generate("--overwrite", "--end-slide", "2", error="invalid image")
        self.assertEqual(self.pages(), saved)
        self.assertEqual((self.output / "slide-02.png").read_bytes(), (self.root / "2.png").read_bytes())
        (self.root / "broken").unlink()
        (self.root / "busy").touch()
        self.generate("--start-slide", "10", "--max-retries", "1")
        self.assertEqual(self.call_count(), 4)
        self.package()

    def test_sources_are_required_once_tracked(self):
        self.generate()
        self.ledger.write_text("{}")
        self.package(error="Invalid or unsupported")
        self.ledger.write_text('{"version":1,"pages":{}}')
        self.package(error="missing page record")
        self.ledger.unlink()
        self.run_tool("validate_generated_deck.py", "--indir", self.output, error="Missing slide_sources.json")
        (self.output / "generation_summary.json").unlink()
        self.package(error="Missing slide_sources.json")
        self.generate(error="missing page record")
        result = self.run_tool("validate_generated_deck.py", "--indir", self.output)
        self.assertIn("Only slide numbers", result.stderr)

    def test_invalid_plan_never_invokes_provider(self):
        self.plan["slides"][0]["slide_number"] = 2
        self.generate(error="Duplicate slide number")
        self.plan["slides"][0]["slide_number"] = 0
        self.generate(error="Invalid slide_number")
        self.assertEqual(self.call_count(), 0)
