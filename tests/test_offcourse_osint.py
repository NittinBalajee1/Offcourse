import json
from datetime import datetime, timezone

from offcourse_osint.collector import Collector, FetchFailure, extract_company_claims, extract_governance_relationship, extract_leadership, extract_organizational_units, flag_conflicts, is_source_stale, stable_id
from offcourse_osint.cli import export
from offcourse_osint.models import Claim, Company, Source
from offcourse_osint.snapshot_sample import LEADERSHIP_EXCERPT
from offcourse_osint.sources import resolve_company


def test_resolver_normalizes_microsoft_aliases():
    assert resolve_company("Microsoft").domain == "microsoft.com"
    assert resolve_company("  MICROSOFT CORPORATION ").official_name == "Microsoft Corporation"


def test_unknown_company_requires_domain_or_reliable_resolution():
    try:
        resolve_company("Example Holdings")
    except ValueError as exc:
        assert "--website" in str(exc)
    else:
        raise AssertionError("Unknown company should not be guessed")


def test_unknown_company_accepts_operator_supplied_domain():
    identity = resolve_company("Example Holdings", "https://example.com")
    assert identity.domain == "example.com"


def test_resolver_rejects_private_and_local_targets():
    for host in ("127.0.0.1", "10.0.0.5", "service.local"):
        try:
            resolve_company("Internal Target", host)
        except ValueError:
            continue
        raise AssertionError(f"Non-public target should be rejected: {host}")


def test_leadership_extraction_uses_explicit_officer_section_and_source():
    records = extract_leadership(
        "Executive Officers Satya Nadella Chairman and Chief Executive Officer Amy E. Hood Executive Vice President and Chief Financial Officer Board Committees",
        "source_1", "company_1",
    )
    assert records
    assert all(record.source_ids == ["source_1"] for record in records)
    assert all(record.verification_status == "observed" for record in records)


def test_annual_report_prose_does_not_replace_labeled_officer_roster():
    text = (
        "Executive officers and senior executives receive compensation. "
        "Directors and Officers. Executive Officers Satya Nadella Chairman and Chief Executive Officer "
        "Amy E. Hood Executive Vice President and Chief Financial Officer Investor Relations"
    )
    records = extract_leadership(text, "annual", "microsoft")
    assert [record.full_name for record in records] == ["Satya Nadella", "Amy E. Hood"]


def test_fy26_annual_report_roster_extracts_six_executive_officers():
    text = (
        "DIRECTORS AND EXECUTIVE OFFICERS OF MICROSOFT CORPORATION Directors Teri L. List "
        "Board Committees Executive Officers Satya Nadella Chairman and Chief Executive Officer "
        "Amy E. Hood Executive Vice President and Chief Financial Officer "
        "Judson B. Althoff Chief Executive Officer, Microsoft Commercial Business "
        "Takeshi Numoto Executive Vice President and Chief Marketing Officer "
        "Amy L. Coleman Executive Vice President and Chief Human Resources Officer "
        "Bradford L. Smith Vice Chair and President Investor Relations"
    )
    records = extract_leadership(text, "annual-report", "microsoft")
    assert [record.full_name for record in records] == [
        "Satya Nadella", "Amy E. Hood", "Judson B. Althoff", "Takeshi Numoto",
        "Amy L. Coleman", "Bradford L. Smith",
    ]
    judson = next(record for record in records if record.full_name == "Judson B. Althoff")
    assert judson.job_title == "Chief Executive Officer, Microsoft Commercial Business"
    assert judson.business_unit == "Microsoft Commercial Business"


def test_board_only_text_is_not_misclassified_as_leadership():
    assert extract_leadership("Directors Satya Nadella Chairman and Chief Executive Officer", "s", "c") == []


def test_stable_identifiers_are_repeatable():
    assert stable_id("person", "Satya Nadella") == stable_id("person", "satya nadella")


def test_same_name_from_different_sources_is_not_merged():
    text = "Executive Officers Satya Nadella Chairman and Chief Executive Officer Board Members"
    from_a = extract_leadership(text, "source-a", "company")
    from_b = extract_leadership(text, "source-b", "company")
    assert from_a[0].full_name == from_b[0].full_name
    assert from_a[0].entity_id != from_b[0].entity_id


