"""Configuration loading.

Everything a non-programmer might want to change (what counts as a good fit,
which boards to sweep, how polite to be) lives in config.json next to run.py.
This module loads that file, fills in any missing key from DEFAULTS, and hands
back a plain dict.
"""

import copy
import json
import os

DEFAULTS = {
    # Where we are willing to work. Matched case-insensitively against the
    # location string each board prints, in English and Arabic.
    "locations": [
        "suez", "suways", "sokhna", "sukhna", "zaafarana", "el sokhna",
        "السويس", "السخنة", "الزعفرانة",
    ],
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
    return _deep_merge(DEFAULTS, user_config)
