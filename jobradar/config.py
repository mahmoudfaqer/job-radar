"""Configuration loading.

Everything a non-programmer might want to change (what counts as a good fit,
which boards to sweep, how polite to be) lives in config.json next to run.py.
This module loads that file, fills in any missing key from DEFAULTS, and hands
back a plain dict.
"""

import copy
import json
import os
from datetime import datetime

DEFAULTS = {
    # The one block to edit to widen the sweep. Everything the page says about
    # where it looks, what the boards are asked for, and which filter buttons
    # appear comes from here.
    "region": {
        "label": "Suez & Ain Sokhna",
        "title": "Suez & Sokhna Job Radar",
        "eyebrow": "Suez governorate \u00b7 Ain Sokhna \u00b7 remote",
        "lede": ("Openings near you, swept from the job boards and ranked by how "
                 "well they fit. New roles are marked."),
        # The published page ranks neutrally, so it says so in its own words.
        "public_lede": ("Openings across Suez and Ain Sokhna, swept from the job boards "
                        "every morning. Pick your field and your area to see the ones that "
                        "fit you."),
        # What the boards are asked for: the Wuzzuf listing path, the LinkedIn
        # and Indeed location string, the Arabic keyword for Tanqeeb.
        "slug": "Suez",
        "query": "Suez, Egypt",
        "arabic": "\u0627\u0644\u0633\u0648\u064a\u0633",
        # What counts as inside the region, matched against the board's own
        # location text, in English and Arabic.
        "match": [
            "suez", "suways", "sokhna", "sukhna", "zaafarana", "el sokhna",
            "\u0627\u0644\u0633\u0648\u064a\u0633", "\u0627\u0644\u0633\u062e\u0646\u0629", "\u0627\u0644\u0632\u0639\u0641\u0631\u0627\u0646\u0629",
        ],
        # The area buttons on the page, most specific first: a listing in
        # "Ain Sokhna, As Suways" matches Ain Sokhna before it reaches Suez.
        "areas": [
            {"id": "sokhna", "label": "Ain Sokhna",
             "match": ["sokhna", "sukhna", "\u0627\u0644\u0633\u062e\u0646\u0629"]},
            {"id": "zaafarana", "label": "Zaafarana",
             "match": ["zaafarana", "\u0627\u0644\u0632\u0639\u0641\u0631\u0627\u0646\u0629"]},
            {"id": "suez", "label": "Suez",
             "match": ["suez", "suways", "\u0627\u0644\u0633\u0648\u064a\u0633"]},
            {"id": "remote", "label": "Remote",
             "match": ["remote", "work from home", "\u0639\u0646 \u0628\u0639\u062f", "\u0645\u0646 \u0627\u0644\u0645\u0646\u0632\u0644"]},
            {"id": "elsewhere", "label": "Elsewhere", "match": []},
        ],
    },
    # Remote roles are kept even though the location string will not match.
    "allow_remote": True,
    # Titles asking for more experience than this are kept but marked no-fit.
    "max_years_experience": 3,
    # Job titles we never count as a fit, however good the keywords look.
    "not_a_fit_titles": [
        "manager", "director", "head of", "head,", "vp ", "vice president",
        "chief", "president", "general manager", "team lead", "supervisor",
        "principal", "staff engineer", "sr.", "sr ",
    ],
    # Best tier first. The first tier whose keywords appear in the title wins.
    "tiers": [
        {
            "id": "it",
            "label": "IT & support",
            "score": 100,
            "keywords": [
                "it support", "it specialist", "it officer", "it engineer",
                "it administrator", "it technician", "information technology",
                "helpdesk", "help desk", "service desk", "technical support",
                "desktop support", "network administrator", "network engineer",
                "system administrator", "sysadmin", "systems administrator",
                "infrastructure", "cyber", "security operations",
                "application support", "erp", "odoo",
            ],
        },
        {
            "id": "data",
            "label": "Data entry & analysis",
            "score": 80,
            "keywords": [
                "data entry", "data analyst", "data analysis", "data analytics",
                "data quality", "data collection", "data specialist",
                "bi developer", "business intelligence", "power bi", "sql",
                "database", "excel", "reporting analyst", "analyst",
                "statistician", "research assistant",
            ],
        },
        {
            "id": "adjacent",
            "label": "Admin & logistics",
            "score": 50,
            "keywords": [
                "admin", "administrative", "office", "secretary", "receptionist",
                "document", "documentation", "document controller", "archivist",
                "logistics", "supply chain", "warehouse", "procurement",
                "purchasing", "translation", "translator", "interpreter",
                "coordinator", "back office", "operations officer",
                "customer service", "call center", "teller", "clerk",
            ],
        },
    ],
    "sources": {
        "wuzzuf": {
            "enabled": True,
            # The Suez governorate listing; one page per request.
            "url_template": "https://wuzzuf.net/a/Jobs-in-Suez?start=1&page={page}",
            "max_pages": 3,
        },
        "linkedin": {
            "enabled": True,
            "url_template": (
                "https://www.linkedin.com/jobs-guest/jobs/api/"
                "seeMoreJobPostings/search?keywords={keywords}&location={location}"
                "&start={start}&f_TPR=r2592000"
            ),
            "locations": ["Suez, Egypt", "Ain Sokhna, Egypt"],
            # One broad query returns everything LinkedIn lists around Suez,
            # which is far kinder to their rate limit than seven keyword queries.
            "keywords": [""],
            "max_pages": 3,
            "delay_seconds": 12,
        },
        "tanqeeb": {
            "enabled": True,
            "url_template": "https://egypt.tanqeeb.com/ar/jobs/search?keywords={keywords}",
            "keywords": [
                "IT", "data entry", "data analyst", "admin", "logistics",
                "translation", "documentation",
            ],
        },
        "indeed": {
            "enabled": True,
            "url_template": "https://eg.indeed.com/jobs?q={keywords}&l=Suez%2C+Egypt",
            "keywords": ["IT support", "data entry", "data analyst"],
        },
    },
    # The dashboard page: the monthly net-income target the money bar measures.
    "dashboard": {
        "income_goal_egp": 20000,
    },
    # Politeness: one request at a time per host, with a pause in between.
    "http": {
        "delay_seconds": 4.0,
        "jitter_seconds": 2.0,
        "timeout_seconds": 30,
        "max_retries": 1,
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        ),
    },
}


def _deep_merge(base, override):
    """Merge override into a copy of base, recursing into dicts."""
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def load(path="config.json"):
    """Load config.json (if present) on top of DEFAULTS."""
    user_config = {}
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            user_config = json.load(handle)
    config = _deep_merge(DEFAULTS, user_config)
    _apply_region(config)
    return config


def _apply_region(config):
    """Make the region block the single source of truth.

    The scorer reads config["locations"], and each source needs the region's
    search words in its URL template, so both are filled from here.
    """
    region = config["region"]
    config["locations"] = list(region.get("match", []))
    fields = region_fields(config)
    for block in config.get("sources", {}).values():
        block["region"] = dict(fields)


def local_now(config):
    """Now, in the region's timezone, so the page says when it was rebuilt.

    The scheduled build runs on a UTC machine; the page is read in Cairo.
    """
    name = (config.get("region") or {}).get("timezone") or "Africa/Cairo"
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(name))
    except Exception:
        return datetime.now()


def region_fields(config):
    """The values a source URL template can use."""
    region = config.get("region", {})
    return {
        "slug": region.get("slug", ""),
        "query": region.get("query", ""),
        "arabic": region.get("arabic", ""),
    }
