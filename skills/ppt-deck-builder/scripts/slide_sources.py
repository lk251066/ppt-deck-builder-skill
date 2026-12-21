"""Track the inputs and exact image bytes of each rendered page across retries."""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import re
from pathlib import Path
import tempfile

SOURCES = "slide_sources.json"
SUMMARY = "generation_summary.json"
# Deck-level defaults that affect page rendering. Other pages are independent.
DEFAULTS = ("style_preset", "style_goal", "style_anchor_strategy", "model_suggestion",
            "provider_options", "image_provider", "resolution", "aspect_ratio")


def load_plan(plan_path: Path) -> dict:
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"Invalid plan: {error}") from error
    slides = plan.get("slides") if isinstance(plan, dict) else None
    if not isinstance(slides, list) or not slides:
        raise SystemExit(f"No slides found in plan: {plan_path}")

    expected = set()
    for index, slide in enumerate(slides, 1):
        raw = slide.get("slide_number") if isinstance(slide, dict) else None
        if not str(raw).isdecimal() or int(raw) < 1:
            raise SystemExit(f"Invalid slide_number at entry {index}")
        number = int(raw)
        if number in expected:
            raise SystemExit(f"Duplicate slide number in plan: {number}")
        expected.add(number)
        slide["slide_number"] = number

    return plan


def digest(value: object) -> str:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def plan_digest(plan: dict, slide: dict) -> str:
    defaults = {key: plan[key] for key in DEFAULTS if key in plan}
    return digest({"defaults": defaults, "slide": slide})


def image_digest(path: Path) -> str:
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


@contextmanager
def atomic_output(path: Path):
    """Only replace a prior artifact after rendering and validation both succeed."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        yield temp
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def save_json(path: Path, data: dict) -> None:
    with atomic_output(path) as temp:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_sources(folder: Path, *, required: bool = False) -> dict | None:
    """An old image folder may lack provenance. An incomplete tracked one must fail."""
    path = folder / SOURCES
    if not path.exists():
        summary = folder / SUMMARY
        if summary.exists():
            try:
                data = json.loads(summary.read_text(encoding="utf-8"))
            except (ValueError, OSError) as exc:
                raise SystemExit(f"Invalid {SUMMARY}: {exc}") from exc
            required = required or (isinstance(data, dict) and "sources_file" in data)
        if required:
            raise SystemExit(f"Missing {SOURCES}. Restore it or generate in a new directory.")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Invalid {SOURCES}: {exc}") from exc
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("pages"), dict):
        raise SystemExit(f"Invalid or unsupported {SOURCES}. Restore it or use a new directory.")
    return data["pages"]


def mismatch(entry: object, image: Path, plan_hash: str, render_hash: str | None = None) -> str | None:
    if not isinstance(entry, dict):
        return "missing page record"
    if entry.get("plan_sha256") != plan_hash:
        return "plan changed"
    if not re.fullmatch(r"[0-9a-f]{64}", str(entry.get("render_sha256"))):
        return "invalid render record"
    if render_hash is not None and entry["render_sha256"] != render_hash:
        return "render settings changed"
    if entry.get("image_sha256") != image_digest(image):
        return "image changed"
    return None
