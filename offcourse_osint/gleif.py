"""Optional, keyless GLEIF lookup for legal entities already in the dataset."""
from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Any

import httpx

LOG = logging.getLogger(__name__)
GLEIF_API = "https://api.gleif.org/api/v1/lei-records"


def load_entity_names(paths: list[Path]) -> list[dict[str, str]]:
    """Load and deduplicate legal-entity names from our two Microsoft extracts."""
    entities: dict[str, dict[str, str]] = {}
    for path in paths:
        if not path.exists():
            LOG.warning("Entity input file not found: %s", path)
            continue
        document = json.loads(path.read_text(encoding="utf-8"))
        rows = document.get("subsidiaries", document.get("entities", []))
        for row in rows:
            name = row.get("legal_name") or row.get("name")
            if not name or row.get("entity_category") == "parent":
                continue
            key = " ".join(name.casefold().split())
            jurisdiction = row.get("jurisdiction") or row.get("country")
            item = entities.setdefault(key, {"name": name, "input_files": [], "jurisdictions": []})
            if path.name not in item["input_files"]:
                item["input_files"].append(path.name)
            if jurisdiction and jurisdiction not in item["jurisdictions"]:
                item["jurisdictions"].append(jurisdiction)
    return list(entities.values())


def _candidate(data: dict[str, Any]) -> dict[str, Any]:
    attrs = data.get("attributes", {})
    entity = attrs.get("entity", {})
    registration = attrs.get("registration", {})
    legal_name = entity.get("legalName", {})
    legal_address = entity.get("legalAddress", {})
    return {
        "lei": attrs.get("lei") or data.get("id"),
        "legal_name": legal_name.get("name"),
        "country": legal_address.get("country"),
        "registration_status": registration.get("status"),
        "initial_registration_date": registration.get("initialRegistrationDate"),
        "last_update_date": registration.get("lastUpdateDate"),
        "gleif_record_url": f"https://search.gleif.org/#/record/{attrs.get('lei') or data.get('id')}",
    }


def _normalize_name(value: str | None) -> str:
    """Normalize casing and punctuation while preserving meaningful words."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (value or "").casefold()).split())


COUNTRY_CODES = {
    "united states": "US", "united kingdom": "GB", "ireland": "IE",
    "canada": "CA", "australia": "AU", "singapore": "SG", "norway": "NO",
}


def _assess_candidates(name: str, jurisdictions: list[str], candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    expected_codes = {COUNTRY_CODES.get(value.casefold(), value.upper()) for value in jurisdictions}
    for candidate in candidates:
        exact = _normalize_name(name) == _normalize_name(candidate.get("legal_name"))
        country_matches = not expected_codes or candidate.get("country") in expected_codes
        candidate["exact_name_match"] = exact
        candidate["jurisdiction_match"] = country_matches
        candidate["candidate_assessment"] = (
            "exact_name_and_jurisdiction" if exact and country_matches else
            "exact_name_check_jurisdiction" if exact else
            "name_search_candidate_only"
        )
    return sorted(candidates, key=lambda row: (
        row["exact_name_match"], row["jurisdiction_match"], row.get("registration_status") == "ISSUED"
    ), reverse=True)


def lookup_name(client: httpx.Client, name: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search the public GLEIF API; results are candidates, never auto-verified matches."""
    response = client.get(GLEIF_API, params={
        "filter[entity.legalName]": name,
        "page[size]": limit,
    })
    response.raise_for_status()
    payload = response.json()
    return [_candidate(row) for row in payload.get("data", [])]


def lookup_entities(entities: list[dict[str, str]], timeout: float = 15.0) -> dict[str, Any]:
    results = []
    errors = []
    with httpx.Client(timeout=timeout, follow_redirects=True,
                      headers={"Accept": "application/vnd.api+json", "User-Agent": "OffcourseOSINT/0.1 (public corporate research)"}) as client:
        for index, entity in enumerate(entities):
            if index:
                time.sleep(0.25)
            try:
                candidates = _assess_candidates(
                    entity["name"], entity.get("jurisdictions", []), lookup_name(client, entity["name"]))
                exact = [row for row in candidates if row["exact_name_match"]]
                exact_in_jurisdiction = [row for row in exact if row["jurisdiction_match"]]
                status = (
                    "exact_name_and_jurisdiction_match" if exact_in_jurisdiction else
                    "exact_name_match_country_needs_review" if exact else
                    "fuzzy_candidates_only" if candidates else
                    "no_lei_match_found"
                )
                results.append({
                    "input_name": entity["name"],
                    "input_files": entity["input_files"],
                    "expected_jurisdictions": entity.get("jurisdictions", []),
                    "match_status": status,
                    "verification_status": "requires_review",
                    "candidate_count": len(candidates),
                    "exact_name_candidate_count": len(exact),
                    "candidates": candidates,
                })
            except (httpx.HTTPError, ValueError, json.JSONDecodeError) as exc:
                message = f"{entity['name']}: {exc}"
                errors.append(message)
                results.append({
                    "input_name": entity["name"],
                    "input_files": entity["input_files"],
                    "expected_jurisdictions": entity.get("jurisdictions", []),
                    "match_status": "lookup_error",
                    "verification_status": "requires_review",
                    "candidate_count": 0,
                    "exact_name_candidate_count": 0,
                    "candidates": [],
                    "error": str(exc),
                })
    return {
        "provider": "GLEIF public LEI API",
        "provider_url": GLEIF_API,
        "api_key_required": False,
        "input_entity_count": len(entities),
        "lookups_succeeded": len(entities) - len(errors),
        "lookup_error_count": len(errors),
        "errors": errors,
        "limitations": [
            "GLEIF covers legal entities with LEI records, not every company worldwide.",
            "Search results are candidate matches only; names, jurisdictions, and identifiers need review.",
            "Fuzzy name-search results are labeled separately from exact normalized-name and jurisdiction matches.",
            "A missing result does not mean the entity does not exist.",
            "This lookup does not yet retrieve or assert parent-child relationships.",
        ],
        "results": results,
    }


def run_lookup(input_dir: Path, output_dir: Path, timeout: float = 15.0) -> dict[str, Any]:
    inputs = [input_dir / "subsidiaries_from_fy26_10k.json",
              input_dir / "human_rights_report_entities_fy25.json"]
    entities = load_entity_names(inputs)
    report = lookup_entities(entities, timeout=timeout)
    report["input_files"] = [str(path) for path in inputs if path.exists()]
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "gleif_matches.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report
