"""Importing a page you saved from your own browser.

Some boards refuse scripted requests while letting a normal browser through
(Wuzzuf's bot check is the usual offender). When that happens, the sweep is not
dead: open the listing in your browser, save the page, drop the .html file in
inbox/, and run again. The saved page goes through exactly the same parser as a
live fetch, so the result is identical.
"""

import os
import shutil
from datetime import datetime

from .sources import indeed, linkedin, tanqeeb, wuzzuf
from .sources.base import SourceResult

# How to recognise which board a saved page came from.
SIGNATURES = [
    (wuzzuf, lambda html: "/jobs/p/" in html and "wuzzuf" in html.lower(),
     "https://wuzzuf.net/"),
    (linkedin, lambda html: "base-search-card" in html, "https://www.linkedin.com/"),
    (tanqeeb, lambda html: "data-job-id" in html, "https://egypt.tanqeeb.com/"),
    (indeed, lambda html: "job_seen_beacon" in html, "https://eg.indeed.com/"),
]


def import_saved_pages(inbox_dir, processed_dir=None):
    """Parse every .html file in inbox/. Returns a list of SourceResult."""
    if not os.path.isdir(inbox_dir):
        return []

    files = sorted(
        name for name in os.listdir(inbox_dir)
        if name.lower().endswith((".html", ".htm"))
    )
    if not files:
        return []

    results = []
    processed_dir = processed_dir or os.path.join(inbox_dir, "processed")
    os.makedirs(processed_dir, exist_ok=True)

    for name in files:
        path = os.path.join(inbox_dir, name)
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                html = handle.read()
        except OSError as exc:
            results.append(SourceResult(source="inbox", status="error", detail=str(exc)))
            continue

        for module, matches, base_url in SIGNATURES:
            if not matches(html):
                continue
            jobs = module.parse_listing(html, base_url)
            results.append(SourceResult(
                source="%s (saved page)" % module.NAME,
                status="ok" if jobs else "empty",
                jobs=jobs,
                detail="read from %s" % name,
            ))
            break
        else:
            results.append(SourceResult(
                source="inbox", status="error",
                detail="could not tell which board %s came from" % name,
            ))

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.move(path, os.path.join(processed_dir, "%s-%s" % (stamp, name)))

    return results
