"""Build an auditable sample from official page text accessed for this prototype.

The live HTTPX collector cannot resolve DNS in the current environment. These
short excerpts were read from the linked Microsoft pages using the browser
research tool and passed through the same deterministic leadership parser.
No HTTP status is asserted for browser-retrieved content.
"""
from datetime import datetime, timezone
from pathlib import Path

from .cli import export
from .collector import extract_company_claims, extract_governance_relationship, extract_leadership, extract_organizational_units, stable_id
from .models import Claim, Company, RunSummary, Source


LEADERSHIP_URL = "https://news.microsoft.com/source/leadership/"
ANNUAL_REPORT_URL = "https://www.microsoft.com/investor/reports/ar26/"
LOCATIONS_URL = "https://www.microsoft.com/en-us/about/office-locations"
GOVERNANCE_URL = "https://www.microsoft.com/en-us/corporate-responsibility/reporting-governance"

# Text excerpts transcribed from the official Microsoft leadership page, whose
# Executive Officers list was visible when the source was accessed.
LEADERSHIP_EXCERPT = (
    "Executive Officers Satya Nadella Chairman and Chief Executive Officer "
    "Brad Smith Vice Chair and President "
    "Amy Hood Executive Vice President and Chief Financial Officer "
    "Judson Althoff CEO, Microsoft Commercial Business "
    "Amy Coleman Executive Vice President and Chief People Officer "
    "Takeshi Numoto Executive Vice President and Chief Marketing Officer "
    "Board Members"
)
ANNUAL_REPORT_EXCERPT = (
    "Microsoft 2026 Annual Report. DIRECTORS AND EXECUTIVE OFFICERS OF "
    "MICROSOFT CORPORATION. Investor Relations. Microsoft Corporation. "
    "One Microsoft Way. Redmond, Washington 98052-6399. Our two new reporting "
    "segments: Agents and Infra and Devices and Consumer."
)
LOCATIONS_EXCERPT = (
    "Microsoft’s global headquarters are located in Redmond, Washington."
)
GOVERNANCE_EXCERPT = (
    "The leaders of our commitments report directly to Microsoft President and Vice Chair, Brad Smith, "
    "who sits on our Senior Leadership Team and reports directly to Chairman and CEO, Satya Nadella."
)


def generate(output_dir: Path) -> dict:
    started = datetime.now(timezone.utc)
    company_id = stable_id("company", "microsoft.com")
    source_specs = [
        (LEADERSHIP_URL, "official_leadership", "Microsoft News", "Leadership - Source"),
        (ANNUAL_REPORT_URL, "annual_report", "Microsoft Investor Relations", "Microsoft Annual Report 2026"),
        (LOCATIONS_URL, "official_company_profile", "Microsoft", "Microsoft Office Locations | About Microsoft"),
        (GOVERNANCE_URL, "official_governance", "Microsoft Corporate Responsibility", "Responsible Corporate Reporting and Governance"),
    ]
    sources = []
    source_ids = {}
    for url, source_type, publisher, title in source_specs:
        sid = stable_id("source", url)
        source_ids[url] = sid
        sources.append(Source(source_id=sid, url=url, source_type=source_type,
            publisher=publisher, page_title=title, extraction_status="processed",
            retrieval_method="browser_research_snapshot", http_status=None))

    leadership_source = source_ids[LEADERSHIP_URL]
    current_leadership = extract_leadership(LEADERSHIP_EXCERPT, leadership_source, company_id)
    leadership = list(current_leadership)
    annual_source = source_ids[ANNUAL_REPORT_URL]
    company_facts, claims = extract_company_claims(ANNUAL_REPORT_EXCERPT, annual_source, company_id)
    units = extract_organizational_units(ANNUAL_REPORT_EXCERPT, annual_source, company_id)
    claims.extend(Claim(
        claim_id=stable_id("claim", f"{unit.unit_id}|name|{annual_source}"),
        subject_id=unit.unit_id, predicate="organizational_unit", object_value=unit.name,
        source_id=annual_source,
        evidence_excerpt="reporting segments: Agents and Infra and Devices and Consumer")
        for unit in units)
    governance_source = source_ids[GOVERNANCE_URL]
    governance_people, relationships, governance_claims = extract_governance_relationship(
        GOVERNANCE_EXCERPT, governance_source, company_id)
    leadership.extend(governance_people)
    claims.extend(governance_claims)
    hq_facts, hq_claims = extract_company_claims(LOCATIONS_EXCERPT, source_ids[LOCATIONS_URL], company_id)
    company_facts.update(hq_facts)
    claims.extend(hq_claims)
    company = Company(company_id=company_id, official_name=company_facts.get("official_name", "Microsoft Corporation"),
        aliases=["Microsoft", "Microsoft Corp."], official_domain="microsoft.com",
        headquarters=company_facts.get("headquarters"), source_ids=[annual_source, source_ids[LOCATIONS_URL], governance_source])
    for person in current_leadership:
        claims.append(Claim(
            claim_id=stable_id("claim", f"{person.entity_id}|job_title|{person.job_title}|{leadership_source}"),
            subject_id=person.entity_id, predicate="job_title", object_value=person.job_title,
            source_id=leadership_source,
            evidence_excerpt=f"{person.full_name} {person.job_title}"))

    ended = datetime.now(timezone.utc)
    summary = RunSummary(
        target_company=company.official_name,
        started_at=started,
        ended_at=ended,
        sources_discovered=len(sources),
        sources_processed=len(sources),
        records_extracted=1 + len(leadership) + len(units) + len(relationships),
        claims_verified=0,
        claims_requiring_review=len(claims),
        errors=["Direct HTTPX collection was unavailable because this environment could not resolve Microsoft hosts (DNS error)."],
        error_count=1,
        warnings=["Source pages were accessed through browser research and their visible excerpts were processed; this sample does not validate direct HTTPX connectivity."],
        warning_count=1,
        coverage_limitations=[
            "Only visible excerpts from the Microsoft leadership page, FY2026 annual report, and office locations page were processed.",
            "No publication date was available in the leadership page excerpt; roles are observed, not independently verified.",
            "Industry and subsidiaries were left empty when not extracted from these excerpts.",
            "HTTP status is null because browser access did not expose a source HTTP status to the collector.",
        ],
    )
    export(output_dir, company, leadership, units, relationships, sources, claims, summary)
    return summary


if __name__ == "__main__":
    generate(Path("output") / "sample" / "microsoft")
