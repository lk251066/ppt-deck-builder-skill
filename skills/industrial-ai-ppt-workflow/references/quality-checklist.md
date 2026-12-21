# Quality Checklist

## Deck Review Setup

- Build review contact sheets for the whole deck before final delivery.
- Review the full deck once in contact-sheet view.
- Review dense or risky slides again at full size.
- Do not package before this review is complete.

## Visual Pass

- Title is the strongest text on the page.
- Reading order is obvious from top to bottom.
- Text sits on stable cards or bars, not on noisy backgrounds.
- Page style matches the chosen visual direction.
- The page still feels client-facing, not like a poster.

## Text Pass

- Every approved line appears once.
- No missing words, duplicate words, or wrong characters.
- No English, digits, percentage signs, or filler labels unless explicitly approved.
- No text appears inside diagrams unless it is part of the approved lines.
- `AI` and `Excel` are not broken or replaced.
- Output strips use the exact approved wording.

## Scene Logic Pass

- The page still reads as an AI landing scene, not a generic platform poster.
- Technical implementation is visible, not just value slogans.
- Effect wording is concrete but not overloaded with metrics.
- The page fits the agreed deck sequence.

## Output Pass

- The image exists in the target output directory.
- The resolution is correct for `16:9` delivery.
- The slide number matches the prompt plan.
- The final `.pptx` includes the updated page.

## Repair Policy

- If one page fails, rerun only that page.
- If two or more pages fail for the same reason, fix the shared prompt pattern first.
- If the title or main body text is unreadable, do not accept the page even if the overall art direction looks good.
- If review finds wording drift, repeated text, or wrong output strips, repair the prompt before repackaging.
