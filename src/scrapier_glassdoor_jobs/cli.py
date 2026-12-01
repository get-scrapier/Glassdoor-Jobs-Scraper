"""Command-line front end: ``scrapier-glassdoor-jobs ...``.

Prints JSON on stdout and nothing else, so it composes with ``jq`` and
with shell pipelines.

The API key comes from ``$SCRAPIER_API_KEY`` or ``--api-key``.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, Iterable, Optional, Sequence

from ._endpoints import POSTED_WITHIN_VALUES, JOB_TYPE_VALUES, EMPLOYER_SIZE_VALUES
from ._version import __version__
from .client import GlassdoorJobs
from .errors import APIError, ConfigurationError, ScrapierError

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_API = 3

#: Global options, and what they are when nobody passes them. Each is
#: declared with SUPPRESS so an unset flag writes nothing.
_GLOBAL_DEFAULTS = {
    "api_key": None,
    "base_url": None,
    "timeout": 160.0,
    "jsonl": False,
    "indent": 2,
}


def _add_global_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--api-key", default=argparse.SUPPRESS,
        help="Scrapier API key (default: $SCRAPIER_API_KEY)",
    )
    parser.add_argument("--base-url", default=argparse.SUPPRESS,
                        help="Override the API root")
    parser.add_argument(
        "--timeout", type=float, default=argparse.SUPPRESS,
        help="Read timeout, seconds",
    )
    parser.add_argument(
        "--jsonl", action="store_true", default=argparse.SUPPRESS,
        help="One JSON object per line",
    )
    parser.add_argument(
        "--indent", type=int, default=argparse.SUPPRESS,
        help="JSON indent (0 for compact)",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scrapier-glassdoor-jobs",
        description=(
            "Scrape Glassdoor job listings with the employer's profile "
            "on every row."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"scrapier-glassdoor-jobs {__version__}",
    )
    _add_global_options(parser)
    parser.add_argument(
        "query",
        help="Search keyword.",
    )
    parser.add_argument(
        "--location",
        help=(
            "Free-text city or region, resolved to Glassdoor's own "
            "numeric location id for you."
        ),
    )
    parser.add_argument(
        "--site",
        help=(
            "Which Glassdoor storefront to search, as a full host -- "
            "https://www.glassdoor.de. Defaults to the US site."
        ),
    )
    parser.add_argument(
        "--radius", type=int,
        help=(
            "Distance around location, in kilometres, and only one of "
            "the fixed set the endpoint accepts -- 0, 6, 12, 18, 31, "
            "62, 124. Anything else is rejected."
        ),
    )
    parser.add_argument(
        "--company-name",
        help=(
            "Substring match on the employer name. Applied after "
            "fetching, so it narrows the page rather than the search."
        ),
    )
    parser.add_argument(
        "--min-salary", type=int,
        help=(
            "Minimum salary in the site's own currency. 0 means no "
            "filter."
        ),
    )
    parser.add_argument(
        "--max-salary", type=int,
        help="Maximum salary, same units.",
    )
    parser.add_argument(
        "--include-no-salary-job", dest="include_no_salary_job",
        action="store_const", const=True,
        help=(
            "Keep listings with no salary figure. Documented as off by "
            "default, but see the quirks -- it made no observable "
            "difference when measured."
        ),
    )
    parser.add_argument(
        "--no-include-no-salary-job", dest="include_no_salary_job",
        action="store_const", const=False,
        help="Turn include no salary job off",
    )
    parser.add_argument(
        "--posted-within", choices=POSTED_WITHIN_VALUES, metavar="VALUE",
        help=(
            "Maximum listing age in days, or ANY. The wire calls this "
            "from_age, which does not say it is days."
        ),
    )
    parser.add_argument(
        "--job-type", choices=JOB_TYPE_VALUES, metavar="VALUE",
        help=(
            "Employment type. Note that internship, entrylevel and "
            "apprenticeship drive Glassdoor's *seniority* filter rather "
            "than its employment type."
        ),
    )
    parser.add_argument(
        "--seniority-type",
        help=(
            "Explicit seniority filter. Overrides the seniority that "
            "job_type implies."
        ),
    )
    parser.add_argument(
        "--industry-type",
        help=(
            "A symbolic industry such as FINANCIAL, or a numeric "
            "Glassdoor industryNId. ALL for no filter."
        ),
    )
    parser.add_argument(
        "--domain-type",
        help=(
            "A symbolic job family such as ENGINEERING, or a numeric "
            "sgocId."
        ),
    )
    parser.add_argument(
        "--employer-size", choices=EMPLOYER_SIZE_VALUES, metavar="VALUE",
        help="Headcount bucket.",
    )
    parser.add_argument(
        "--application-type",
        help="Glassdoor's application-route filter.",
    )
    parser.add_argument(
        "--remote-only", dest="remote_only",
        action="store_const", const=True,
        help=(
            "True for remote and work-from-home listings only. Leave it "
            "out for no filter -- unlike most booleans here, False is "
            "not the same as unset."
        ),
    )
    parser.add_argument(
        "--no-remote-only", dest="remote_only",
        action="store_const", const=False,
        help="Turn remote only off",
    )
    parser.add_argument(
        "--min-rating",
        help="Minimum employer rating, e.g. 4.0.",
    )
    parser.add_argument("--max-items", type=int,
                        help="Stop after this many rows")
    parser.add_argument("--max-pages", type=int,
                        help="Stop after this many requests")
    return parser


def _utf8_stdout() -> Any:
    """stdout, forced to UTF-8.

    Scraped text arrives in every script there is. On Windows a
    redirected stdout defaults to the ANSI codepage: the JSON would come
    out mojibake, or the write would fail outright. Reconfiguring is
    best-effort - a stream that does not support it is used as is.
    """
    stream = sys.stdout
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):  # pragma: no cover - platform dependent
            pass
    return stream


def _dump(rows: Any, *, jsonl: bool, indent: int) -> None:
    out = _utf8_stdout()
    if jsonl and isinstance(rows, list):
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
        return
    out.write(json.dumps(rows, ensure_ascii=False, indent=indent or None) + "\n")


def _opts(args: argparse.Namespace, names: Iterable[str]) -> Dict[str, Any]:
    """Collect the options that were actually set.

    ``False`` is meaningful on this endpoint's switches, so it is kept
    while ``None`` is dropped.
    """
    out: Dict[str, Any] = {}
    for name in names:
        value = getattr(args, name, None)
        if value is not None:
            out[name] = value
    return out


_OPTIONS = (
    "location",
    "site",
    "radius",
    "company_name",
    "min_salary",
    "max_salary",
    "include_no_salary_job",
    "posted_within",
    "job_type",
    "seniority_type",
    "industry_type",
    "domain_type",
    "employer_size",
    "application_type",
    "remote_only",
    "min_rating",
    "max_items",
    "max_pages",
)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point for the ``scrapier-glassdoor-jobs`` console script."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    for name, fallback in _GLOBAL_DEFAULTS.items():
        if not hasattr(args, name):
            setattr(args, name, fallback)

    try:
        with GlassdoorJobs(
            args.api_key, base_url=args.base_url, timeout=args.timeout
        ) as client:
            rows = client.jobs(
                getattr(args, "query"),
                **_opts(args, _OPTIONS),
            )
    except ConfigurationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except APIError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_API
    except ScrapierError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_API
    except KeyboardInterrupt:  # pragma: no cover - interactive
        return 130

    _dump(rows, jsonl=args.jsonl, indent=args.indent)
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
