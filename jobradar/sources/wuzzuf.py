"""Wuzzuf - the richest source for the Suez governorate.

We read the public "Jobs in Suez" listing, which covers Suez city, Ain Sokhna,
Zaafarana and Ataka. Each page is one request; the listing is small (a few
pages), so a full sweep stays cheap.

Wuzzuf's markup uses generated class names (css-xxxx), so the parser never
keys off a class name: it finds job links, then walks up to the card that
contains exactly one of them.
"""

import re
from urllib.parse import urljoin

from ..htmldom import parse
from ..net import BlockedError
from .base import Job, SourceResult, clean, parse_years, url_for

NAME = "wuzzuf"
LABEL = "Wuzzuf (Suez governorate)"

DATE_PATTERN = re.compile(
    r"(just now|today|yesterday|\d+\s+(?:minute|hour|day|week|month)s?\s+ago)",
    re.IGNORECASE,
)
JOB_LINK = "/jobs/p/"


def fetch(cfg, fetcher, verbose=False):
    result = SourceResult(source=NAME)
    template = cfg["url_template"]
    seen_urls = set()

    for page in range(1, int(cfg.get("max_pages", 3)) + 1):
        url = url_for(template, cfg.get("region"), page=page)
        try:
            html = fetcher.get(url)
        except BlockedError as exc:
            result.status = "blocked"
            result.detail = str(exc)
            break
        except Exception as exc:  # network hiccup on one page: keep what we have
            result.status = "error" if not result.jobs else "ok"
            result.detail = str(exc)
            break

        page_jobs = parse_listing(html, url)
        fresh = [job for job in page_jobs if job.url not in seen_urls]
        for job in fresh:
            seen_urls.add(job.url)
        result.jobs.extend(fresh)
        if not fresh:
            break  # ran past the last page

    if result.status == "ok" and not result.jobs:
        result.status = "empty"
    return result


def parse_listing(html, base_url):
    """Extract every job card from one listing page."""
    document = parse(html)
    jobs = []

    for anchor in document.find_all("a", pred=lambda n: JOB_LINK in n.get("href")):
        href = anchor.get("href")
        if not href.startswith(JOB_LINK):
            continue  # only the title link, not tags or related links
        title = clean(anchor.text())
        if not title:
            continue

        card = _card_for(anchor)
        job = Job(
            source=NAME,
            title=title,
            url=urljoin(base_url, href.split("?")[0]),
        )

        company_anchor = card.find("a", pred=lambda n: "/jobs/careers/" in n.get("href")
                                   and clean(n.text()))
        if company_anchor is not None:
            job.company = clean(company_anchor.text()).rstrip("-").strip()

        meta = company_anchor.parent if company_anchor is not None else card
        for span in meta.find_all("span"):
            text = clean(span.text())
            if text and text != job.company and not DATE_PATTERN.fullmatch(text):
                job.location = text
                break

        card_text = card.text()
        date_match = DATE_PATTERN.search(card_text)
        if date_match:
            job.posted = date_match.group(1)

        job.tags = _tags(card)
        job.years_min, job.years_max = parse_years(card_text)
        jobs.append(job)

    return jobs


def _card_for(anchor):
    """Climb from the title link to the card holding exactly this one job."""
    node = anchor
    for _ in range(6):
        parent = node.parent
        if parent is None:
            break
        others = [a for a in parent.find_all("a", pred=lambda n: JOB_LINK in n.get("href"))
                  if a.get("href") != anchor.get("href")]
        if others:
            break
        node = parent
    return node


def _tags(card):
    """Short labels the card prints: Full Time, On-site, Experienced..."""
    tags = []
    for span in card.find_all("span"):
        text = clean(span.text())
        if text and len(text) <= 24 and text not in tags:
            tags.append(text)
    return tags[:6]
