"""Optional company-name searches using the authenticated OpenCorporates API."""
from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any

import httpx

from .gleif import load_entity_names

LOG = logging.getLogger(__name__)
SEARCH_URL = "https://api.opencorporates.com/v0.4/companies/search"


def normalize_name(value: str | None) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (value or "").casefold()).split())


def country_match(jurisdiction_code: str | None, expected: list[str]) -> bool | None:
    if not jurisdiction_code or not expected:
        return None
    codes = {"united states": "us", "united kingdom": "gb", "ireland": "ie",
             "canada": "ca", "australia": "au", "singapore": "sg", "norway": "no"}
    prefixes = {codes.get(country.casefold(), country.casefold()) for country in expected}
    return any(jurisdiction_code.casefold() == p or jurisdiction_code.casefold().startswith(p + "_") for p in prefixes)


def _company(row: dict[str, Any], name: str, jurisdictions: list[str]) -> dict[str, Any]:
    raw = row.get("company", row)
    company_name = raw.get("name")
    jurisdiction_code = raw.get("jurisdiction_code")
    return {
        "name": company_name,
        "company_number": raw.get("company_number"),
        "jurisdiction_code": jurisdiction_code,
        "current_status": raw.get("current_status"),
        "company_type": raw.get("company_type"),
        "incorporation_date": raw.get("incorporation_date"),
        "dissolution_date": raw.get("dissolution_date"),
        "opencorporates_url": raw.get("opencorporates_url"),
        "exact_normalized_name_match": normalize_name(name) == normalize_name(company_name),
        "jurisdiction_match": country_match(jurisdiction_code, jurisdictions),
        "source": "OpenCorporates; follow its linked registry source for confirmation",
    }


def search_entity(client: httpx.Client, name: str, jurisdictions: list[str]) -> list[dict[str, Any]]:
    response = client.get(SEARCH_URL, params={"q": name, "per_page": 20})
    response.raise_for_status()
    payload = response.json()
    rows = payload.get("results", {}).get("companies", [])
    candidates = [_company(row, name, jurisdictions) for row in rows]
    return sorted(candidates, key=lambda item: (
        item["exact_normalized_name_match"], item["jurisdiction_match"] is True
    ), reverse=True)


def lookup_entities(entities: list[dict[str, Any]], api_token: str, timeout: float = 20.0) -> dict[str, Any]:
    results = []
    errors = []
    with httpx.Client(timeout=timeout, follow_redirects=True,
                      headers={"X-API-TOKEN": api_token, "Accept": "application/json",
                               "User-Agent": "OffcourseOSINT/0.1 (public corporate research)"}) as client:
        for index, entity in enumerate(entities):
            if index:
                time.sleep(0.25)  # Stay below the provider's stated 5 requests/second ceiling.
            try:
                candidates = search_entity(client, entity["name"], entity.get("jurisdictions", []))
                exact = [c for c in candidates if c["exact_normalized_name_match"]]
                exact_local = [c for c in exact if c["jurisdiction_match"] is True]
                results.append({
                    "input_name": entity["name"],
                    "input_files": entity["input_files"],
                    "expected_jurisdictions": entity.get("jurisdictions", []),
                    "candidate_count": len(candidates),
                    "exact_name_candidate_count": len(exact),
                    "exact_name_and_jurisdiction_candidate_count": len(exact_local),
                    "match_status": "exact_name_and_jurisdiction_candidates" if exact_local else "review_candidates" if candidates else "no_candidates_returned",
                    "verification_status": "requires_registry_review",
                    "candidates": candidates,
                })
            except (httpx.HTTPError, ValueError, json.JSONDecodeError) as exc:
                errors.append({"input_name": entity["name"], "error": str(exc)})
                results.append({"input_name": entity["name"], "input_files": entity["input_files"],
                                "match_status": "lookup_error", "verification_status": "requires_review",
                                "candidate_count": 0, "candidates": [], "error": str(exc)})
    return {
        "provider": "OpenCorporates API",
        "provider_url": SEARCH_URL,
        "input_entity_count": len(entities),
        "lookup_error_count": len(errors),
        "errors": errors,
        "limitations": [
            "An OpenCorporates result is a discovery lead; its linked government registry is the source to confirm legal status.",
            "Name search can return branches and similarly named companies; exact-name and jurisdiction checks are included but still require review.",
            "Use is subject to the API plan, API terms, attribution, and any applicable database licence.",
        ],
        "results": results,
    }


def run_lookup(input_dir: Path, output_file: Path, timeout: float = 20.0,
               api_token: str | None = None) -> dict[str, Any]:
    token = api_token or os.environ.get("OPEN_CORPORATES_API_TOKEN")
    if not token:
        raise ValueError("Set OPEN_CORPORATES_API_TOKEN in your environment; do not put the token in project files.")
    inputs = [input_dir / "subsidiaries_from_fy26_10k.json",
              input_dir / "human_rights_report_entities_fy25.json"]
    entities = load_entity_names(inputs)
    report = lookup_entities(entities, token, timeout=timeout)
    report["input_files"] = [str(path) for path in inputs if path.exists()]
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report
