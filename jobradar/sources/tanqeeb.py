"""Tanqeeb - an Arabic-first Egyptian board.

Tanqeeb's search page prints each job as an <article> whose data-* attributes
already hold clean fields (title in Arabic and English, company, governorate,
date, workplace). That makes it the most stable of the four sources to parse:
we read attributes instead of guessing at layout.

Tanqeeb ignores its own location filter on a keyword search, so the governorate
filter happens here: we keep Suez-governorate and Ain Sokhna rows and drop the
rest before they reach the scorer.
"""

from urllib.parse import quote_plus, urljoin

from ..htmldom import parse
from ..net import BlockedError
from .base import Job, SourceResult, clean, url_for

NAME = "tanqeeb"
LABEL = "Tanqeeb (Egypt, Arabic)"

BASE = "https://egypt.tanqeeb.com"
SUEZ_MARKERS = ("السويس", "السخنة", "suez", "sokhna", "suways")


def fetch(cfg, fetcher, verbose=False):
    result = SourceResult(source=NAME)
    template = cfg["url_template"]
    seen = set()
    blocked = None

    region = cfg.get("region") or {}
    for keywords in cfg.get("keywords", []):
        keywords = keywords.format(region_arabic=region.get("arabic", ""))
        url = url_for(template, region, keywords=quote_plus(keywords))
        try:
            html = fetcher.get(url)
        except BlockedError as exc:
            blocked = str(exc)
            break
        except Exception as exc:
            result.detail = str(exc)
            continue

        for job in parse_listing(html, url):
            if not in_area(job):
                continue
            if job.url in seen:
                continue
            seen.add(job.url)
            result.jobs.append(job)

    if blocked:
        result.status = "blocked"
        result.detail = blocked
    elif not result.jobs:
        result.status = "empty"
        result.detail = "no Suez-governorate rows in the keyword results"
    return result


def in_area(job):
    haystack = " ".join([job.location, " ".join(job.tags)]).lower()
    return any(marker in haystack for marker in SUEZ_MARKERS)


def parse_listing(html, base_url):
    document = parse(html)
    jobs = []

    for article in document.find_all("article", pred=lambda n: bool(n.get("data-job-id"))):
        title = clean(article.get("data-job-name-alt")) or clean(article.get("data-job-name"))
        if not title:
            continue

        location = clean(article.get("data-job-location"))
        state = clean(article.get("data-job-state"))
        if state and state not in location:
            location = ("%s - %s" % (location, state)).strip(" -")

        job = Job(
            source=NAME,
            title=title,
            company=clean(article.get("data-job-company")),
            location=location,
            url=(clean(article.get("data-job-share-url"))
                 or urljoin(BASE, article.get("data-job-url"))),
            posted=clean(article.get("data-job-date")),
        )
        workplace = clean(article.get("data-job-workplace"))
        if workplace:
            job.tags.append(workplace)
        salary = clean(article.get("data-job-salary"))
        if salary:
            job.tags.append(salary)
        jobs.append(job)

    return jobs
