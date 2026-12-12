"""LinkedIn - public job search, no account needed.

LinkedIn serves its guest job cards to anyone who asks, at a documented-looking
endpoint the public search page itself uses. We read that HTML fragment: no
sign-in, no cookies, no scraping behind a login.

The location filter is fuzzy (asking for Suez also returns Ismailia and Cairo),
so the location gate in jobradar.scoring decides what is actually commutable.
"""

from urllib.parse import quote_plus, urljoin

from ..htmldom import parse
from ..net import BlockedError
from .base import Job, SourceResult, clean, url_for

NAME = "linkedin"
LABEL = "LinkedIn (public job search)"


def fetch(cfg, fetcher, verbose=False):
    result = SourceResult(source=NAME)
    template = cfg["url_template"]
    region = cfg.get("region") or {}
    locations = cfg.get("locations") or [region.get("query") or ""]
    keywords_list = cfg.get("keywords") or [""]
    max_pages = int(cfg.get("max_pages", 1))
    seen = set()
    blocked = None

    for keywords in keywords_list:
        for location in locations:
            for page in range(max_pages):
                url = url_for(
                    template, region,
                    keywords=quote_plus(keywords),
                    location=quote_plus(location),
                    start=page * 10,
                )
                try:
                    html = fetcher.get(url, min_delay=cfg.get("delay_seconds"))
                except BlockedError as exc:
                    blocked = str(exc)
                    break
                except Exception as exc:
                    result.detail = str(exc)
                    break

                jobs = parse_listing(html, url)
                for job in jobs:
                    if job.url in seen:
                        continue
                    seen.add(job.url)
                    result.jobs.append(job)
                if not jobs:
                    break  # past the last page
            if blocked:
                break
        if blocked:
            break

    if blocked:
        result.status = "blocked"
        result.detail = blocked
    elif not result.jobs:
        result.status = "empty"
    return result


def parse_listing(html, base_url):
    """Extract the job cards from one guest-search response."""
    document = parse(html)
    jobs = []

    for card in document.find_all(pred=lambda n: n.has_class("base-search-card")):
        title_node = card.find(cls="base-search-card__title")
        if title_node is None:
            continue
        title = clean(title_node.text())
        if not title:
            continue

        link = card.find("a", cls="base-card__full-link")
        if link is None:  # some cards only carry the plain title link
            link = card.find("a", pred=lambda n: "/jobs/view/" in n.get("href"))
        if link is None and card.tag == "a":  # this variant wraps the card in the link
            link = card
        href = link.get("href") if link is not None else ""
        url = urljoin(base_url, href.split("?")[0]) if href else ""

        company_node = card.find(cls="base-search-card__subtitle")
        location_node = card.find(cls="job-search-card__location")
        date_node = card.find("time")

        job = Job(
            source=NAME,
            title=title,
            company=clean(company_node.text()) if company_node is not None else "",
            location=clean(location_node.text()) if location_node is not None else "",
            url=url,
            posted=clean(date_node.text()) if date_node is not None else "",
            posted_date=date_node.get("datetime") if date_node is not None else "",
        )
        jobs.append(job)

    return jobs
