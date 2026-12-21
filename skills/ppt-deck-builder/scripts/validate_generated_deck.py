#!/usr/bin/env python3
"""
Validate that all expected slide images exist before packaging a deck.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


SLIDE_RE = re.compile(r"slide-(\d+)\.png$")


def slide_images(indir: Path) -> dict[int, Path]:
    images = {}
    for path in indir.glob("slide-*.png"):
        match = SLIDE_RE.fullmatch(path.name)
        if not match or not path.is_file():
            continue
        number = int(match[1])
        if number in images:
            raise SystemExit(f"Duplicate slide images: {images[number].name}, {path.name}")
        images[number] = path
    return images


def validate(plan_path: Path, indir: Path) -> list[Path]:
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

    images = slide_images(indir)
    missing = expected - images.keys()
    extra = images.keys() - expected
    if missing or extra:
        details = []
        if missing:
            details.append(f"Missing slide numbers: {sorted(missing)}")
        if extra:
            details.append(f"Unexpected slide images: {sorted(images[n].name for n in extra)}")
        raise SystemExit(". ".join(details))

    summary_path = indir / "generation_summary.json"
    if summary_path.exists():
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            failed = summary.get("failed") or []
            if failed:
                print(f"warning: generation_summary.json still lists failed items: {len(failed)}")
        except Exception:
            print("warning: generation_summary.json exists but could not be parsed")

    return [images[n] for n in sorted(expected)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True, type=Path)
    ap.add_argument("--indir", required=True, type=Path)
    args = ap.parse_args()
    images = validate(args.plan, args.indir)
    print(args.indir.resolve())
    print(f"validated_slides={len(images)}")


if __name__ == "__main__":
    main()
