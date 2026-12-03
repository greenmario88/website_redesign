"""HTTP session wrapper: robots.txt, politeness delay, retries."""
import logging
import math
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests

from .config import (MAX_RETRIES, MEDIA_HOST_DELAY, REQUEST_TIMEOUT, USER_AGENT)
from .urls import is_site_host

log = logging.getLogger(__name__)
RETRY_STATUSES = {429, 500, 502, 503, 504}
REDIRECT_STATUSES = {301, 302, 303, 307, 308}
MAX_REDIRECTS = 5


class Fetcher:
    def __init__(self, delay: float, user_agent: str = USER_AGENT, timeout=REQUEST_TIMEOUT,
                 max_retries: int = MAX_RETRIES, session=None, sleep=time.sleep):
        self.delay = delay
        self.user_agent = user_agent
        self.timeout = timeout
        self.max_retries = max_retries
        self.sleep = sleep
        if session is None:
            session = requests.Session()
            session.headers["User-Agent"] = user_agent
        self.session = session
        self.requests_made: list[str] = []
        self.last_status: int | None = None
        self.blocked_redirect: str | None = None
        self._last_time = {"site": None, "other": None}
        self._robots: dict[tuple, RobotFileParser] = {}
        self._robots_lines: dict[tuple, list[str]] = {}
        self._loading: set[tuple] = set()

    # ------------------------------------------------------------ robots
    def _robots_for(self, url: str):
        parts = urlsplit(url)
        key = (parts.scheme, parts.netloc.lower())
        if key in self._robots:
            return self._robots[key]
        if key in self._loading:
            return None
        self._loading.add(key)
        try:
            resp = self.get(f"{parts.scheme}://{parts.netloc}/robots.txt")
            rp = RobotFileParser()
            lines: list[str] = []
            if resp is not None:
                try:
                    lines = resp.text.splitlines()
                except Exception:  # noqa: BLE001
                    lines = []
                rp.parse(lines)
            else:
                if self.last_status != 404:
                    log.warning("robots.txt unavailable for %s (status %s); allowing all",
                                key[1], self.last_status)
                rp.parse([])
            self._robots[key] = rp
            self._robots_lines[key] = lines
            return rp
        finally:
            self._loading.discard(key)

    def robots_lines(self, url: str) -> list[str]:
        """Raw robots.txt lines for the host of `url` (cached; fetched at most once)."""
        self._robots_for(url)
        parts = urlsplit(url)
        return self._robots_lines.get((parts.scheme, parts.netloc.lower()), [])

    def allowed(self, url: str) -> bool:
        # Off-site media hosts (CDNs) are not robots-checked: robots.txt of the site
        # does not govern third-party hosts, and we never crawl pages there.
        parts = urlsplit(url)
        if not is_site_host(parts.hostname or ""):
            return True
        rp = self._robots_for(url)
        if rp is None:
            return True
        return rp.can_fetch(self.user_agent, url)

    def crawl_delay(self) -> float:
        delay = self.delay
        for key in list(self._robots):
            if is_site_host(key[1]):
                cd = self._robots[key].crawl_delay(self.user_agent)
                if cd is not None:
                    try:
                        delay = max(delay, float(cd))
                    except (TypeError, ValueError):
                        pass
        return delay

    # ------------------------------------------------------------ get
    def _wait(self, url: str) -> None:
        kind = "site" if is_site_host(urlsplit(url).hostname or "") else "other"
        gap = self.crawl_delay() if kind == "site" else MEDIA_HOST_DELAY
        last = self._last_time[kind]
        if last is not None:
            remaining = gap - (time.monotonic() - last)
            if remaining > 0:
                self.sleep(remaining)
        self._last_time[kind] = time.monotonic()

    def get(self, url: str, stream: bool = False, redirect_ok=None):
        """GET `url`, following redirects one hop at a time.

        Each hop goes through the politeness delay and `requests_made`. If
        `redirect_ok` is given, every redirect target must pass it before it is
        requested; otherwise None is returned and `blocked_redirect` names the
        refused target.
        """
        self.blocked_redirect = None
        current = url
        for _hop in range(MAX_REDIRECTS + 1):
            resp = self._get_once(current, stream)
            if resp is None or resp.status_code not in REDIRECT_STATUSES:
                return resp
            location = resp.headers.get("Location")
            resp.close()
            if not location:
                log.info("GET %s -> %s without Location", current, resp.status_code)
                return None
            target = urljoin(current, location)
            if redirect_ok is not None and not redirect_ok(target):
                log.info("GET %s: refusing redirect to %s", current, target)
                self.blocked_redirect = target
                return None
            current = target
        log.warning("GET %s: more than %d redirects", url, MAX_REDIRECTS)
        return None

    def _get_once(self, url: str, stream: bool):
        attempt = 0
        while True:
            self._wait(url)
            self.requests_made.append(url)
            resp = None
            retry_after = None
            try:
                resp = self.session.get(url, timeout=self.timeout, allow_redirects=False, stream=stream)
                self.last_status = resp.status_code
                if 200 <= resp.status_code < 300 or resp.status_code in REDIRECT_STATUSES:
                    return resp
                if resp.status_code not in RETRY_STATUSES:
                    log.info("GET %s -> %s", url, resp.status_code)
                    resp.close()
                    return None
                retry_after = parse_retry_after(resp.headers.get("Retry-After"))
                resp.close()
                reason = f"HTTP {resp.status_code}"
            except requests.RequestException as exc:
                self.last_status = None
                reason = f"{type(exc).__name__}: {exc}"
            if attempt >= self.max_retries:
                log.warning("GET %s failed after %d attempts (%s)", url, attempt + 1, reason)
                return None
            backoff = retry_after if retry_after is not None else float(2 ** attempt)
            log.info("GET %s: %s; retrying in %.1fs", url, reason, backoff)
            self.sleep(backoff)
            attempt += 1


def parse_retry_after(value) -> float | None:
    """Seconds from a numeric Retry-After header, clamped to [0, 30]; None if unusable."""
    if not value:
        return None
    try:
        secs = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(secs):
        return None
    return min(max(secs, 0.0), 30.0)
