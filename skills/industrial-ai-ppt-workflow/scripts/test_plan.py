import json
import unittest
from pathlib import Path

from plan import compile_plan


class PlanTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "examples/scenes.json"
        self.rows = json.loads(path.read_text(encoding="utf-8"))

    def test_example(self):
        plan = compile_plan(self.rows)
        self.assertEqual(plan["total_slides"], 2)
        self.assertEqual([s["slide_number"] for s in plan["slides"]], [1, 2])
        for row, slide in zip(self.rows, plan["slides"]):
            self.assertEqual(slide["prompt"].splitlines()[1:], list(row.values()))

    def test_invalid_shapes(self):
        for data in ([], {}, [None], [{}], self.rows * 2, [dict(self.rows[0], extra="x")]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                compile_plan(data)

    def test_review_flags(self):
        for value in ("", None, "a\nb", "90％", "百分之九十", "示例有限公司",
                      "https://example.org", "foo@example.org", "/home/example"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                compile_plan([dict(self.rows[0], review=value)])


if __name__ == "__main__":
    unittest.main()
