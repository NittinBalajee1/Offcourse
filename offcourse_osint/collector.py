"""Bounded HTTP collection and deterministic extraction for official pages."""
import hashlib
import logging
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from .models import Claim, Company, CorporateRelationship, LeadershipRecord, OrganizationalUnit, RunSummary, Source
from .sources import CompanyIdentity, discover_sources

LOG = logging.getLogger(__name__)


def stable_id(kind: str, value: str) -> str:
    return f"{kind}_{hashlib.sha256(value.casefold().encode()).hexdigest()[:16]}"


def is_source_stale(publication_date: str | None, as_of: datetime, max_age_days: int = 365) -> bool | None:
    """Return None when a source date is unavailable, else compare its age."""
    if max_age_days < 0:
        raise ValueError("max_age_days must be non-negative")
    if not publication_date:
        return None
    try:
        published = datetime.fromisoformat(publication_date.replace("Z", "+00:00"))
    except ValueError:
        return None
    if published.tzinfo is None:
        published = published.replace(tzinfo=timezone.utc)
    if as_of.tzinfo is None:
        as_of = as_of.replace(tzinfo=timezone.utc)
    return (as_of - published).total_seconds() > max_age_days * 86400


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def flag_conflicts(claims: list[Claim]) -> None:
    """Mark all source claims for a subject/predicate pair disputed on disagreement."""
    groups = {}
    for claim in claims:
        groups.setdefault((claim.subject_id, claim.predicate), set()).add(claim.object_value.casefold())
    disputed = {key for key, values in groups.items() if len(values) > 1}
    for claim in claims:
        if (claim.subject_id, claim.predicate) in disputed:
            claim.verification_status = "disputed"


def extract_company_claims(text: str, source_id: str, company_id: str) -> tuple[dict[str, str], list[Claim]]:
    """Extract only explicit company name and headquarters statements."""
    normalized = clean_text(text)
    facts: dict[str, str] = {}
    name_match = re.search(r"(?:DIRECTORS AND EXECUTIVE OFFICERS OF\s+)([A-Z][A-Z ]+?)(?:\.|\s+Directors|\s+Executive Officers|$)", normalized)
    if name_match:
        facts["official_name"] = clean_text(name_match.group(1).title())
    hq_match = re.search(r"(?:global )?headquarters are located[^.]*?\bin\s+([A-Z][A-Za-z .'-]+?,\s*[A-Z][A-Za-z .'-]+?)(?:\s+that|\s+where|\.)", normalized, re.I)
    if hq_match:
        facts["headquarters"] = clean_text(hq_match.group(1))
    claims = [Claim(
        claim_id=stable_id("claim", f"{company_id}|{predicate}|{value}|{source_id}"),
        subject_id=company_id, predicate=predicate, object_value=value,
        source_id=source_id, evidence_excerpt=match.group(0),
    ) for predicate, value, match in (
        ("official_name", facts.get("official_name"), name_match),
        ("headquarters", facts.get("headquarters"), hq_match),
    ) if value and match]
    return facts, claims


def extract_leadership(text: str, source_id: str, company_id: str) -> list[LeadershipRecord]:
    """Parse explicitly labeled executive officer lines; board listings excluded."""
    normalized = clean_text(text)
    # Microsoft's annual report has a labeled Executive Officers section.
    # Reports mention executive officers in prose before the actual roster;
    # use the final labeled roster heading rather than the first text match.
    headings = list(re.finditer(r"(?<!AND )Executive Officers\s+", normalized, re.I))
    if not headings:
        return []
    roster_start = headings[-1].end()
    end = re.search(r"Board Members|Board Committees|Investor Relations|Directors and Executive Officers", normalized[roster_start:], re.I)
    section = normalized[roster_start:roster_start + end.start()] if end else normalized[roster_start:]
    # The report page's text representation is typically Name followed by title.
    title_re = re.compile(
        r"(?P<name>[A-Z][A-Za-z.'’-]+(?:\s+[A-Z][A-Za-z.'’-]+){1,4})\s+"
        r"(?P<title>(?:Executive Vice President and )?(?:Chairman and Chief Executive Officer|"
        r"Chief Executive Officer|Chief Financial Officer|Chief Commercial Officer|"
        r"Chief Marketing Officer|Chief Human Resources Officer|Chief People Officer|"
        r"CEO, Microsoft Commercial Business|"
        r"Vice Chair and President|President and Vice Chair))"
        r"(?P<business_unit_suffix>,?\s+Microsoft Commercial Business)?")
    records = []
    for m in title_re.finditer(section):
        name = m.group("name").strip()
        title = clean_text(m.group("title"))
        suffix = m.group("business_unit_suffix") or ""
        title = clean_text(title + suffix)
        business_unit = "Microsoft Commercial Business" if "Microsoft Commercial Business" in title else None
        # Keep source-scoped person entities separate; identical names alone do not prove identity.
        records.append(LeadershipRecord(entity_id=stable_id("person", f"{name}|{company_id}|{source_id}"), full_name=name,
            job_title=title, organization_id=company_id, business_unit=business_unit,
            source_ids=[source_id], verification_status="observed"))
    # Stable deduplication guards repeated text in navigation and body.
    return list({r.entity_id: r for r in records}.values())


