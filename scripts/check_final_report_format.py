"""Check a built report PDF against the CSE 291A final-report format.

Checks: letter page size, total pages, body pages before the References
heading within 4-6, every text span inside a 7in x 9in box, dominant body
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

import pymupdf

PT_PER_IN = 72.0
BOX_W_IN, BOX_H_IN = 7.0, 9.0
MIN_BODY, MAX_BODY = 4, 6
TOLERANCE_IN = 0.05
FOOTER_BAND_PT = 72.0


def page_text_geometry(page: pymupdf.Page, index: int):
    """Return (bbox in points, font-size counter, raw text, page number seen).

    Span boxes come from the page coordinate space, so text inside embedded
    figures is measured where it is drawn. The page number is the footer span
    whose text is exactly the page index; it is reported separately and left
    out of the text block.
    """
    xs0, ys0, xs1, ys1, sizes = [], [], [], [], Counter()
    number_seen = False
    bottom = page.rect.height
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text = span["text"].strip()
                if not text:
                    continue
                x0, y0, x1, y1 = span["bbox"]
                if text == str(index) and y0 > bottom - FOOTER_BAND_PT:
                    number_seen = True
                    continue
                xs0.append(x0)
                ys0.append(y0)
                xs1.append(x1)
                ys1.append(y1)
                sizes[round(span["size"], 1)] += len(text)
    text = page.get_text()
    if not xs0:
        return None, sizes, text, number_seen
    return (min(xs0), min(ys0), max(xs1), max(ys1)), sizes, text, number_seen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    args = parser.parse_args()

    document = pymupdf.open(str(args.pdf))
    results: dict[str, object] = {"pdf": str(args.pdf), "pages": len(document)}
    failures: list[str] = []

    first = document[0].rect
    w_in, h_in = first.width / PT_PER_IN, first.height / PT_PER_IN
    results["page_size_in"] = [round(w_in, 2), round(h_in, 2)]
    if abs(w_in - 8.5) > 0.01 or abs(h_in - 11.0) > 0.01:
        failures.append(f"page size {w_in:.2f}x{h_in:.2f}in is not letter")

    references_page = None
    body_sizes: Counter = Counter()
    missing_numbers: list[int] = []
    widest = tallest = 0.0
    for index, page in enumerate(document, start=1):
        bbox, sizes, text, number_seen = page_text_geometry(page, index)
        if references_page is None and re.search(r"(?m)^References\s*$", text):
            references_page = index
        if bbox is not None:
            x0, y0, x1, y1 = bbox
            width_in = (x1 - x0) / PT_PER_IN
            height_in = (y1 - y0) / PT_PER_IN
            widest, tallest = max(widest, width_in), max(tallest, height_in)
        if references_page is None or index < references_page:
            body_sizes.update(sizes)
        if not number_seen:
            missing_numbers.append(index)

    results["references_start_page"] = references_page
    body_pages = (references_page or len(document) + 1) - 1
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
