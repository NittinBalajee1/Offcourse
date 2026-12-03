from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field, HttpUrl


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Source(BaseModel):
    source_id: str
    url: HttpUrl
    source_type: str
    publisher: str
    page_title: Optional[str] = None
    publication_date: Optional[str] = None
    collected_at: datetime = Field(default_factory=utc_now)
    http_status: Optional[int] = None
    extraction_status: str = "discovered"
    retrieval_method: Optional[str] = None


class Claim(BaseModel):
    claim_id: str
    subject_id: str
    predicate: str
    object_value: str
    source_id: str
    evidence_excerpt: str
    observed_at: datetime = Field(default_factory=utc_now)
    verification_status: Literal["observed", "verified", "inferred", "disputed", "unverified"] = "observed"
    record_origin: Literal["factual_osint"] = "factual_osint"


class Company(BaseModel):
    company_id: str
    official_name: str
    aliases: list[str] = Field(default_factory=list)
    official_domain: str
    industry: Optional[str] = None
    headquarters: Optional[str] = None
    source_ids: list[str] = Field(default_factory=list)
    record_origin: Literal["factual_osint"] = "factual_osint"


class LeadershipRecord(BaseModel):
    entity_id: str
    full_name: str
    job_title: str
    organization_id: str
    business_unit: Optional[str] = None
    role_start_date: Optional[str] = None
    role_end_date: Optional[str] = None
    source_ids: list[str]
    verification_status: str = "observed"
    last_observed_at: datetime = Field(default_factory=utc_now)
    record_origin: Literal["factual_osint"] = "factual_osint"


class OrganizationalUnit(BaseModel):
    unit_id: str
    name: str
    unit_type: str
    organization_id: str
    parent_unit_id: Optional[str] = None
    source_ids: list[str]
    verification_status: str = "observed"
    record_origin: Literal["factual_osint"] = "factual_osint"


class CorporateRelationship(BaseModel):
    relationship_id: str
    subject_id: str
    relationship_type: str
    object_id: str
    source_ids: list[str]
    verification_status: str = "observed"
    record_origin: Literal["factual_osint"] = "factual_osint"


class RunSummary(BaseModel):
    target_company: str
    started_at: datetime
    ended_at: datetime
    sources_discovered: int
    sources_processed: int
    records_extracted: int
    claims_verified: int
    claims_requiring_review: int
    error_count: int = 0
    warning_count: int = 0
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    coverage_limitations: list[str] = Field(default_factory=list)