def extract_organizational_units(text: str, source_id: str, company_id: str) -> list[OrganizationalUnit]:
    """Extract Microsoft FY26 reporting segments when explicitly named together."""
    if not re.search(r"reporting segments\s*:\s*Agents and Infra\s+and\s+Devices and Consumer", text, re.I):
        return []
    names = ("Agents and Infra", "Devices and Consumer")
    return [OrganizationalUnit(
        unit_id=stable_id("unit", f"{name}|{company_id}"), name=name,
        unit_type="reporting_segment", organization_id=company_id,
        source_ids=[source_id], verification_status="observed") for name in names]


def extract_governance_relationship(text: str, source_id: str, company_id: str):
    """Extract Microsoft’s explicitly stated Brad Smith → Satya Nadella relationship."""
    normalized = clean_text(text)
    match = re.search(
        r"The leaders of our commitments report directly to Microsoft President and Vice Chair, "
        r"Brad Smith, who sits on our Senior Leadership Team and reports directly to Chairman and CEO, "
        r"Satya Nadella\.", normalized, re.I)
    if not match:
        return [], [], []
    excerpt = match.group(0)
    brad_id = stable_id("person", f"Brad Smith|{company_id}|{source_id}")
    satya_id = stable_id("person", f"Satya Nadella|{company_id}|{source_id}")
    people = [
        LeadershipRecord(entity_id=brad_id, full_name="Brad Smith", job_title="President and Vice Chair",
            organization_id=company_id, source_ids=[source_id], verification_status="observed"),
        LeadershipRecord(entity_id=satya_id, full_name="Satya Nadella", job_title="Chairman and CEO",
            organization_id=company_id, source_ids=[source_id], verification_status="observed"),
    ]
    relationship_id = stable_id("relationship", f"{brad_id}|reports_to|{satya_id}|{source_id}")
    relationship = CorporateRelationship(relationship_id=relationship_id, subject_id=brad_id,
        relationship_type="reports_to", object_id=satya_id, source_ids=[source_id],
        verification_status="observed")
    claims = [
        Claim(claim_id=stable_id("claim", f"{person.entity_id}|job_title|{source_id}"),
            subject_id=person.entity_id, predicate="job_title", object_value=person.job_title,
            source_id=source_id, evidence_excerpt=excerpt) for person in people
    ]
    claims.append(Claim(claim_id=stable_id("claim", f"{brad_id}|reports_to|{satya_id}|{source_id}"),
        subject_id=brad_id, predicate="reports_to", object_value="Satya Nadella",
        source_id=source_id, evidence_excerpt=excerpt))
    return people, [relationship], claims


