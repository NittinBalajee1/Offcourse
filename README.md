# Offcourse OSINT Scraper

Targeted collector for publicly documented corporate facts and leadership. This is a standalone project and does not depend on the separate Onist monitoring app.

## Setup and run

Use Python 3.11 or later from this folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m offcourse_osint scrape --company "Microsoft" --output-dir output
```

The Microsoft resolver recognizes Microsoft, Microsoft Corporation, and Microsoft Corp. For another company, provide its official domain:

```powershell
python -m offcourse_osint scrape --company "Example Inc." --website https://example.com
```

An operator-supplied domain is not independently verified. For companies outside the Microsoft connector, the first version collects only the official homepage. Extend source discovery and extractors in `offcourse_osint/sources.py` and `offcourse_osint/collector.py`.

Options include `--output-dir`, `--max-sources`, `--timeout`, `--refresh-cache`, and `--verbose`.

## Outputs

The CLI writes `company.json`, `leadership.json`, `organizational_units.json`, `corporate_relationships.json`, `sources.json`, `claims.json`, `run_summary.json`, `errors.json`, and `warnings.json` under `output/<domain>/`. Pydantic validates records. Claims retain their source ID and evidence excerpt. Extracted claims are `observed`, not automatically `verified`; conflicts are preserved and flagged. Missing values remain empty, and failed sources are reported in the summary.

## Compiled Microsoft workbook

The current Microsoft research outputs are also consolidated in [`outputs/microsoft_osint/result.xlsx`](outputs/microsoft_osint/result.xlsx). It contains 20 worksheets: an overview, company profile, leadership, claims, official sources, organizational units, corporate relationships, registry checks, GLEIF matches, OpenCorporates research, Wayback history, Brønnøysund (BRREG) matches, entities extracted from the FY2025 Human Rights Transparency Report, significant FY2026 10-K subsidiaries, run summary, errors, warnings, a source audit, a separate current leadership recheck, and discovery sources. The workbook compiles the JSON files under `output/microsoft/`; rerun the relevant collection and lookup commands, then rebuild the workbook if the underlying data changes.

The current recorded scrape discovered five sources, processed four, and extracted 12 records. It contains eight leadership records and 13 claims requiring review; zero claims were automatically verified. The current lookup inputs include 19 named entities from the FY2025 report and eight significant subsidiaries from the FY2026 10-K. GLEIF results are candidate matches, BRREG contains three exact-name matches from the user's run, and Wayback contains historical archive captures. These counts describe the saved research snapshot, not complete coverage of Microsoft's global corporate group.

## Global legal-entity lookup (optional)

After adding `subsidiaries_from_fy26_10k.json` and `human_rights_report_entities_fy25.json` to `output/microsoft/`, run this keyless lookup against the public GLEIF LEI API:

```powershell
python -m offcourse_osint gleif-lookup --input-dir output/microsoft
```

The command writes `gleif_matches.json` beside the input files. It searches the entity names, keeps candidate results and errors with their source filenames, and does not automatically verify a match. GLEIF only covers entities with LEI records, so no match is not evidence that a company does not exist. This first pass does not yet retrieve parent/child relationships. It makes one lookup per distinct entity name; use it sparingly and review candidates against the official local registry before treating them as matches.

## Historical pages and OpenCorporates

To list archived HTML captures for the known Microsoft source URLs, run:

```powershell
python -m offcourse_osint wayback-history --input-file output/microsoft/sources.json
```

This writes capture timestamps and Wayback links to `output/microsoft/wayback_history.json`. It only indexes snapshots; archived page content is historical and is not extracted as current fact.

For OpenCorporates API search, first create an API token and check that your intended use fits the selected plan and data licence. In PowerShell, set the token for the current terminal session and run:

```powershell
$env:OPEN_CORPORATES_API_TOKEN = 'your-token'
python -m offcourse_osint opencorporates-lookup --input-dir output/microsoft
```

This writes `opencorporates_matches.json`. The token is read from the environment, not saved to project files. Search results are candidates and should be checked against each linked government register. API quotas, attribution, and licensing depend on the plan.

The Norway Brønnøysund Register Centre offers a public open-data API. Search Norwegian entities already listed in the two input files with:

```powershell
python -m offcourse_osint norway-registry-lookup --input-dir output/microsoft
```

This writes `brreg_matches.json`. It requires no API key, searches only input entities whose jurisdiction is Norway, and treats records as registry observations rather than proof of Microsoft group ownership.

## Sources and current limitations

The collector targets Microsoft’s official [office locations page](https://www.microsoft.com/en-us/about/office-locations), [leadership page](https://news.microsoft.com/source/leadership/), [FY2026 annual report](https://www.microsoft.com/investor/reports/ar26/), [reporting governance page](https://www.microsoft.com/en-us/corporate-responsibility/reporting-governance), and Investor Relations page. In the PowerShell run recorded with this project, the locations, annual report, and Investor Relations pages returned HTTP 200; the leadership page returned HTTP 403. The collector records that status without retrying and falls back to the annual report’s explicitly labeled executive officer section. It also extracts the explicit Brad Smith to Satya Nadella reporting relationship from the governance page. Annual-report roles are flagged for review because they may have changed since publication. It does not bypass the 403.

The saved FY2026 Form 10-K Exhibit 21 and FY2025 Human Rights Transparency Report extracts provide entity-name inputs for GLEIF and OpenCorporates. Exhibit 21 lists significant subsidiaries only; the transparency report covers named reporting entities under specific national laws. Neither is a complete global subsidiary register. Local company registries remain the authoritative follow-up for incorporation and status.

Expanded global source checks, including observed Microsoft entity records/leads, source access requirements, and runtime errors, are saved in `output/microsoft/global_registry_checks.json`. The user successfully ran the Norway lookup from PowerShell with three exact-name matches and zero request errors. Brønnøysund also returned fuzzy name candidates, so `brreg_matches.json` retains exact normalized-name matches and reports the number of nonexact candidates excluded. The Brønnøysund lookup code is available through `norway-registry-lookup`. Microsoft global terms and location pages are used only to discover candidate local names, not to claim ownership.

The workspace’s direct network check separately encountered DNS resolution errors, so the saved PowerShell run and lookup outputs are the current snapshot. Rerun the CLI and relevant registry lookups from this project folder to refresh `output/microsoft/`.

### What was actually fetched and extracted

In the saved CLI run on 2026-10-28, four of the five discovered Microsoft pages returned HTTP 200 and were marked `processed`; the leadership URL returned HTTP 403 and was marked `failed`. The office-locations page contributed one claim, the FY2026 annual-report page nine, and the governance page three. The Investor Relations information page was fetched successfully but the deterministic extractors produced no claims from it. The 13 claims are all `observed` and need review; “processed” means the page was fetched and inspected by the configured extractors, not that every page element was extracted or every fact independently verified.

The live leadership page was readable through the web research tool during a later check on 2026-10-28 and listed six executive officers. They are captured separately in `output/microsoft/source_audit.json` and the workbook's `Current Leadership Check` sheet; that check did not change the saved CLI result, whose leadership fetch returned 403. The Wayback output contains capture metadata for the five configured URLs (359 captures returned in total); archived page bodies were not fetched or parsed. The 26 entries in `global_registry_checks.json` point to 22 unique source URLs. Each URL was rechecked for the audit, and results are recorded in `source_audit.json` and the workbook's `Source Audit` sheet. The findings range from current official register pages to blocked pages, stale URLs, historical filings, and company-published leads. The three additional discovery pages are separately listed in the `Discovery Sources` sheet. The report records 30 registry-provider trials, with API credential or network limitations noted per source; the OpenCorporates file contains two manually researched public-page records, not results from its authenticated API. GLEIF returned candidates for 10 of 26 names; all remain `requires_review`, and some candidate sets are broad or noisy. Registry existence and service-contracting language do not, by themselves, prove Microsoft group ownership. Verify leads against current official registers before treating them as current or as ownership links.

A separate browser-snapshot sample can be regenerated with:

```powershell
python -m offcourse_osint.snapshot_sample
```

That snapshot writes to `output/sample/microsoft/` and leaves `output/microsoft/` untouched. Its source registry identifies the browser retrieval method and leaves HTTP status blank.

## Tests

Tests use saved excerpts and mocked fetches; they do not require live Microsoft pages:

```powershell
python -m pytest -q
```
