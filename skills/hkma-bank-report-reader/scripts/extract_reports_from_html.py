#!/usr/bin/env python3
"""Extract annual/interim report links from saved HKMA VPR HTML."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

REPORT_PATTERNS = [
    r"年報",
    r"年度報告",
    r"半年報",
    r"中期報告",
    r"annual\s+report",
    r"interim\s+report",
]


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._current_href: str | None = None
        self._current_text: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            attr_map = dict(attrs)
            self._current_href = attr_map.get("href")
            self._current_text = []

    def handle_data(self, data: str) -> None:
        if self._current_href is not None:
            self._current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._current_href:
            text = " ".join("".join(self._current_text).split())
            self.links.append((text, self._current_href))
            self._current_href = None
            self._current_text = []


def infer_type(text: str) -> str:
    lowered = text.lower()
    if "半年" in text or "中期" in text or "interim" in lowered:
        return "半年報/中期報告"
    if "年報" in text or "年度" in text or "annual" in lowered:
        return "年報/年度報告"
    return "其他"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", required=True, help="Path to saved HTML file")
    parser.add_argument("--bank", required=True, help="Bank keyword to filter")
    args = parser.parse_args()

    html_path = Path(args.html)
    if not html_path.exists():
        print(f"ERROR: file not found: {html_path}", file=sys.stderr)
        return 1

    content = html_path.read_text(encoding="utf-8", errors="ignore")
    lp = LinkParser()
    lp.feed(content)

    pattern = re.compile("|".join(REPORT_PATTERNS), re.IGNORECASE)

    writer = csv.writer(sys.stdout)
    writer.writerow(["bank", "report_type", "link_text", "url"])

    bank_kw = args.bank.lower()
    for text, href in lp.links:
        if not text:
            continue
        if bank_kw not in text.lower() and bank_kw not in href.lower():
            continue
        if not pattern.search(text):
            continue
        writer.writerow([args.bank, infer_type(text), text, href])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
