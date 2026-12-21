"""Compile anonymous Chinese scene briefs into a ppt-deck-builder plan."""
import argparse
import json
import re
from pathlib import Path

FIELDS = ("scene", "problem", "inputs", "method", "review", "evaluation")
FLAGS = [
    (r"[%％]|百分之", "percentage"),
    (r"有限公司|股份公司|集团公司", "organization"),
    (r"https?://|[\w.-]+@[\w.-]+|(?<!\d)1[3-9]\d{9}(?!\d)", "contact or URL"),
    (r"[A-Za-z]:[\\/]|/(?:Users|home)/|sk-[A-Za-z0-9_-]{16,}", "path or key"),
]


def compile_plan(data):
    if not isinstance(data, list) or not data:
        raise ValueError("expected a non-empty JSON array")
    slides = []
    seen = set()
    for n, item in enumerate(data, 1):
        if not isinstance(item, dict) or set(item) != set(FIELDS):
            raise ValueError(f"page {n} requires exactly {', '.join(FIELDS)}")
        lines = []
        for key in FIELDS:
            value = item[key]
            if not isinstance(value, str) or not value.strip() or not value.isprintable():
                raise ValueError(f"page {n}, {key}: expected a single non-empty line")
            for pattern, reason in FLAGS:
                if re.search(pattern, value, re.I):
                    raise ValueError(f"page {n}, {key}: review {reason}")
            lines.append(value.strip())
        if lines[0] in seen or len(set(lines)) != len(lines):
            raise ValueError(f"page {n}: repeated scene or duplicate line")
        seen.add(lines[0])
        prompt = (
            "制作一页横版工业方案演示图，白底、深蓝标题、青色细线。"
            "第一行作标题，第二行说明痛点。中间用三段图示依次呈现数据、分析和人工复核，"
            "底部放最后一行验收方法。图标内无字。只显示以下六行原文，每行一次，禁止增补数字、标注或标志。\n"
            + "\n".join(lines)
        )
        slides.append({"slide_number": n, "prompt": prompt})
    return {"title": "工业场景试点方案", "aspect_ratio": "16:9",
            "total_slides": len(slides), "slides": slides}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        plan = compile_plan(json.loads(args.brief.read_text(encoding="utf-8-sig")))
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(plan, out, ensure_ascii=False, indent=2)
            out.write("\n")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Cannot build plan: {exc}\n")
    print(f"Created {len(plan['slides'])} slides. Review before sharing.")


if __name__ == "__main__":
    main()
