[![Glassdoor Jobs Scraper API by Scrapier](assets/banner.svg)](https://scrapier.io?utm_source=github&utm_medium=referral&utm_content=glassdoor-jobs-scraper)

# Glassdoor Jobs Scraper for Python

Scrape Glassdoor job listings to JSON, with the job description and the employer's size, industry, headquarters and website. Built on the [Scrapier API](https://scrapier.io?utm_source=github&utm_medium=referral&utm_content=glassdoor-jobs-scraper):
one HTTPS request, no headless browser to run, no parser to maintain.

[![tests](https://github.com/get-scrapier/Glassdoor-Jobs-Scraper/actions/workflows/test.yml/badge.svg)](https://github.com/get-scrapier/Glassdoor-Jobs-Scraper/actions/workflows/test.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)](pyproject.toml)
[![Get a free API key](https://img.shields.io/badge/Get_a_free_API_key-F4511E)](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=glassdoor-jobs-scraper)

[Quickstart](#quickstart) · [Fields](#what-it-does) · [CLI](#command-line) · [FAQ](#faq)

## Quickstart

1. Get an API key from the [Scrapier dashboard](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=glassdoor-jobs-scraper). No credit card needed to start.
2. Install:

   ```bash
   pip install git+https://github.com/get-scrapier/Glassdoor-Jobs-Scraper
   ```

3. Run:

```python
from scrapier_glassdoor_jobs import GlassdoorJobs

client = GlassdoorJobs(api_key="sk_live_...")   # or set SCRAPIER_API_KEY

for job in client.iter_jobs("data scientist", location="New York",
                            max_items=60):
    print(job["job_title"], job["company_name"],
          job["job_location"]["city"], job["company_size"])
```

The same code is in [`examples/quickstart.py`](examples/quickstart.py).

## Use cases

- **Job market research**
- **Sales hiring signals**
- **Company enrichment**
- **Job board building**

## What it does

Walks Glassdoor job listings, thirty a page. Each row is a listing
**and** the employer: company size, revenue, industry, headquarters,
website, LinkedIn follower count, and the full description in both text
and HTML. Where Glassdoor exposes it you also get the recruiter.

That is the reason to use this endpoint -- one request answers questions
that would otherwise need a second source.

Wraps the `glassdoor-jobs` endpoint, 30 rows a page.

## Three ways to call

```python
# 1. A list. For scripts and one-liners.
rows = client.jobs(query, max_items=100)

# 2. A generator. Streams, so you can stop early and stop paying.
for row in client.iter_jobs(query):
    handle(row)

# 3. A page at a time. You hold the cursor, so you can resume later.
page = client.jobs_page(query)
save(page.items)
while page.has_more:
    page = client.jobs_page(cursor=page.next_cursor)
    save(page.items)
```

A `Page` carries the rows plus the envelope:

```python
page.items          # the rows
page.next_cursor    # opaque string, or None
page.has_more       # bool
page.raw_responses  # upstream payloads, when raw_data=True
page.data           # the whole envelope
len(page)           # number of rows
```

## Fields you actually get back

Observed on live responses, not copied from a schema.

| Field | Notes |
|---|---|
| `job_title`, `job_normalized_title` | as posted, and Glassdoor's normalised form |
| `job_id`, `job_url` | identity |
| `job_description`, `job_description_html` | the full text, both ways |
| `job_salary` | **a dict with no figure in it** -- see the quirks |
| `job_location` | **a dict**, not a string -- ``{'unknown': 'Ridgefield, CT', 'city': 'ridgefield', 'country': 'us', 'zip': '06877'}`` |
| `job_remote` | whether remote. Frequently ``None`` |
| `job_posted_date` | when |
| `job_job_types`, `job_levels` | employment type and seniority |
| `job_sponsored` | **a paid placement** -- filter these for organic results |
| `job_benefits_tags`, `job_shifts_and_schedule_tags` | perks and schedule |
| `job_poster_first_name`, `job_poster_last_name`, `job_poster_linkedin_profile_url` | the recruiter, where Glassdoor exposes them |
| `company_name`, `company_short_name`, `company_url`, `company_website` | the employer |
| `company_description`, `company_tag_line` | copy |
| `company_size`, `company_sizes_str`, `company_revenue` | headcount and revenue. Frequently ``None`` / ``"Unknown"`` |
| `company_industries`, `company_headquarters_location`, `company_locations` | what they do and where |
| `company_linkedin_follower_count`, `company_logo` | extras |
| `all` | the unparsed blob, as a dict. ``all["header"]`` carries ``ageInDays``, ``easyApply``, ``isSponsoredJob``, ``expired`` and ``jobLink``, which no top-level field exposes |

## Options

| Argument | What it does |
|---|---|
| `location` | Free-text city or region, resolved to Glassdoor's own numeric location id for you. |
| `site` | Which Glassdoor storefront to search, as a full host -- ``https://www.glassdoor.de``. Defaults to the US site. The wire calls this ``base_url``; renamed here so it cannot be confused with the Scrapier API root. |
| `radius` | Distance around ``location``, **in kilometres**, and only one of the fixed set the endpoint accepts -- 0, 6, 12, 18, 31, 62, 124. Anything else is rejected. It is km even on the US storefront. |
| `company_name` | Substring match on the employer name. Applied after fetching, so it narrows the page rather than the search. |
| `min_salary` | Minimum salary in the site's own currency. 0 means no filter. |
| `max_salary` | Maximum salary, same units. |
| `include_no_salary_job` | Keep listings with no salary figure. Documented as off by default, but see the quirks -- it made no observable difference when measured. |
| `posted_within` | Maximum listing age in days, or ``ANY``. The wire calls this ``from_age``, which does not say it is days. One of: `ANY`, `1`, `3`, `7`, `14`, `30`. |
| `job_type` | Employment type. Note that ``internship``, ``entrylevel`` and ``apprenticeship`` drive Glassdoor's *seniority* filter rather than its employment type. One of: `all`, `fulltime`, `parttime`, `contract`, `temporary`, `temp-to-hire`, `internship`, `entrylevel`, `apprenticeship`. |
| `seniority_type` | Explicit seniority filter. Overrides the seniority that ``job_type`` implies. |
| `industry_type` | A symbolic industry such as ``FINANCIAL``, or a numeric Glassdoor ``industryNId``. ``ALL`` for no filter. |
| `domain_type` | A symbolic job family such as ``ENGINEERING``, or a numeric ``sgocId``. |
| `employer_size` | Headcount bucket. One of: `ALL`, `TINY`, `SMALL`, `MEDIUM`, `LARGE`, `HUGE`. |
| `application_type` | Glassdoor's application-route filter. |
| `remote_only` | ``True`` for remote and work-from-home listings only. Leave it out for no filter -- unlike most booleans here, ``False`` is not the same as unset. |
| `min_rating` | Minimum employer rating, e.g. ``4.0``. |

## Quirks worth knowing

**``job_salary`` never contains a salary figure.** Measured across 60
rows it is always a dict of ``currency``, ``currency_symbol``,
``pay_period`` and ``estimated``, with no amount. So you can learn that
a role pays annually in USD but not what it pays. The ``min_salary`` /
``max_salary`` filters still narrow the search server-side; the number
just does not come back.

**An empty result is a real answer, and it depends on the keyword *and*
the storefront.** Measured: ``"data engineer"`` returns zero rows on
every casing and in every location tried, while ``"data scientist"``
returns thirty with no location and thirty for New York -- but four for
London on ``glassdoor.co.uk`` and zero for Berlin on ``glassdoor.de``.
The non-US storefronts return far thinner results. None of this raises;
you get an empty page. If a keyword comes back empty, try a near synonym
before debugging.

**``radius`` is a fixed set, in kilometres** -- 0, 6, 12, 18, 31, 62,
124 -- even on the US site. Anything else is rejected server-side.

**``include_no_salary_job`` is documented but unobservable.** The API
describes it as off by default and as a client-side filter on listings
with no salary figure. It made no difference to the row count on any
query tried. Pass it to be explicit; do not rely on it.

The employer is merged into the listing with flat ``job_*`` and
``company_*`` prefixes rather than nested, and the employer fields are
often empty.

``company_name`` filters after fetching, so it narrows the page you
already paid for rather than making a broad keyword cheaper.

## Controlling what you spend

Each page is a billable request, so bound a broad walk:

```python
client.jobs(query, max_items=200)   # stop after 200 rows
client.jobs(query, max_pages=5)     # stop after 5 requests
```

`max_items` truncates mid-page rather than buying another page to fill a
quota. Checking your balance is free:

```python
print(client.credits())
print(client.account())
```

## Async

`AsyncGlassdoorJobs` exposes every method `GlassdoorJobs` does, with
identical arguments.

```python
import asyncio
from scrapier_glassdoor_jobs import AsyncGlassdoorJobs

async def main():
    async with AsyncGlassdoorJobs() as client:
        rows = await client.jobs(query)

asyncio.run(main())
```

## Bulk jobs

For hundreds of inputs, submit one background job instead of paging:

```python
job = client.bulk([...], max_items=1000)   # up to 10,000 per input
print(job.job_id, job.status)

rows = job.wait(timeout=1800, poll_interval=5)
```

Reattach from another process with `client.job(job_id)`, then read
`job.data`.

Submits are deduplicated server-side on the request parameters, so an
identical submit returns the job the first one created — including when
that job **failed**. Vary a parameter to force a fresh attempt.

## Errors

Everything derives from `ScrapierError`, so one `except` can catch the
lot while you still get to be specific when it matters.

```python
from scrapier_glassdoor_jobs import InsufficientCreditsError, RateLimitError, ScrapierError

try:
    rows = client.jobs(query)
except InsufficientCreditsError as exc:
    print(f"out of credits: {exc.balance} left, {exc.required} needed")
except RateLimitError as exc:
    print(f"slow down for {exc.retry_after}s")
except ScrapierError as exc:
    print(f"something else: {exc}")
```

| Exception | When |
|---|---|
| `ConfigurationError` | no API key, or a reserved parameter was passed |
| `TransportError` | the request never got a response |
| `BadRequestError` | 400 — bad input |
| `AuthenticationError` | 401 — bad or missing key |
| `InsufficientCreditsError` | 402 with a balance — carries `.balance` and `.required` |
| `NotFoundError` | 404 |
| `RateLimitError` | 429 — carries `.retry_after` |
| `ScrapeTimeoutError` | 504 — the scrape itself ran out of time |
| `ServiceUnavailableError` | 503 |
| `ServerError` | 5xx |
| `JobFailedError` | a bulk job finished in `failed` — carries `.errors` |
| `APIError` | the base for anything with a status code |

429, 503, 5xx and transport failures are retried automatically with
jittered backoff that honours `Retry-After`. 400, 401, 404 and a 402
about your balance are not — retrying those only wastes time.

## Command line

```bash
export SCRAPIER_API_KEY=sk_live_...

scrapier-glassdoor-jobs <query> --max-items 50 --jsonl
```

JSON on stdout and nothing else, so it pipes. Global flags (`--api-key`,
`--base-url`, `--timeout`, `--jsonl`, `--indent`) work anywhere on the
line. Exit codes: `0` success, `2` usage or configuration, `3` API
error.

## Client reference

```python
GlassdoorJobs(
    api_key=None,        # falls back to $SCRAPIER_API_KEY
    base_url=None,       # falls back to $SCRAPIER_BASE_URL, then the default
    timeout=160.0,
    max_retries=3,       # for 429/503/5xx and transport failures
    http_client=None,    # bring your own httpx.Client
)
```

The key is sent in the `X-API-Key` header only — never in a URL or a
request body, so it will not end up in a proxy log.

Every call also accepts `method="GET"` if you would rather the
parameters went in the query string, `use_proxy=True` to route the
scrape through Scrapier's proxy pool, and `raw_data=True` to get the
upstream payloads instead of parsed rows.

Python 3.9+. The only dependency is `httpx`. Ships `py.typed`.

## FAQ

### Is this Glassdoor Jobs Scraper free?
The client code is MIT-licensed. It needs a Scrapier API key, and requests are
billed in credits; failed requests are not billed. See
[pricing](https://scrapier.io/pricing?utm_source=github&utm_medium=referral&utm_content=glassdoor-jobs-scraper). You can start without a credit card.

### Do I need proxies or a headless browser?
No. The scrape runs on Scrapier's servers and returns JSON.

### How do I scrape in bulk?
Use [bulk jobs](#bulk-jobs): submit many inputs as one background job, then `job.wait()`.

### Can an AI agent use this?
Yes. See [`AGENTS.md`](AGENTS.md), or connect the
[Scrapier MCP server](https://docs.scrapier.io/ai/mcp/?utm_source=github&utm_medium=referral&utm_content=glassdoor-jobs-scraper).

## More from Scrapier

180+ endpoints across 35+ platforms: [browse them all](https://github.com/get-scrapier).

## Support

[Open an issue](https://github.com/get-scrapier/Glassdoor-Jobs-Scraper/issues) or read the [docs](https://docs.scrapier.io/?utm_source=github&utm_medium=referral&utm_content=glassdoor-jobs-scraper).

## License

MIT. See [LICENSE](LICENSE).
