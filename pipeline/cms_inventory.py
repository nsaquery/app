#!/usr/bin/env python3
"""
CMS IDR dataset inventory scraper.

Scrapes the official CMS Federal Independent Dispute Resolution reports page
and catalogs every available Public Use File (PUF), supplemental table,
background document, codebook/data dictionary, and related report into a
source manifest JSON file.

Usage:
    python3 pipeline/cms_inventory.py \
        --page https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports \
        --out manifests/sources.json

Outputs:
    manifests/sources.json  -- catalog of source files (URL, description, format, release metadata)
"""

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests

CMS_PAGE = (
    "https://www.cms.gov/initiatives/no-surprise-billing/"
    "overview/policies-resources/independent-dispute-resolution-reports"
)

# Patterns for recognizing CMS file types.
EXT_PATTERNS = {
    "zip": r"\.zip($|\?)",
    "xlsx": r"\.xlsx($|\?)",
    "xls": r"\.xls($|\?)",
    "csv": r"\.csv($|\?)",
    "pdf": r"\.pdf($|\?)",
}

# Keywords that signal an IDR-related file vs generic navigation.
IDR_KEYWORDS = ("federal-idr", "idr-puf", "puf", "independent dispute", "no-surprise")


def fetch_page(url):
    headers = {"User-Agent": "nsaquery-idr-project-coordinator/1.0 (research; contact via website)"}
    resp = requests.get(url, headers=headers, timeout=60)
    resp.raise_for_status()
    return resp.text


def extract_links(html, base_url):
    """Return list of (description, absolute_url) for IDR-related links."""
    links = []
    seen = set()
    # Match <a href="...">...text...</a>
    pattern = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S)
    for m in pattern.finditer(html):
        href = urljoin(base_url, m.group(1))
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(2))).strip()
        candidate = (href + " " + text).lower()
        if not any(k in candidate for k in IDR_KEYWORDS):
            continue
        key = (href, text)
        if key in seen:
            continue
        seen.add(key)
        links.append((text, href))
    return links


def classify(text, href):
    """Classify link into a dataset/document category."""
    combo = (text + " " + href).lower()
    if any(ext in combo for ext in (".zip", ".xlsx", ".xls")):
        fmt = "spreadsheet" if any(e in combo for e in (".xlsx", ".xls")) else "archive"
    elif ".csv" in combo:
        fmt = "csv"
    elif ".pdf" in combo:
        fmt = "pdf"
    else:
        fmt = "webpage"

    if "puf" in combo:
        cat = "PUF"
    elif "supplemental" in combo:
        cat = "Supplemental Tables"
    elif "background" in combo:
        cat = "Background Document"
    elif "dictionary" in combo:
        cat = "Data Dictionary"
    elif "general information" in combo or "disclaimer" in combo:
        cat = "Documentation"
    elif "report" in combo:
        cat = "Report"
    else:
        cat = "Other"

    # Heuristic release period extraction from description, e.g. "2025 Q3"
    m = re.search(r"\b(20\d{2})\s+(Q[1-4])\b", text)
    if m:
        release_period = f"{m.group(1)} {m.group(2)}"
    else:
        release_period = None

    return fmt, cat, release_period


def build_manifest(html, base_url):
    now = datetime.now(timezone.utc).isoformat()
    raw_links = extract_links(html, base_url)
    entries = []
    for text, href in raw_links:
        fmt, cat, release_period = classify(text, href)
        entries.append({
            "description": text,
            "url": href,
            "format": fmt,
            "category": cat,
            "release_period": release_period,
            "retrieved_utc": now,
        })
    manifest = {
        "source_page": base_url,
        "generated_utc": now,
        "description": "Catalog of CMS Federal IDR Public Use Files and documentation.",
        "total_entries": len(entries),
        "entries": entries,
    }
    return manifest


def main():
    ap = argparse.ArgumentParser(description="Inventory CMS IDR datasets.")
    ap.add_argument("--page", default=CMS_PAGE, help="CMS page URL to scrape.")
    ap.add_argument("--out", default="manifests/sources.json", help="Output manifest path.")
    args = ap.parse_args()

    html = fetch_page(args.page)
    manifest = build_manifest(html, args.page)

    import os
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"Catalogued {manifest['total_entries']} IDR-related files from {args.page}")
    print(f"Manifest written to {args.out}")
    # Print a compact summary table.
    for e in manifest["entries"]:
        print(f"  [{e['category']:20s}] {e['release_period'] or '-':10s} {e['format']:10s} {e['description'][:70]} | {e['url']}")


if __name__ == "__main__":
    main()