def test_staleness_requires_date_and_flags_old_publications():
    today = datetime(2026, 10, 28, tzinfo=timezone.utc)
    assert is_source_stale("2024-01-01", today, max_age_days=365) is True
    assert is_source_stale("2026-10-01", today, max_age_days=365) is False
    assert is_source_stale(None, today) is None


def test_conflicting_claims_are_preserved_and_flagged():
    claims = [
        Claim(claim_id="1", subject_id="p", predicate="title", object_value="CEO", source_id="s1", evidence_excerpt="CEO"),
        Claim(claim_id="2", subject_id="p", predicate="title", object_value="President", source_id="s2", evidence_excerpt="President"),
    ]
    flag_conflicts(claims)
    assert [claim.verification_status for claim in claims] == ["disputed", "disputed"]


def test_export_writes_valid_json_and_keeps_optional_fields(tmp_path):
    company = Company(company_id="co", official_name="Example Inc.", official_domain="example.com")
    source = Source(source_id="s1", url="https://example.com", source_type="website", publisher="Example", extraction_status="failed")
    export(tmp_path, company, [], [], [], [source], [], {"errors": []})
    payload = json.loads((tmp_path / "company.json").read_text(encoding="utf-8"))
    sources = json.loads((tmp_path / "sources.json").read_text(encoding="utf-8"))
    errors = json.loads((tmp_path / "errors.json").read_text(encoding="utf-8"))
    warnings = json.loads((tmp_path / "warnings.json").read_text(encoding="utf-8"))
    assert payload["industry"] is None
    assert sources[0]["url"] == "https://example.com/"
    assert sources[0]["extraction_status"] == "failed"
    assert payload["record_origin"] == "factual_osint"
    assert errors == []
    assert warnings == []


def test_source_attribution_is_required_for_claims():
    try:
        Claim(claim_id="c", subject_id="p", predicate="title", object_value="CEO", evidence_excerpt="CEO")
    except Exception:
        return
    raise AssertionError("A claim without its source id must fail validation")


def test_current_leadership_page_excerpt_extracts_all_six_officers():
    records = extract_leadership(LEADERSHIP_EXCERPT, "leadership-source", "microsoft")
    assert len(records) == 6
    satya = next(record for record in records if record.full_name == "Satya Nadella")
    assert satya.job_title == "Chairman and Chief Executive Officer"
    judson = next(record for record in records if record.full_name == "Judson Althoff")
    assert judson.job_title == "CEO, Microsoft Commercial Business"
    assert judson.business_unit == "Microsoft Commercial Business"


def test_company_profile_facts_keep_source_evidence():
    facts, claims = extract_company_claims(
        "DIRECTORS AND EXECUTIVE OFFICERS OF MICROSOFT CORPORATION. "
        "Microsoft’s global headquarters are located on 500 acres in Redmond, Washington that includes public spaces.",
        "source-id", "company-id",
    )
    assert facts == {"official_name": "Microsoft Corporation", "headquarters": "Redmond, Washington"}
    assert {claim.source_id for claim in claims} == {"source-id"}


def test_explicit_reporting_segments_are_extracted_with_provenance():
    units = extract_organizational_units(
        "Our two new reporting segments: Agents and Infra and Devices and Consumer.",
        "annual-report", "microsoft",
    )
    assert [unit.name for unit in units] == ["Agents and Infra", "Devices and Consumer"]
    assert all(unit.source_ids == ["annual-report"] for unit in units)


def test_governance_page_yields_explicit_relationship_and_role_evidence():
    text = (
        "The leaders of our commitments report directly to Microsoft President and Vice Chair, Brad Smith, "
        "who sits on our Senior Leadership Team and reports directly to Chairman and CEO, Satya Nadella."
    )
    people, relationships, claims = extract_governance_relationship(text, "governance", "microsoft")
    assert [person.full_name for person in people] == ["Brad Smith", "Satya Nadella"]
    assert relationships[0].relationship_type == "reports_to"
    assert relationships[0].source_ids == ["governance"]
    assert any(claim.predicate == "reports_to" and claim.object_value == "Satya Nadella" for claim in claims)


