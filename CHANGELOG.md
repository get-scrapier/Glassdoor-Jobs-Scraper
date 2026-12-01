# Changelog

All notable changes to `scrapier-glassdoor-jobs` are recorded here. This
project follows [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-10-28

First release. Wraps the `glassdoor-jobs` endpoint.

### Added

- `GlassdoorJobs` and `AsyncGlassdoorJobs`, with identical surfaces.
- `jobs`, `iter_jobs` and `jobs_page`, bounded by `max_items` and `max_pages`, with a repeated-cursor guard so a server that re-serves a cursor cannot bill an endless loop.
- `bulk()` and `job()` for the v1 background job form, with `Job`/`AsyncJob` handles that poll, wait and reattach by id.
- Accepted values exported as `POSTED_WITHIN_VALUES`, `JOB_TYPE_VALUES`, `EMPLOYER_SIZE_VALUES`, so a caller can validate before spending a request.
- A typed error hierarchy under `ScrapierError`, including `InsufficientCreditsError` carrying `.balance` and `.required`, and `RateLimitError` carrying `.retry_after`. 429/503/5xx and transport failures retry with jittered backoff; 400/401/404 and a 402 about the balance do not.
- `scrapier-glassdoor-jobs` command-line tool, JSON-only on stdout.
- `fetch()` as an escape hatch for parameters not yet wrapped.
- `py.typed`, so type checkers see the annotations.

### Renamed parameters

The wire name is kept in `_params.py` and nowhere else:

- `query` for the wire's `queries`.
- `site` for the wire's `base_url`.
- `posted_within` for the wire's `from_age`.
- `employer_size` for the wire's `employer_sizes`.
- `remote_only` for the wire's `remote_work_type`.

### Notes on the API

Measured against the live endpoint and documented in the README rather
than smoothed over:

- **``job_salary`` never contains a salary figure.** Measured across 60
rows it is always a dict of ``currency``, ``currency_symbol``,
``pay_period`` and ``estimated``, with no amount. So you can learn that
a role pays annually in USD but not what it pays. The ``min_salary`` /
``max_salary`` filters still narrow the search server-side; the number
just does not come back.

- **An empty result is a real answer, and it depends on the keyword
*and* the storefront.** Measured: ``"data engineer"`` returns zero rows
on every casing and in every location tried, while ``"data scientist"``
returns thirty with no location and thirty for New York -- but four for
London on ``glassdoor.co.uk`` and zero for Berlin on ``glassdoor.de``.
The non-US storefronts return far thinner results. None of this raises;
you get an empty page. If a keyword comes back empty, try a near synonym
before debugging.

- **``radius`` is a fixed set, in kilometres** -- 0, 6, 12, 18, 31, 62,
124 -- even on the US site. Anything else is rejected server-side.

- **``include_no_salary_job`` is documented but unobservable.** The API
describes it as off by default and as a client-side filter on listings
with no salary figure. It made no difference to the row count on any
query tried. Pass it to be explicit; do not rely on it.

- The employer is merged into the listing with flat ``job_*`` and
``company_*`` prefixes rather than nested, and the employer fields are
often empty.

- ``company_name`` filters after fetching, so it narrows the page you
already paid for rather than making a broad keyword cheaper.

[0.1.0]: https://github.com/devscraper-007/scrapier-glassdoor-jobs/releases/tag/v0.1.0
