#!/usr/bin/env python3
"""Extract annual/interim report links from saved HKMA VPR HTML."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import deque
from html.parser import HTMLParser
from pathlib import Path

REPORT_PATTERNS = [
    r"年報",
    r"年度報告",
    r"周年報告",
    r"半年報",
    r"中期報告",
    r"interim\s+report",
    r"annual\s+report",
]

PERIOD_HINT_PATTERN = re.compile(r"(20\d{2}|一月|二月|三月|四月|五月|六月|七月|八月|九月|十月|十一月|十二月|q[1-4]|第[一二三四]季)", re.IGNORECASE)



class LinkParser(HTMLParser):
    def __init__(self, context_window_chunks: int = 12) -> None:
        super().__init__()
        self._current_href: str | None = None
        self._current_text: list[str] = []
        self._recent_chunks: deque[str] = deque(maxlen=context_window_chunks)
        self.links: list[dict[str, str]] = []
        self.full_text_chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            attr_map = dict(attrs)
            self._current_href = attr_map.get("href")
            self._current_text = []

    def handle_data(self, data: str) -> None:
        cleaned = " ".join(data.split())
        if not cleaned:
            return
        self._recent_chunks.append(cleaned)
        self.full_text_chunks.append(cleaned)
        if self._current_href is not None:
            self._current_text.append(cleaned)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._current_href:
            text = " ".join(self._current_text)
            self.links.append(
                {
                    "text": text,
                    "url": self._current_href,
                    "pre_context": " ".join(self._recent_chunks),
                }
            )
            self._current_href = None
            self._current_text = []


def infer_type(text: str) -> str:
    lowered = text.lower()
    if "半年" in text or "中期" in text or "interim" in lowered:
        return "半年報/中期報告"
    if "年報" in text or "年度" in text or "周年" in text or "annual" in lowered:
        return "年報/年度/周年報告"
    return "其他"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", required=True, help="Path to saved HTML file")
    parser.add_argument("--bank", required=True, help="Primary bank keyword for output label and scope checks")
    parser.add_argument(
        "--bank-alias",
        action="append",
        default=[],
        help="Additional bank aliases for page-level bank detection (repeatable)",
    )
    parser.add_argument(
        "--strict-bank-match",
        action="store_true",
        help="Require bank keyword to appear in each link text/url instead of page-level scope",
    )
    parser.add_argument(
        "--context-window-chunks",
        type=int,
        default=12,
        help="How many nearby text chunks to keep as context before each link",
    )
    args = parser.parse_args()

    html_path = Path(args.html)
    if not html_path.exists():
        print(f"ERROR: file not found: {html_path}", file=sys.stderr)
        return 1

    content = html_path.read_text(encoding="utf-8", errors="ignore")
    lp = LinkParser(context_window_chunks=max(4, args.context_window_chunks))
    lp.feed(content)

    pattern = re.compile("|".join(REPORT_PATTERNS), re.IGNORECASE)

    full_text = " ".join(lp.full_text_chunks).lower()
    bank_terms = [args.bank.lower(), *[a.lower() for a in args.bank_alias]]
    bank_terms = [b for b in bank_terms if b]
    page_has_bank = any(term in full_text for term in bank_terms)
    if not page_has_bank:
        print(
            f"WARNING: none of bank terms {bank_terms} found in page text; continuing with loose matching.",
            file=sys.stderr,
        )

    writer = csv.writer(sys.stdout)
    writer.writerow(["bank", "report_type", "link_text", "url", "matched_by"])

    for item in lp.links:
        text = item["text"]
        href = item["url"]
        context = item["pre_context"]
        combined = f"{context} {text}"

        if args.strict_bank_match:
            link_text = text.lower()
            link_href = href.lower()
            if not any(term in link_text or term in link_href for term in bank_terms):
                continue
        if not pattern.search(combined):
            continue

        matched_by = "context" if pattern.search(context) and not pattern.search(text) else "text"
        if matched_by == "context" and not PERIOD_HINT_PATTERN.search(text):
            continue
        writer.writerow([args.bank, infer_type(combined), text, href, matched_by])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
