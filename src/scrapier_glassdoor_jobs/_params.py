"""Request payload builders, shared by the sync and async clients.

The method signatures are duplicated between the two clients on purpose
- that is the public surface, and editors need it spelled out - but the
payload each one sends is built here exactly once, so the two can never
drift apart.

Every client-argument to wire-parameter rename lives in this module and
nowhere else:

* ``query`` -> ``queries``
* ``site`` -> ``base_url``
* ``posted_within`` -> ``from_age``
* ``employer_size`` -> ``employer_sizes``
* ``remote_only`` -> ``remote_work_type``
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Sequence, Union

from ._http import normalize_inputs as _inputs
from .errors import ScrapierError

__all__ = ["require", "build", "bulk_build"]


def require(value: Any, cursor: Optional[str], method_name: str) -> None:
    """Fail early when the input is missing and there is no cursor.

    Raising beats sending a request that is certain to come back 400: a
    rejected request still costs a round trip and reads like a server
    fault.
    """
    if not value and not cursor:
        raise ScrapierError(
            f"{method_name}() needs query (or a cursor)."
        )


def build(
    query: Any = None,
    location: Optional[str] = None,
    site: Optional[str] = None,
    radius: Optional[int] = None,
    company_name: Optional[str] = None,
    min_salary: Optional[int] = None,
    max_salary: Optional[int] = None,
    include_no_salary_job: Optional[bool] = None,
    posted_within: Optional[str] = None,
    job_type: Optional[str] = None,
    seniority_type: Optional[str] = None,
    industry_type: Optional[str] = None,
    domain_type: Optional[str] = None,
    employer_size: Optional[str] = None,
    application_type: Optional[str] = None,
    remote_only: Optional[bool] = None,
    min_rating: Optional[Union[float, str]] = None,
    cursor: Optional[str] = None,
    use_proxy: Optional[bool] = None,
    raw_data: Optional[bool] = None,
) -> Dict[str, Any]:
    """The payload for one page."""
    return {
        "queries": query,
        "location": location,
        "base_url": site,
        "radius": radius,
        "company_name": company_name,
        "min_salary": min_salary,
        "max_salary": max_salary,
        "include_no_salary_job": include_no_salary_job,
        "from_age": posted_within,
        "job_type": job_type,
        "seniority_type": seniority_type,
        "industry_type": industry_type,
        "domain_type": domain_type,
        "employer_sizes": employer_size,
        "application_type": application_type,
        "remote_work_type": remote_only,
        "min_rating": min_rating,
        "cursor": cursor,
        "use_proxy": use_proxy,
        "raw_data": raw_data,
    }


def bulk_build(
    queries: Union[Any, Sequence[Any]],
    location: Optional[str] = None,
    site: Optional[str] = None,
    radius: Optional[int] = None,
    company_name: Optional[str] = None,
    min_salary: Optional[int] = None,
    max_salary: Optional[int] = None,
    include_no_salary_job: Optional[bool] = None,
    posted_within: Optional[str] = None,
    job_type: Optional[str] = None,
    seniority_type: Optional[str] = None,
    industry_type: Optional[str] = None,
    domain_type: Optional[str] = None,
    employer_size: Optional[str] = None,
    application_type: Optional[str] = None,
    remote_only: Optional[bool] = None,
    min_rating: Optional[Union[float, str]] = None,
    max_items: Optional[int] = None,
    use_proxy: Optional[bool] = None,
) -> Dict[str, Any]:
    """The payload for one v1 job submission."""
    return {
        "queries": _inputs(queries),
        "location": location,
        "base_url": site,
        "radius": radius,
        "company_name": company_name,
        "min_salary": min_salary,
        "max_salary": max_salary,
        "include_no_salary_job": include_no_salary_job,
        "from_age": posted_within,
        "job_type": job_type,
        "seniority_type": seniority_type,
        "industry_type": industry_type,
        "domain_type": domain_type,
        "employer_sizes": employer_size,
        "application_type": application_type,
        "remote_work_type": remote_only,
        "min_rating": min_rating,
        "max_items": max_items,
        "use_proxy": use_proxy,
    }
