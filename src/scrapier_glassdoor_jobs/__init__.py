"""Official Python client for the Scrapier ``glassdoor-jobs`` endpoint.

Scrape Glassdoor job listings with the employer's profile on every row.

Walks Glassdoor job listings, thirty a page. Each row is a listing
**and** the employer: company size, revenue, industry, headquarters,
website, LinkedIn follower count, and the full description in both text
and HTML. Where Glassdoor exposes it you also get the recruiter.

That is the reason to use this endpoint -- one request answers questions
that would otherwise need a second source.

::

    from scrapier_glassdoor_jobs import GlassdoorJobs

    client = GlassdoorJobs(api_key="sk_live_...")   # or $SCRAPIER_API_KEY

    for job in client.iter_jobs("data scientist", location="New York",
                                max_items=60):
        print(job["job_title"], job["company_name"],
              job["job_location"]["city"], job["company_size"])

For many inputs at once there is ``client.bulk(...)``, which submits a
background job instead of paging.

:class:`AsyncGlassdoorJobs` is the same surface, awaited.

One package per endpoint: this one wraps ``glassdoor-jobs`` and nothing
else. See the README for the other Scrapier endpoint packages.

Create a key at https://app.scrapier.io/dashboard/api-keys.
"""
from ._endpoints import ENDPOINT, ITEMS_KEY, SLUG, BULK_INPUT_KEY, POSTED_WITHIN_VALUES, JOB_TYPE_VALUES, EMPLOYER_SIZE_VALUES
from ._http import DEFAULT_BASE_URL, ENV_API_KEY, ENV_BASE_URL
from ._version import __version__
from .async_client import AsyncGlassdoorJobs
from .client import GlassdoorJobs
from .errors import (
    APIError,
    AuthenticationError,
    BadRequestError,
    ConfigurationError,
    InsufficientCreditsError,
    JobFailedError,
    NotFoundError,
    RateLimitError,
    ScrapeTimeoutError,
    ScrapierError,
    ServerError,
    ServiceUnavailableError,
    TransportError,
)
from .jobs import AsyncJob, Job
from .models import Page

__all__ = [
    "__version__",
    "GlassdoorJobs",
    "AsyncGlassdoorJobs",
    "Page",
    "Job",
    "AsyncJob",
    "ScrapierError",
    "ConfigurationError",
    "TransportError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "NotFoundError",
    "RateLimitError",
    "ServiceUnavailableError",
    "ScrapeTimeoutError",
    "ServerError",
    "JobFailedError",
    "DEFAULT_BASE_URL",
    "ENV_API_KEY",
    "ENV_BASE_URL",
    "ENDPOINT",
    "SLUG",
    "ITEMS_KEY",
    "BULK_INPUT_KEY",
    "POSTED_WITHIN_VALUES",
    "JOB_TYPE_VALUES",
    "EMPLOYER_SIZE_VALUES",
]
