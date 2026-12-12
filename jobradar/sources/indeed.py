"""Indeed Egypt - best effort only.

Indeed puts every request from a script behind a bot check (HTTP 403 with no
listings), so this source usually reports "blocked" and contributes nothing.
It stays in the codebase because the parser is correct for the day Indeed
stops blocking, and because a run report that says "blocked" is more honest
than a source quietly missing.
"""

from urllib.parse import quote_plus, urljoin

from ..htmldom import parse
from ..net import BlockedError
from .base import Job, SourceResult, clean, url_for

NAME = "indeed"
LABEL = "Indeed Egypt (best effort)"


def fetch(cfg, fetcher, verbose=False):
    result = SourceResult(source=NAME)
    template = cfg["url_template"]
    seen = set()
    blocked = None

    for keywords in cfg.get("keywords", []):
        url = url_for(template, cfg.get("region"), keywords=quote_plus(keywords))
        try:
            html = fetcher.get(url)
        except BlockedError as exc:
            blocked = str(exc)
            break
        except Exception as exc:
            result.detail = str(exc)
            continue

        for job in parse_listing(html, url):
            if job.url in seen:
                continue
            seen.add(job.url)
            result.jobs.append(job)

    if blocked:
        result.status = "blocked"
        result.detail = blocked + " (Indeed blocks scripted requests)"
    elif not result.jobs:
        result.status = "empty"
    return result


def parse_listing(html, base_url):
    document = parse(html)
    jobs = []

    for card in document.find_all(pred=lambda n: n.has_class("job_seen_beacon")):
        title_node = card.find(cls="jobTitle")
        if title_node is None:
            continue
        link = title_node.find("a") or title_node
        title = clean(link.text())
        if not title:
            continue

        href = link.get("href") or (title_node.get("href") if title_node.tag == "a" else "")
        company = card.find(cls="companyName")
        location = card.find(cls="companyLocation")
        date = card.find("span", cls="date")

        jobs.append(Job(
            source=NAME,
            title=title,
            company=clean(company.text()) if company is not None else "",
            location=clean(location.text()) if location is not None else "",
            url=urljoin(base_url, href.split("?")[0]) if href else "",
            posted=clean(date.text()) if date is not None else "",
        ))

    return jobs
