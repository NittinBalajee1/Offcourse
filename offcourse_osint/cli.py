import argparse
import json
import logging
from pathlib import Path

from .collector import Collector
from .gleif import run_lookup
from .opencorporates import run_lookup as run_opencorporates_lookup
from .sources import resolve_company
from .wayback import run_history


def export(output_dir: Path, company, leadership, units, relationships, sources, claims, summary):
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_field = lambda name: getattr(summary, name) if hasattr(summary, name) else summary.get(name, [])
    values = {"company.json": company, "leadership.json": leadership,
              "organizational_units.json": units, "corporate_relationships.json": relationships,
              "sources.json": sources, "claims.json": claims, "run_summary.json": summary,
              "errors.json": summary_field("errors"), "warnings.json": summary_field("warnings")}
    for filename, value in values.items():
        def encode(item):
            if hasattr(item, "model_dump"):
                return item.model_dump(mode="json")
            if hasattr(item, "json"):
                return json.loads(item.json())
            if isinstance(item, list):
                return [encode(element) for element in item]
            if isinstance(item, dict):
                return {key: encode(element) for key, element in item.items()}
            return item
        (output_dir / filename).write_text(json.dumps(encode(value), indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="offcourse_osint")
    sub = parser.add_subparsers(dest="command", required=True)
    scrape = sub.add_parser("scrape", help="Collect targeted public corporate information")
    scrape.add_argument("--company", required=True)
    scrape.add_argument("--website", help="Official domain for companies not in the built-in resolver")
    scrape.add_argument("--output-dir", default="output")
    scrape.add_argument("--max-sources", type=int, default=10)
    scrape.add_argument("--timeout", type=float, default=15)
    scrape.add_argument("--refresh-cache", action="store_true")
    scrape.add_argument("--verbose", action="store_true")
    gleif = sub.add_parser("gleif-lookup", help="Match extracted company entities against GLEIF LEI records")
    gleif.add_argument("--input-dir", default="output/microsoft", help="Directory containing the saved subsidiary extracts")
    gleif.add_argument("--output-dir", help="Defaults to --input-dir")
    gleif.add_argument("--timeout", type=float, default=15)
    wayback = sub.add_parser("wayback-history", help="Find archived captures for known source URLs")
    wayback.add_argument("--input-file", default="output/microsoft/sources.json")
    wayback.add_argument("--output-file", default="output/microsoft/wayback_history.json")
    wayback.add_argument("--timeout", type=float, default=20)
    opencorporates = sub.add_parser("opencorporates-lookup", help="Search OpenCorporates for extracted entity names")
    opencorporates.add_argument("--input-dir", default="output/microsoft")
    opencorporates.add_argument("--output-file", default="output/microsoft/opencorporates_matches.json")
    opencorporates.add_argument("--timeout", type=float, default=20)
    brreg = sub.add_parser("norway-registry-lookup", help="Search Norway's official open company registry")
    brreg.add_argument("--input-dir", default="output/microsoft")
    brreg.add_argument("--output-file", default="output/microsoft/brreg_matches.json")
    brreg.add_argument("--timeout", type=float, default=15)
    args = parser.parse_args(argv)
    if args.command == "gleif-lookup":
        if args.timeout <= 0:
            parser.error("--timeout must be positive")
        input_dir = Path(args.input_dir)
        output_dir = Path(args.output_dir) if args.output_dir else input_dir
        report = run_lookup(input_dir, output_dir, args.timeout)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["lookup_error_count"] == 0 else 1
    if args.command == "wayback-history":
        if args.timeout <= 0:
            parser.error("--timeout must be positive")
        report = run_history(Path(args.input_file), Path(args.output_file), args.timeout)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["lookup_error_count"] == 0 else 1
    if args.command == "opencorporates-lookup":
        if args.timeout <= 0:
            parser.error("--timeout must be positive")
        try:
            report = run_opencorporates_lookup(Path(args.input_dir), Path(args.output_file), args.timeout)
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["lookup_error_count"] == 0 else 1
    if args.command == "norway-registry-lookup":
        if args.timeout <= 0:
            parser.error("--timeout must be positive")
        from .brreg import run_lookup as run_brreg_lookup
        report = run_brreg_lookup(Path(args.input_dir), Path(args.output_file), args.timeout)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["lookup_error_count"] == 0 else 1
    if args.max_sources < 1 or args.timeout <= 0:
        parser.error("--max-sources and --timeout must be positive")
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        identity = resolve_company(args.company, args.website)
    except ValueError as exc:
        parser.error(str(exc))
    result = Collector(args.timeout, args.refresh_cache).run(identity, args.max_sources)
    export(Path(args.output_dir) / identity.domain.split(".")[0], *result[:-1], result[-1])
    summary = json.loads(result[-1].json()) if hasattr(result[-1], "json") else result[-1]
    print(json.dumps(summary, indent=2, default=str))
    return 0 if summary["sources_processed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
