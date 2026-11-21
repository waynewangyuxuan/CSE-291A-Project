"""Check a built report PDF against the CSE 291A final-report format.

Checks: letter page size, total pages, body pages before the References
heading within 4-6, every text block inside a 7in x 9in box, dominant body
font size 10pt, and a page number printed on every page.
Usage: python scripts/check_final_report_format.py reports/final-report.pdf
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

PT_PER_IN = 72.0
BOX_W_IN, BOX_H_IN = 7.0, 9.0
MIN_BODY, MAX_BODY = 4, 6
TOLERANCE_IN = 0.05


def page_text_geometry(page):
    """Return (bbox in points, font-size counter, raw text) for one page."""
    xs, ys, sizes = [], [], Counter()

    def visitor(text, cm, tm, font_dict, font_size):
        if not text or not text.strip():
            return
        x, y = tm[4] + cm[4], tm[5] + cm[5]
        scale = abs(tm[0]) or abs(tm[3]) or 1.0
        effective = round(font_size * scale, 1)
        xs.append(x)
        ys.append(y)
        sizes[effective] += len(text.strip())

    page.extract_text(visitor_text=visitor)
    text = page.extract_text()
    if not xs:
        return None, sizes, text
    return (min(xs), min(ys), max(xs), max(ys)), sizes, text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    args = parser.parse_args()

    reader = PdfReader(str(args.pdf))
    results: dict[str, object] = {"pdf": str(args.pdf), "pages": len(reader.pages)}
    failures: list[str] = []

    first = reader.pages[0].mediabox
    w_in, h_in = float(first.width) / PT_PER_IN, float(first.height) / PT_PER_IN
    results["page_size_in"] = [round(w_in, 2), round(h_in, 2)]
    if abs(w_in - 8.5) > 0.01 or abs(h_in - 11.0) > 0.01:
        failures.append(f"page size {w_in:.2f}x{h_in:.2f}in is not letter")

    references_page = None
    body_sizes: Counter = Counter()
    missing_numbers: list[int] = []
    widest = tallest = 0.0
    for index, page in enumerate(reader.pages, start=1):
        bbox, sizes, text = page_text_geometry(page)
        if references_page is None and re.search(r"(?m)^References\s*$", text):
            references_page = index
        if bbox is not None:
            x0, y0, x1, y1 = bbox
            width_in = (x1 - x0) / PT_PER_IN
            height_in = (y1 - y0) / PT_PER_IN
            widest, tallest = max(widest, width_in), max(tallest, height_in)
        if references_page is None or index < references_page:
            body_sizes.update(sizes)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not any(line == str(index) for line in lines):
            missing_numbers.append(index)

    results["references_start_page"] = references_page
    body_pages = (references_page or len(reader.pages) + 1) - 1
    results["body_pages_before_references"] = body_pages
    if not MIN_BODY <= body_pages <= MAX_BODY:
        failures.append(f"{body_pages} body pages before References; need {MIN_BODY}-{MAX_BODY}")

    results["text_block_in"] = [round(widest, 2), round(tallest, 2)]
    if widest > BOX_W_IN + TOLERANCE_IN or tallest > BOX_H_IN + TOLERANCE_IN:
        failures.append(f"text block {widest:.2f}x{tallest:.2f}in exceeds {BOX_W_IN}x{BOX_H_IN}in")

    dominant = body_sizes.most_common(1)[0][0] if body_sizes else None
    results["dominant_body_font_pt"] = dominant
    if dominant is None or abs(dominant - 10.0) > 0.3:
        failures.append(f"dominant body font is {dominant}pt, not 10pt")

    results["pages_without_number"] = missing_numbers
    if missing_numbers:
        failures.append(f"no page number found on pages {missing_numbers}")

    results["failures"] = failures
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for key, value in results.items():
            if key != "failures":
                print(f"{key}: {value}")
        print("FORMAT OK" if not failures else "FORMAT FAILURES:\n- " + "\n- ".join(failures))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