class FetchFailure(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class Collector:
    def __init__(self, timeout: float = 15, refresh_cache: bool = False):
        self.timeout = timeout
        self.refresh_cache = refresh_cache
        self._cache: dict[str, tuple[int, str, str]] = {}
        self._last_request = 0.0

    def fetch(self, url: str) -> tuple[int, str, str]:
        if url in self._cache and not self.refresh_cache:
            return self._cache[url]
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("Only HTTPS sources are permitted")
        time.sleep(max(0, 0.5 - (time.monotonic() - self._last_request)))
        self._last_request = time.monotonic()
        error = None
        for attempt in range(3):
            try:
                with httpx.Client(timeout=self.timeout, follow_redirects=True, headers={"User-Agent": "OffcourseOSINT/0.1 (public corporate research)"}) as client:
                    response = client.get(url)
                content_type = response.headers.get("content-type", "")
                if "html" not in content_type.lower():
                    raise ValueError(f"Unsupported content type: {content_type}")
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as exc:
                    code = response.status_code
                    if 400 <= code < 500 and code not in {408, 429}:
                        raise FetchFailure(str(exc), code) from exc
                    raise
                result = (response.status_code, response.text, content_type)
                self._cache[url] = result
                return result
            except FetchFailure:
                # Access-control and permanent client errors are not transient.
                raise
            except httpx.HTTPStatusError as exc:
                error = exc
                LOG.warning("Fetch attempt %s failed for %s: %s", attempt + 1, url, exc)
                if attempt < 2:
                    time.sleep(0.5 * (2 ** attempt))
            except (httpx.HTTPError, ValueError) as exc:
                error = exc
                LOG.warning("Fetch attempt %s failed for %s: %s", attempt + 1, url, exc)
                if attempt < 2:
                    time.sleep(0.5 * (2 ** attempt))
        raise RuntimeError(str(error))

    def run(self, identity: CompanyIdentity, max_sources: int = 10):
        started = datetime.now(timezone.utc)
        discovered = discover_sources(identity)
        source_rows = list({row["url"]: row for row in discovered}.values())[:max_sources]
        sources, claims, leadership, units, relationships, errors, warnings, processed = [], [], [], [], [], [], [], 0
        company_id = stable_id("company", identity.domain)
        company = Company(company_id=company_id, official_name=identity.official_name,
            aliases=list(identity.aliases), official_domain=identity.domain)
        for row in source_rows:
            source_id = stable_id("source", row["url"])
            source = Source(source_id=source_id, url=row["url"], source_type=row["source_type"], publisher=row["publisher"])
            sources.append(source)
            try:
                status, html, _ = self.fetch(row["url"])
                soup = BeautifulSoup(html, "html.parser")
                source.page_title = clean_text(soup.title.get_text(" ")) if soup.title else None
                source.http_status = status
                source.extraction_status = "processed"
                processed += 1
                company.source_ids.append(source_id)
                text = clean_text(soup.get_text(" "))
                # Company facts and leadership are extracted only when directly stated.
                facts, page_claims = extract_company_claims(text, source_id, company_id)
                claims.extend(page_claims)
                for field, value in facts.items():
                    setattr(company, field, value)
                found_units = extract_organizational_units(text, source_id, company_id)
                units.extend(found_units)
                claims.extend(Claim(
                    claim_id=stable_id("claim", f"{unit.unit_id}|name|{source_id}"),
                    subject_id=unit.unit_id, predicate="organizational_unit",
                    object_value=unit.name, source_id=source_id,
                    evidence_excerpt=f"reporting segments: Agents and Infra and Devices and Consumer")
                    for unit in found_units)
                is_leadership_source = row["source_type"] == "official_leadership"
                is_report_fallback = row["source_type"] == "annual_report" and not leadership
                if identity.domain == "microsoft.com" and (is_leadership_source or is_report_fallback):
                    for record in extract_leadership(text, source_id, company_id):
                        leadership.append(record)
                        claims.append(Claim(claim_id=stable_id("claim", f"{record.entity_id}|title|{record.job_title}|{source_id}"),
                            subject_id=record.entity_id, predicate="job_title", object_value=record.job_title,
                            source_id=source_id, evidence_excerpt=f"{record.full_name} — {record.job_title}"))
                if identity.domain == "microsoft.com" and row["source_type"] == "official_governance":
                    people, found_relationships, relationship_claims = extract_governance_relationship(text, source_id, company_id)
                    leadership.extend(people)
                    relationships.extend(found_relationships)
                    claims.extend(relationship_claims)
            except Exception as exc:
                source.extraction_status = "failed"
                source.http_status = getattr(exc, "status_code", None)
                errors.append(f"{row['url']}: {exc}")
        if not leadership:
            warnings.append("No leadership entries matched the deterministic extractor; no leadership claims were fabricated.")
        elif any(s.source_type == "annual_report" and s.source_id in {sid for r in leadership for sid in r.source_ids} for s in sources):
            warnings.append("Leadership roles came from the FY2026 annual report because the current leadership page was unavailable; review for changes since publication.")
        if any(s.source_type == "official_leadership" and s.http_status == 403 for s in sources):
            warnings.append("Microsoft's leadership page returned HTTP 403. Access was not retried or bypassed; the annual report was used as a fallback.")
        flag_conflicts(claims)
        if identity.domain != "microsoft.com":
            warnings.append("Non-Microsoft domains use operator-supplied identity and homepage-only discovery; company identity was not independently resolved.")
        summary = RunSummary(
            target_company=identity.official_name, started_at=started,
            ended_at=datetime.now(timezone.utc), sources_discovered=len(source_rows),
            sources_processed=processed, records_extracted=1 + len(leadership) + len(units) + len(relationships),
            claims_verified=0,
            claims_requiring_review=sum(c.verification_status in {"observed", "disputed", "unverified"} for c in claims),
            errors=errors, error_count=len(errors), warning_count=len(warnings), warnings=warnings,
            coverage_limitations=["This prototype processes a small, fixed set of official Microsoft pages; no general web search or SEC API connector is included.", "Observed claims are not automatically marked verified; older report roles may be stale."],
        )
        # Link profile claims only when no facts are extracted; provenance still records source coverage.
        return company, leadership, units, relationships, sources, claims, summary