def test_collector_pipeline_processes_mocked_official_pages(monkeypatch):
    def fake_fetch(self, url):
        if "leadership" in url:
            text = LEADERSHIP_EXCERPT
        elif "office-locations" in url:
            text = "Microsoft’s global headquarters are located on 500 acres in Redmond, Washington that includes public spaces."
        elif "ar26" in url:
            text = "DIRECTORS AND EXECUTIVE OFFICERS OF MICROSOFT CORPORATION. Our two new reporting segments: Agents and Infra and Devices and Consumer."
        elif "reporting-governance" in url:
            text = "The leaders of our commitments report directly to Microsoft President and Vice Chair, Brad Smith, who sits on our Senior Leadership Team and reports directly to Chairman and CEO, Satya Nadella."
        else:
            text = "Microsoft Investor Relations"
        return 200, f"<html><title>Microsoft</title><body>{text}</body></html>", "text/html"

    monkeypatch.setattr(Collector, "fetch", fake_fetch)
    company, leadership, units, relationships, sources, claims, summary = Collector().run(resolve_company("Microsoft"))
    assert company.headquarters == "Redmond, Washington"
    assert len(leadership) == 8
    assert len(units) == 2
    assert len(relationships) == 1
    assert summary.sources_processed == 5
    assert summary.records_extracted == 12
    assert summary.claims_requiring_review == len(claims)
    assert all(record.source_ids for record in leadership)
    assert all(claim.source_id in {source.source_id for source in sources} for claim in claims)


def test_collector_continues_after_source_network_errors(monkeypatch):
    def failing_fetch(self, url):
        raise RuntimeError("DNS unavailable")

    monkeypatch.setattr(Collector, "fetch", failing_fetch)
    _, _, _, _, sources, _, summary = Collector().run(resolve_company("Microsoft"), max_sources=2)
    assert summary.sources_processed == 0
    assert summary.error_count == 2
    assert all(source.extraction_status == "failed" for source in sources)


def test_forbidden_source_is_not_retried(monkeypatch):
    import httpx

    calls = {"count": 0}

    class FakeResponse:
        status_code = 403
        headers = {"content-type": "text/html"}
        text = "Forbidden"

        def raise_for_status(self):
            request = httpx.Request("GET", "https://news.microsoft.com/source/leadership/")
            response = httpx.Response(403, request=request)
            raise httpx.HTTPStatusError("403 Forbidden", request=request, response=response)

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get(self, url):
            calls["count"] += 1
            return FakeResponse()

    monkeypatch.setattr("offcourse_osint.collector.httpx.Client", FakeClient)
    try:
        Collector().fetch("https://news.microsoft.com/source/leadership/")
    except FetchFailure as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("403 response should be reported")
    assert calls["count"] == 1


def test_annual_report_supplies_attributed_fallback_after_leadership_403(monkeypatch):
    report = (
        "DIRECTORS AND EXECUTIVE OFFICERS OF MICROSOFT CORPORATION. Board Committees "
        "Executive Officers Satya Nadella Chairman and Chief Executive Officer "
        "Amy E. Hood Executive Vice President and Chief Financial Officer Investor Relations"
    )

    def fake_fetch(self, url):
        if "leadership" in url:
            raise FetchFailure("403 Forbidden", 403)
        if "office-locations" in url:
            text = "Microsoft’s global headquarters are located on 500 acres in Redmond, Washington that includes public spaces."
        elif "ar26" in url:
            text = report + " Our two new reporting segments: Agents and Infra and Devices and Consumer."
        else:
            text = "Microsoft Investor Relations"
        return 200, f"<html><title>Microsoft</title><body>{text}</body></html>", "text/html"

    monkeypatch.setattr(Collector, "fetch", fake_fetch)
    _, people, _, _, sources, claims, summary = Collector().run(resolve_company("Microsoft"))
    failed_page = next(source for source in sources if source.source_type == "official_leadership")
    assert failed_page.http_status == 403
    assert len(people) == 2
    assert all(person.source_ids[0] != failed_page.source_id for person in people)
    assert any("FY2026 annual report" in warning for warning in summary.warnings)
    assert all(claim.source_id in {source.source_id for source in sources} for claim in claims)
