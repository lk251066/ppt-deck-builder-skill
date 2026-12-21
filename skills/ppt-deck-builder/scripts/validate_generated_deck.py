#!/usr/bin/env python3
"""
Validate that all expected slide images exist before packaging a deck.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from slide_sources import SUMMARY, load_plan, load_sources, mismatch, plan_digest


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


def validate(plan_path: Path, indir: Path, *, require_sources: bool = False) -> list[Path]:
    plan = load_plan(plan_path)
    expected = {s["slide_number"]: s for s in plan["slides"]}
    images = slide_images(indir)
    missing = expected.keys() - images.keys()
    extra = images.keys() - expected
    if missing or extra:
        details = []
        if missing:
            details.append(f"Missing slide numbers: {sorted(missing)}")
        if extra:
            details.append(f"Unexpected slide images: {sorted(images[n].name for n in extra)}")
        raise SystemExit(". ".join(details))

    pages = load_sources(indir, required=require_sources)
    if pages is None:
        print("warning: no slide_sources.json. Only slide numbers were checked.", file=sys.stderr)
    else:
        errors = []
        for number, slide in expected.items():
            reason = mismatch(pages.get(str(number)), images[number], plan_digest(plan, slide))
            if reason:
                errors.append(f"Slide {number}: {reason}")
        if errors:
            raise SystemExit("\n".join(errors) + "\nReview and rerun the affected slides with --overwrite.")

    summary_path = indir / SUMMARY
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
    ap.add_argument("--require-sources", action="store_true", help="Reject legacy images with no source records")
    args = ap.parse_args()
    images = validate(args.plan, args.indir, require_sources=args.require_sources)
    print(args.indir.resolve())
    print(f"validated_slides={len(images)}")


if __name__ == "__main__":
    main()
