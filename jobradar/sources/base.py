"""Shared pieces for every job board.

Each source module exposes NAME, LABEL and fetch(cfg, fetcher, state) where
cfg is that source's config block and fetcher is a jobradar.net.Fetcher.
fetch returns a SourceResult; it never raises for a block, because one board
refusing us should never stop the others.
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional
from urllib.parse import quote_plus


@dataclass
class Job:
    """One listing, normalised across boards."""

    source: str
    title: str
    company: str = ""
    location: str = ""
    url: str = ""
    posted: str = ""            # the board's own wording, e.g. "10 days ago"
    posted_date: str = ""       # ISO date when the board gives one
    tags: List[str] = field(default_factory=list)
    years_min: Optional[int] = None
    years_max: Optional[int] = None

    def key(self):
        """Stable identity for de-duplication across runs."""
        if self.url:
            base = self.url.split("?")[0].rstrip("/").lower()
        else:
            base = ("%s|%s|%s" % (self.title, self.company, self.location)).lower()
        return "%s:%s" % (self.source, base)


@dataclass
class SourceResult:
    source: str
    status: str = "ok"          # ok | blocked | error | empty | disabled
    jobs: List[Job] = field(default_factory=list)
    detail: str = ""

    @property
    def count(self):
        return len(self.jobs)


WHITESPACE = re.compile(r"\s+")


def clean(text):
    """Collapse whitespace and trim."""
    if not text:
        return ""
    return WHITESPACE.sub(" ", text).strip()


def parse_years(text):
    """Pull an experience range out of text like '5 - 10 Yrs of Exp'.

    Returns (min, max) with None for anything not stated.
    """
    if not text:
        return None, None
    lowered = text.lower()
    match = re.search(r"(\d+)\s*(?:-|–|to)\s*(\d+)\s*(?:\+)?\s*(?:yrs?|years?)", lowered)
    if match:
        return int(match.group(1)), int(match.group(2))
    match = re.search(r"(\d+)\s*\+?\s*(?:yrs?|years?)", lowered)
    if match:
        return int(match.group(1)), None
    if "no experience" in lowered or "entry level" in lowered or "fresh grad" in lowered:
        return 0, 0
    return None, None


def url_for(template, region=None, **values):
    """Fill a source URL template.

    Region words come from the one region block in config.json, so widening
    the sweep never means editing a source module.
    """
    region = region or {}
    fields = {
        "region_slug": quote_plus(region.get("slug", "")),
        "region_query": quote_plus(region.get("query", "")),
        "region_arabic": region.get("arabic", ""),
    }
    fields.update(values)
    return template.format(**fields)
