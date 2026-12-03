"""Lookup Norwegian legal entities in Brønnøysund's official open-data API."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import httpx

from .gleif import load_entity_names

API_URL = "https://data.brreg.no/enhetsregisteret/api/enheter"
MEDIA_TYPE = "application/vnd.brreg.enhetsregisteret.enhet.v2+json"


def _normalize(value: str | None) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (value or "").casefold()).split())


def _address(row: dict[str, Any], field: str) -> str | None:
    address = row.get(field) or {}
    parts = [str(part).strip() for part in address.get("adresse", []) if str(part).strip()]
    postal = " ".join(str(address.get(key, "")).strip() for key in ("postnummer", "poststed") if address.get(key))
    if postal:
        parts.append(postal)
    if address.get("land"):
        parts.append(str(address["land"]))
    return ", ".join(parts) or None


def _record(row: dict[str, Any], requested_name: str) -> dict[str, Any]:
    legal_form = row.get("organisasjonsform") or {}
    industry = row.get("naeringskode1") or {}
    number = row.get("organisasjonsnummer")
    return {
        "name": row.get("navn"),
        "organisation_number": number,
        "organisation_form": legal_form.get("beskrivelse"),
        "status": "deleted" if row.get("slettedato") else "not_marked_deleted_in_response",
        "registered_date": row.get("registreringsdatoEnhetsregisteret"),
        "founded_date": row.get("stiftelsesdato"),
        "business_address": _address(row, "forretningsadresse"),
        "postal_address": _address(row, "postadresse"),
        "website": row.get("hjemmeside"),
        "industry_code": industry.get("kode"),
        "industry_description": industry.get("beskrivelse"),
        "exact_normalized_name_match": _normalize(requested_name) == _normalize(row.get("navn")),
        "source": "Brønnøysund Register Centre Open Data API",
        "source_url": f"https://virksomhet.brreg.no/en/oppslag/enheter/{number}" if number else None,
        "verification_status": "official_registry_observation; group relationship not established",
    }


def lookup_entities(entities: list[dict[str, Any]], timeout: float = 15.0) -> dict[str, Any]:
    norway = [entity for entity in entities if any(
        country.casefold() in {"norway", "norge", "no"}
        for country in entity.get("jurisdictions", [])
    )]
    results = []
    errors = []
    with httpx.Client(timeout=timeout, follow_redirects=True, headers={
        "Accept": f"{MEDIA_TYPE}, application/json",
        "User-Agent": "OffcourseOSINT/0.1 (public corporate research)",
    }) as client:
        for index, entity in enumerate(norway):
            if index:
                time.sleep(0.25)
            try:
                response = client.get(API_URL, params={"navn": entity["name"], "size": 20})
                response.raise_for_status()
                payload = response.json()
                rows = (payload.get("_embedded") or {}).get("enheter", [])
                candidates = [_record(row, entity["name"]) for row in rows]
                exact_matches = [item for item in candidates if item["exact_normalized_name_match"]]
                results.append({
                    "input_name": entity["name"],
                    "input_files": entity.get("input_files", []),
                    "search_result_count": len(candidates),
                    "fuzzy_candidate_count": len(candidates) - len(exact_matches),
                    "exact_name_match_count": len(exact_matches),
                    "exact_matches": exact_matches,
                })
            except (httpx.HTTPError, ValueError, json.JSONDecodeError) as exc:
                message = f"{entity['name']}: {exc}"
                errors.append(message)
                results.append({
                    "input_name": entity["name"],
                    "input_files": entity.get("input_files", []),
                    "search_result_count": 0,
                    "fuzzy_candidate_count": 0,
                    "exact_name_match_count": 0,
                    "exact_matches": [],
                    "error": str(exc),
                })
    return {
        "provider": "Brønnøysund Register Centre Open Data API",
        "provider_url": API_URL,
        "api_key_required": False,
        "input_norwegian_entity_count": len(norway),
        "lookup_error_count": len(errors),
        "errors": errors,
        "limitations": [
            "Searches Norway's Central Coordinating Register for Legal Entities only.",
            "A registry observation does not establish Microsoft group ownership.",
            "Name searches can return similarly named entities; review exact-name matches and identifiers.",
        ],
        "results": results,
    }


def run_lookup(input_dir: Path, output_file: Path, timeout: float = 15.0) -> dict[str, Any]:
    inputs = [input_dir / "subsidiaries_from_fy26_10k.json",
              input_dir / "human_rights_report_entities_fy25.json"]
    entities = load_entity_names(inputs)
    report = lookup_entities(entities, timeout)
    report["input_files"] = [str(path) for path in inputs if path.exists()]
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report
