"""Polite HTTP fetching.

Rules this module enforces, so no individual source has to think about them:

* one request at a time, with a pause (plus a little jitter) between requests
  to the same host;
* a normal browser user agent and Accept headers, so the request looks like
  the page load a person would make;
* stop a whole source the moment a site says no (403, 429, a bot-check page)
  instead of retrying into a wall;
* one retry, only for genuine network errors.

The radar never logs in anywhere: everything it reads is a public listing page.
"""

import random
import time
from urllib.parse import urlsplit

import requests

# Text that appears in bot-check and block pages rather than real listings.
BLOCK_MARKERS = (
    "just a moment",
    "checking your browser",
    "enable javascript and cookies",
    "access denied",
    "attention required",
    "you have been blocked",
    "captcha",
    "unusual traffic",
)


class FetchError(Exception):
    """A request failed for a reason that is not a block."""


class BlockedError(FetchError):
    """The site refused us. Stop this source and move on."""


class Fetcher:
    def __init__(self, http_config, verbose=False):
        self.delay = float(http_config.get("delay_seconds", 4.0))
        self.jitter = float(http_config.get("jitter_seconds", 2.0))
        self.timeout = float(http_config.get("timeout_seconds", 30))
        self.max_retries = int(http_config.get("max_retries", 1))
        self.verbose = verbose
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": http_config.get("user_agent", "Mozilla/5.0"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
            "Connection": "keep-alive",
        })
        self._last_request_at = {}   # host -> monotonic timestamp
        self.request_count = 0

    # -- politeness ------------------------------------------------------
    def _wait_for_host(self, host, min_delay=None):
        last = self._last_request_at.get(host)
        if last is not None:
            base = max(self.delay, float(min_delay or 0))
            pause = base + random.uniform(0, self.jitter)
            elapsed = time.monotonic() - last
            if elapsed < pause:
                time.sleep(pause - elapsed)

    def _log(self, message):
        if self.verbose:
            print("    " + message)

    # -- the one public method ------------------------------------------
    def get(self, url, min_delay=None):
        """Fetch a URL and return the response text.

        min_delay lets a source ask for a slower pace than the global default
        (LinkedIn starts answering 429 if you knock more often than it likes).

        Raises BlockedError if the site refuses, FetchError if the request
        keeps failing at the network level.
        """
        host = urlsplit(url).netloc
        attempt = 0
        while True:
            self._wait_for_host(host, min_delay)
            self._log("GET %s" % url)
            try:
                response = self.session.get(url, timeout=self.timeout)
            except requests.RequestException as exc:
                attempt += 1
                if attempt > self.max_retries:
                    raise FetchError("%s: %s" % (host, exc)) from exc
                time.sleep(self.delay)
                continue
            finally:
                self._last_request_at[host] = time.monotonic()
                self.request_count += 1

            body = response.text or ""
            if response.status_code in (403, 429, 503) or _looks_like_block(body):
                raise BlockedError(
                    "%s answered %s with a block or bot-check page"
                    % (host, response.status_code)
                )
            if response.status_code >= 400:
                raise FetchError("%s answered HTTP %s" % (host, response.status_code))
            return body


def _looks_like_block(body):
    """True when a page is a bot-check wall rather than content."""
    head = body[:4000].lower()
    if len(body) < 2000 and any(marker in head for marker in BLOCK_MARKERS):
        return True
    return "<title>just a moment" in head
