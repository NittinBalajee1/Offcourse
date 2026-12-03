"""Company identity and allowlisted source discovery."""
from dataclasses import dataclass
import ipaddress


@dataclass(frozen=True)
class CompanyIdentity:
    official_name: str
    aliases: tuple[str, ...]
    domain: str


KNOWN_COMPANIES = {
    "microsoft": CompanyIdentity("Microsoft Corporation", ("Microsoft", "Microsoft Corp."), "microsoft.com"),
}


def resolve_company(name: str, website: str | None = None) -> CompanyIdentity:
    """Resolve known aliases, or use an explicitly supplied official website.

    A supplied website is treated as an operator assertion and is always called
    out in the run summary; it is not independently verified as the company's.
    """
    key = " ".join(name.casefold().split()).rstrip(".")
    for alias, identity in KNOWN_COMPANIES.items():
        if key in {alias, identity.official_name.casefold(), *(a.casefold() for a in identity.aliases)}:
            return identity
    if website:
        from urllib.parse import urlparse
        parsed = urlparse(website if "://" in website else f"https://{website}")
        domain = (parsed.hostname or "").lower().removeprefix("www.")
        try:
            address = ipaddress.ip_address(domain)
        except ValueError:
            address = None
        if (not domain or "." not in domain or domain.endswith((".local", ".localhost", ".internal"))
                or (address is not None and not address.is_global)):
            raise ValueError("--website must be a valid public domain or URL")
        return CompanyIdentity(name.strip(), (name.strip(),), domain)
    raise ValueError(f"Could not reliably resolve {name!r}. Supply --website with the organization's official domain.")


def discover_sources(identity: CompanyIdentity) -> list[dict[str, str]]:
    if identity.domain != "microsoft.com":
        return [{"url": f"https://{identity.domain}/", "source_type": "official_website", "publisher": identity.official_name}]
    return [
        {"url": "https://www.microsoft.com/en-us/about/office-locations", "source_type": "official_company_profile", "publisher": "Microsoft"},
        {"url": "https://news.microsoft.com/source/leadership/", "source_type": "official_leadership", "publisher": "Microsoft News"},
        {"url": "https://www.microsoft.com/investor/reports/ar26/", "source_type": "annual_report", "publisher": "Microsoft Investor Relations"},
        {"url": "https://www.microsoft.com/en-us/corporate-responsibility/reporting-governance", "source_type": "official_governance", "publisher": "Microsoft Corporate Responsibility"},
        {"url": "https://www.microsoft.com/en-us/investor/investor-information", "source_type": "investor_relations", "publisher": "Microsoft Investor Relations"},
    ]
