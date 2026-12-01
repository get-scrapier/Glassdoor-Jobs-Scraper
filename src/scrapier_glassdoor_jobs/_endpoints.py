"""The one endpoint this package wraps: ``glassdoor-jobs``.

It is cursor paginated: the cursor locks the input and every filter in.

``ITEMS_KEY`` is the envelope key holding the rows, taken from a live
response rather than from a schema.
"""
from __future__ import annotations

from typing import NamedTuple, Tuple

__all__ = [
    "Endpoint",
    "ENDPOINT",
    "SLUG",
    "ITEMS_KEY",
    "TERMINAL_JOB_STATUSES",
    "BULK_INPUT_KEY",
    "POSTED_WITHIN_VALUES",
    "JOB_TYPE_VALUES",
    "EMPLOYER_SIZE_VALUES",
]


class Endpoint(NamedTuple):
    """Where to send, what to read back, and how long the server allows."""

    slug: str
    items_key: str
    timeout_sec: int
    paginated: bool


#: ``glassdoor-jobs`` - Glassdoor Jobs.
ENDPOINT = Endpoint(
    slug="glassdoor-jobs",
    items_key="jobs",
    timeout_sec=100,
    paginated=True,
)

#: Convenience aliases.
SLUG = ENDPOINT.slug
ITEMS_KEY = ENDPOINT.items_key

#: Statuses a v1 job never leaves.
TERMINAL_JOB_STATUSES = frozenset({"completed", "failed", "partial"})

#: What the array of inputs is called on the v1 job form.
BULK_INPUT_KEY = "queries"

# ── accepted values, so you can validate before spending a request ────

#: ``posted_within`` - Maximum listing age in days, or ``ANY``. The wire calls this ``from_age``, which does not say it is days.
POSTED_WITHIN_VALUES: Tuple[str, ...] = ("ANY", "1", "3", "7", "14", "30")

#: ``job_type`` - Employment type. Note that ``internship``, ``entrylevel`` and ``apprenticeship`` drive Glassdoor's *seniority* filter ra
JOB_TYPE_VALUES: Tuple[str, ...] = (
    "all", "fulltime", "parttime", "contract", "temporary",
    "temp-to-hire", "internship", "entrylevel", "apprenticeship",
)

#: ``employer_size`` - Headcount bucket.
EMPLOYER_SIZE_VALUES: Tuple[str, ...] = ("ALL", "TINY", "SMALL", "MEDIUM", "LARGE", "HUGE")
