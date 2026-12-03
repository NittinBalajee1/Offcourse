"""Historical capture discovery for already-known public source URLs."""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

import httpx

LOG = logging.getLogger(__name__)
CDX_URL = "https://web.archive.org/cdx/search/cdx"


def load_urls(path: Path) -> list[str]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(rows, dict):
        rows = rows.get("sources", [])
    return list(dict.fromkeys(row["url"] for row in rows if row.get("url")))


def captures_for_url(client: httpx.Client, url: str, limit: int = 100) -> list[dict[str, Any]]:
    response = client.get(CDX_URL, params={
        "url": url,
        "output": "json",
        "fl": "timestamp,original,statuscode,mimetype,digest",
        "filter": ["statuscode:200", "mimetype:text/html"],
        "collapse": "digest",
        "showResumeKey": "false",
        "limit": limit,
    })
    response.raise_for_status()
    rows = response.json()
    if not rows:
        return []
    headers = rows[0]
    return [dict(zip(headers, row)) for row in rows[1:] if isinstance(row, list) and len(row) == len(headers)]


def lookup_history(urls: list[str], timeout: float = 20.0) -> dict[str, Any]:
    results = []
    errors = []
    with httpx.Client(timeout=timeout, follow_redirects=True,
                      headers={"User-Agent": "OffcourseOSINT/0.1 (public historical-source research)"}) as client:
        for index, url in enumerate(urls):
            if index:
                time.sleep(1.0)
            try:
                captures = captures_for_url(client, url)
                results.append({
                    "source_url": url,
                    "capture_count_returned": len(captures),
                    "captures": [{**row, "archive_url": f"https://web.archive.org/web/{row['timestamp']}id_/{row['original']}"} for row in captures],
                })
            except (httpx.HTTPError, ValueError, json.JSONDecodeError) as exc:
                errors.append({"source_url": url, "error": str(exc)})
                results.append({"source_url": url, "capture_count_returned": 0, "captures": [], "lookup_error": str(exc)})
    return {
        "provider": "Internet Archive Wayback Machine CDX API",
        "provider_url": CDX_URL,
        "source_url_count": len(urls),
        "lookup_error_count": len(errors),
        "errors": errors,
        "limitations": [
            "Only pages captured by the Internet Archive are returned; no result does not mean the page never existed.",
            "Archived pages are historical snapshots and must not be treated as current facts.",
            "This command lists capture metadata and links; it does not download archived page bodies.",
        ],
        "results": results,
    }


def run_history(input_file: Path, output_file: Path, timeout: float = 20.0) -> dict[str, Any]:
    report = lookup_history(load_urls(input_file), timeout=timeout)
    report["input_file"] = str(input_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report
