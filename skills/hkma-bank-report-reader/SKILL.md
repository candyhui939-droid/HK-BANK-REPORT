---
name: hkma-bank-report-reader
description: Retrieve Hong Kong bank annual and interim report links from the HKMA VPR register page (https://vpr.hkma.gov.hk/chi/regulatory-resources/registers/register-of-ais-and-lros/). Use when the user asks to look up a Hong Kong authorized institution by Traditional Chinese name (for example 招商永隆銀行), then extract 年報/年度報告 and 半年報/中期報告 links and summarize findings.
---

# HKMA Bank Report Reader

## Overview

Use this skill to find financial report links for Hong Kong banks from the HKMA VPR register, with Traditional Chinese search terms as the default.

## Workflow

1. Open `https://vpr.hkma.gov.hk/chi/regulatory-resources/registers/register-of-ais-and-lros/`.
2. Search using the bank's Traditional Chinese legal name first.
   - Preferred query for CMB Wing Lung Bank: `招商永隆銀行`.
   - Test query for Bank of China (Hong Kong): `中銀香港` or `中國銀行(香港)有限公司`.
   - If no result appears, try alternate Traditional Chinese aliases listed in `references/bank-name-keywords.md`.
3. Open the bank detail/result page and collect links that indicate reports, prioritizing:
   - `年報` / `年度報告` (annual report)
   - `半年報` / `中期報告` (interim report)
4. Return a structured summary:
   - Bank name used for search
   - Found report type (annual/interim)
   - Year/period (if shown)
   - Direct link URL
   - Notes when a report type is missing

## Output Format

Use a compact table:

| 銀行 | 報告類型 | 年度/期間 | 連結 |
|---|---|---|---|
| 招商永隆銀行 | 年報 | 2024 | https://... |
| 招商永隆銀行 | 半年報 | 2025 上半年 | https://... |

If no links are found, explicitly state:
- search keyword used,
- pages checked,
- that no annual/interim report link was exposed in current results.

## Local Parsing Helper (Optional)

If raw HTML is available locally (saved page source), use:

```bash
python3 scripts/extract_reports_from_html.py --html <saved.html> --bank "中銀香港" --bank-alias "中國銀行(香港)有限公司"
```

This helper extracts links whose text contains report keywords and prints CSV rows.
