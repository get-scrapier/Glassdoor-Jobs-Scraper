"""Synchronous client for ``glassdoor-jobs``."""
from __future__ import annotations

import time
from typing import Any, Dict, Iterator, List, Optional, Sequence, Union

import httpx

from . import _endpoints as ep
from . import _http
from . import _params as p
from .jobs import Job
from .models import Page

__all__ = ["GlassdoorJobs"]

# Options the cursor does NOT record, so they must be resent on every page
# of a walk. The input and every filter are captured on the first call.
_UNLOCKED = ("use_proxy", "raw_data")


class GlassdoorJobs:
    """Glassdoor Jobs from the Scrapier API.

    Scrape Glassdoor job listings with the employer's profile on every
    row.

    Walks Glassdoor job listings, thirty a page. Each row is a listing
    **and** the employer: company size, revenue, industry, headquarters,
    website, LinkedIn follower count, and the full description in both
    text and HTML. Where Glassdoor exposes it you also get the recruiter.

    That is the reason to use this endpoint -- one request answers
    questions that would otherwise need a second source.

    Every call is authenticated with your Scrapier API key, sent in the
    ``X-API-Key`` header. The key is read from the ``api_key`` argument
    or, failing that, the ``SCRAPIER_API_KEY`` environment variable.

    ::

        with GlassdoorJobs(api_key="sk_live_...") as client:
            for job in client.iter_jobs("data scientist", location="New York",
                                        max_items=60):
                print(job["job_title"], job["company_name"],
                      job["job_location"]["city"], job["company_size"])

    Worth knowing before you parse the output:

    * **``job_salary`` never contains a salary figure.** Measured across 60
      rows it is always a dict of ``currency``, ``currency_symbol``,
      ``pay_period`` and ``estimated``, with no amount. So you can learn that a
      role pays annually in USD but not what it pays. The ``min_salary`` /
      ``max_salary`` filters still narrow the search server-side; the number
      just does not come back.

    * **An empty result is a real answer, and it depends on the keyword *and*
      the storefront.** Measured: ``"data engineer"`` returns zero rows on
      every casing and in every location tried, while ``"data scientist"``
      returns thirty with no location and thirty for New York -- but four for
      London on ``glassdoor.co.uk`` and zero for Berlin on ``glassdoor.de``.
      The non-US storefronts return far thinner results. None of this raises;
      you get an empty page. If a keyword comes back empty, try a near synonym
      before debugging.

    * **``radius`` is a fixed set, in kilometres** -- 0, 6, 12, 18, 31, 62, 124
      -- even on the US site. Anything else is rejected server-side.

    * **``include_no_salary_job`` is documented but unobservable.** The API
      describes it as off by default and as a client-side filter on listings
      with no salary figure. It made no difference to the row count on any
      query tried. Pass it to be explicit; do not rely on it.

    * The employer is merged into the listing with flat ``job_*`` and
      ``company_*`` prefixes rather than nested, and the employer fields are
      often empty.

    * ``company_name`` filters after fetching, so it narrows the page you
      already paid for rather than making a broad keyword cheaper.

    Args:
        api_key: Your Scrapier key. Defaults to ``$SCRAPIER_API_KEY``.
        base_url: API root. Defaults to ``$SCRAPIER_BASE_URL`` or
            ``https://proxy.scrapier.io``.
        timeout: Per-request read timeout in seconds. The server allows
            itself 100s for this endpoint.
        max_retries: Retries for 429/503/5xx and transport failures, with
            jittered backoff that honours ``Retry-After``.
        http_client: An ``httpx.Client`` to reuse.
            When given, the caller owns closing it; otherwise this client
            manages its own.

    Raises:
        ConfigurationError: No API key was found.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = 160.0,
        max_retries: int = 3,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self._config = _http.Config.build(api_key, base_url, timeout, max_retries)
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(
            timeout=self._config.http_timeout()
        )

    # ── lifecycle ─────────────────────────────────────────────────────────
    @property
    def base_url(self) -> str:
        return self._config.base_url

    def close(self) -> None:
        """Close the underlying connection pool, if this client owns it."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "GlassdoorJobs":
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<GlassdoorJobs base_url={self._config.base_url!r}>"

    # ── transport ─────────────────────────────────────────────────────────
    def _send(self, endpoint: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Send one request, retrying what is worth retrying."""
        headers = dict(self._config.headers())
        headers.update(request.pop("headers", None) or {})
        attempt = 0
        while True:
            response: Optional[httpx.Response] = None
            try:
                response = self._client.request(
                    headers=headers, timeout=self._config.http_timeout(), **request
                )
            except httpx.HTTPError as exc:
                if not _http.should_retry(None, attempt, self._config.max_retries):
                    raise _http.wrap_transport_error(exc, endpoint) from exc
            else:
                if not _http.should_retry(response, attempt, self._config.max_retries):
                    return _http.raise_for_response(response, endpoint)
            time.sleep(_http.backoff_delay(attempt, response))
            attempt += 1

    # ── account ───────────────────────────────────────────────────────────
    def account(self) -> Dict[str, Any]:
        """Who your Scrapier key belongs to, and what it has left. Free."""
        return self._send("me", _http.account_request(self._config))

    def credits(self) -> Optional[int]:
        """Credit balance on this key, or ``None`` if the API did not report one.

        One request to ``/me``, free.
        """
        return (self.account().get("credits") or {}).get("balance")

    # ── generic access ────────────────────────────────────────────────────
    def fetch(
        self,
        params: Optional[Dict[str, Any]] = None,
        *,
        method: str = "POST",
    ) -> Page:
        """Call the endpoint with a raw payload and return one :class:`Page`.

        An escape hatch for parameters this version does not wrap yet.
        """
        body = self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params or {}, method)
        )
        return _http.to_page(body, ep.SLUG, ep.ITEMS_KEY)

    def _page(
        self, params: Dict[str, Any], method: str, items_key: Optional[str] = None
    ) -> Page:
        body = self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params, method)
        )
        return _http.to_page(body, ep.SLUG, items_key or ep.ITEMS_KEY)

    def _walk(
        self,
        params: Dict[str, Any],
        *,
        max_items: Optional[int],
        max_pages: Optional[int],
        method: str,
        items_key: Optional[str] = None,
        carry: Sequence[str] = (),
    ) -> Iterator[Dict[str, Any]]:
        """Yield rows across pages until the cursor runs out.

        Each extra page is a billable request, so ``max_items`` / ``max_pages``
        are the way to bound the spend of a broad walk.
        """
        if max_items is not None and max_items <= 0:
            return
        keep = tuple(_UNLOCKED) + tuple(carry)
        carried = {k: params[k] for k in keep if params.get(k) is not None}
        taken, pages, seen_cursors = 0, 0, set()
        while True:
            page = self._page(params, method, items_key)
            pages += 1
            rows, hit_limit = _http.truncate(page.items, max_items, taken)
            for row in rows:
                yield row
            taken += len(rows)
            if hit_limit or not page.has_more:
                return
            if max_pages is not None and pages >= max_pages:
                return
            cursor = page.next_cursor
            if cursor in seen_cursors:
                # A repeated cursor would loop forever; stop rather than pay
                # for the same page over and over.
                return
            seen_cursors.add(cursor)
            params = dict(carried, cursor=cursor)

    # ── bulk jobs ─────────────────────────────────────────────────────────
    def _poll(self, job_id: str) -> Dict[str, Any]:
        return self._send(f"jobs/{job_id}", _http.job_request(self._config, job_id))

    def job(self, job_id: str) -> Job:
        """Re-attach to a job submitted earlier, by id, and poll it once.

        Jobs expire, and one submitted under a different API key is not
        visible, so a stale id raises :class:`NotFoundError`.
        """
        return Job({"job": {"job_id": job_id}}, self._poll).refresh()

    def jobs_page(
        self,
        query: Optional[str] = None,
        *,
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
        method: str = "POST",
    ) -> Page:
        """One page from ``glassdoor-jobs`` - 30 rows, envelope included.

        The envelope is on :class:`Page`, so you can hold the cursor
        yourself and resume later.

        Args:
            query: Search keyword. Required unless ``cursor`` is given.
            location: Free-text city or region, resolved to Glassdoor's own
                    numeric location id for you.
            site: Which Glassdoor storefront to search, as a full host --
                    ``https://www.glassdoor.de``. Defaults to the US site. The
                    wire calls this ``base_url``; renamed here so it cannot be
                    confused with the Scrapier API root.
            radius: Distance around ``location``, **in kilometres**, and
                    only one of the fixed set the endpoint accepts -- 0, 6, 12,
                    18, 31, 62, 124. Anything else is rejected. It is km even
                    on the US storefront.
            company_name: Substring match on the employer name. Applied
                    after fetching, so it narrows the page rather than the
                    search.
            min_salary: Minimum salary in the site's own currency. 0 means
                    no filter.
            max_salary: Maximum salary, same units.
            include_no_salary_job: Keep listings with no salary figure.
                    Documented as off by default, but see the quirks -- it made
                    no observable difference when measured.
            posted_within: Maximum listing age in days, or ``ANY``. The
                    wire calls this ``from_age``, which does not say it is
                    days.
                One of :data:`POSTED_WITHIN_VALUES` -- ANY, 1, 3, 7, ....
            job_type: Employment type. Note that ``internship``,
                    ``entrylevel`` and ``apprenticeship`` drive Glassdoor's
                    *seniority* filter rather than its employment type.
                One of :data:`JOB_TYPE_VALUES` -- all, fulltime, parttime, contract, ....
            seniority_type: Explicit seniority filter. Overrides the
                    seniority that ``job_type`` implies.
            industry_type: A symbolic industry such as ``FINANCIAL``, or a
                    numeric Glassdoor ``industryNId``. ``ALL`` for no filter.
            domain_type: A symbolic job family such as ``ENGINEERING``, or
                    a numeric ``sgocId``.
            employer_size: Headcount bucket.
                One of :data:`EMPLOYER_SIZE_VALUES` -- ALL, TINY, SMALL, MEDIUM, ....
            application_type: Glassdoor's application-route filter.
            remote_only: ``True`` for remote and work-from-home listings
                    only. Leave it out for no filter -- unlike most booleans
                    here, ``False`` is not the same as unset.
            min_rating: Minimum employer rating, e.g. ``4.0``.
            cursor: ``next_cursor`` from the previous page.
        """
        p.require(query, cursor, "jobs_page")
        return self._page(
            p.build(
                query,
                location,
                site,
                radius,
                company_name,
                min_salary,
                max_salary,
                include_no_salary_job,
                posted_within,
                job_type,
                seniority_type,
                industry_type,
                domain_type,
                employer_size,
                application_type,
                remote_only,
                min_rating,
                cursor,
                use_proxy,
                raw_data,
            ),
            method,
        )

    def iter_jobs(
        self,
        query: Any,
        *,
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
        max_pages: Optional[int] = None,
        use_proxy: Optional[bool] = None,
        method: str = "POST",
    ) -> Iterator[Dict[str, Any]]:
        """Walk ``glassdoor-jobs``, yielding one row at a time.

        Streaming, so you can stop early and stop paying. Bound it with
        ``max_items`` or ``max_pages``: every page is a billable
        request.

        Args:
            query: Search keyword.
            location: Free-text city or region, resolved to Glassdoor's own
                    numeric location id for you.
            site: Which Glassdoor storefront to search, as a full host --
                    ``https://www.glassdoor.de``. Defaults to the US site. The
                    wire calls this ``base_url``; renamed here so it cannot be
                    confused with the Scrapier API root.
            radius: Distance around ``location``, **in kilometres**, and
                    only one of the fixed set the endpoint accepts -- 0, 6, 12,
                    18, 31, 62, 124. Anything else is rejected. It is km even
                    on the US storefront.
            company_name: Substring match on the employer name. Applied
                    after fetching, so it narrows the page rather than the
                    search.
            min_salary: Minimum salary in the site's own currency. 0 means
                    no filter.
            max_salary: Maximum salary, same units.
            include_no_salary_job: Keep listings with no salary figure.
                    Documented as off by default, but see the quirks -- it made
                    no observable difference when measured.
            posted_within: Maximum listing age in days, or ``ANY``. The
                    wire calls this ``from_age``, which does not say it is
                    days.
                One of :data:`POSTED_WITHIN_VALUES` -- ANY, 1, 3, 7, ....
            job_type: Employment type. Note that ``internship``,
                    ``entrylevel`` and ``apprenticeship`` drive Glassdoor's
                    *seniority* filter rather than its employment type.
                One of :data:`JOB_TYPE_VALUES` -- all, fulltime, parttime, contract, ....
            seniority_type: Explicit seniority filter. Overrides the
                    seniority that ``job_type`` implies.
            industry_type: A symbolic industry such as ``FINANCIAL``, or a
                    numeric Glassdoor ``industryNId``. ``ALL`` for no filter.
            domain_type: A symbolic job family such as ``ENGINEERING``, or
                    a numeric ``sgocId``.
            employer_size: Headcount bucket.
                One of :data:`EMPLOYER_SIZE_VALUES` -- ALL, TINY, SMALL, MEDIUM, ....
            application_type: Glassdoor's application-route filter.
            remote_only: ``True`` for remote and work-from-home listings
                    only. Leave it out for no filter -- unlike most booleans
                    here, ``False`` is not the same as unset.
            min_rating: Minimum employer rating, e.g. ``4.0``.
            max_items: Stop after this many rows. Each page is a billable
                request, so this is the main control on what a walk costs.
            max_pages: Stop after this many requests.
        """
        return self._walk(
            p.build(
                query,
                location,
                site,
                radius,
                company_name,
                min_salary,
                max_salary,
                include_no_salary_job,
                posted_within,
                job_type,
                seniority_type,
                industry_type,
                domain_type,
                employer_size,
                application_type,
                remote_only,
                min_rating,
                None,
                use_proxy,
            ),
            max_items=max_items,
            max_pages=max_pages,
            method=method,
        )

    def jobs(
        self,
        query: Any,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """:meth:`iter_jobs` collected into a list."""
        return list(self.iter_jobs(query, **kwargs))

    def bulk(
        self,
        queries: Union[Any, Sequence[Any]],
        *,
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
        idempotency_key: Optional[str] = None,
    ) -> Job:
        """Submit many inputs as one background job.

        Where :meth:`jobs` runs one scrape inside the HTTP request, this
        queues the work and hands back a
        :class:`~scrapier_glassdoor_jobs.jobs.Job` to poll - the right
        shape for hundreds of inputs.

        ::

            job = client.bulk([...], max_items=1000)
            rows = job.wait(timeout=1800)

        Args:
            queries: One input or a sequence of them.
            max_items: Rows per input, up to 10,000.
            idempotency_key: Sent as an ``Idempotency-Key`` header for
                first-party callers that honour it. Measured against
                ``proxy.scrapier.io`` it makes no difference, because
                dedupe there is already keyed on the parameters.

        Submits are deduplicated server-side on the request's own
        parameters, so an identical request returns the job the first
        one created - **including when that job failed**. Vary a
        parameter to force a fresh attempt.
        """
        body = self._send(
            ep.SLUG,
            _http.v1_request(
                self._config,
                ep.SLUG,
                p.bulk_build(
                    queries,
                    location,
                    site,
                    radius,
                    company_name,
                    min_salary,
                    max_salary,
                    include_no_salary_job,
                    posted_within,
                    job_type,
                    seniority_type,
                    industry_type,
                    domain_type,
                    employer_size,
                    application_type,
                    remote_only,
                    min_rating,
                    max_items,
                    use_proxy,
                ),
                idempotency_key,
            ),
        )
        return Job(body, self._poll)
