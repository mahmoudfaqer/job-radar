#!/usr/bin/env python3
"""Suez & Sokhna job radar - one command, one page.

    python3 run.py

Sweeps the job boards, keeps only what is new in data/jobs.db, ranks it against
the rules in config.json, writes site/index.html and prints a short digest.

Useful flags:
    --verbose       show every request
    --no-fetch      rebuild the page from what is already stored (no requests)
    --config FILE   use a different rules file
    --db FILE       use a different database
    --out FILE      write the page somewhere else
"""

import argparse
import os
import sys
from datetime import datetime

from jobradar import config as config_module
from jobradar import dashboard, inbox, render, scoring, store
from jobradar.net import Fetcher
from jobradar.sources import SOURCES
from jobradar.sources.base import SourceResult

HERE = os.path.dirname(os.path.abspath(__file__))


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Sweep Suez/Sokhna job boards and build a page.")
    parser.add_argument("--config", default=os.path.join(HERE, "config.json"))
    parser.add_argument("--db", default=os.path.join(HERE, "data", "jobs.db"))
    parser.add_argument("--out", default=os.path.join(HERE, "site", "index.html"))
    parser.add_argument("--dashboard-out", default=os.path.join(HERE, "site", "dashboard.html"))
    parser.add_argument("--inbox", default=os.path.join(HERE, "inbox"))
    parser.add_argument("--no-fetch", action="store_true", help="skip the boards, just re-render")
    parser.add_argument("--no-inbox", action="store_true", help="skip saved pages")
    parser.add_argument("--no-dashboard", action="store_true",
                        help="do not write the personal dashboard page")
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args(argv)


def sweep(cfg, fetcher, verbose):
    """Run every enabled source. One board failing never stops the rest."""
    results = []
    for module in SOURCES:
        source_cfg = cfg.get("sources", {}).get(module.NAME, {})
        if not source_cfg.get("enabled", True):
            results.append(_disabled(module))
            continue
        print("  %-9s sweeping..." % module.NAME, flush=True)
        try:
            result = module.fetch(source_cfg, fetcher, verbose=verbose)
        except Exception as exc:  # a broken parser must not kill the sweep
            result = SourceResult(source=module.NAME, status="error", detail=str(exc))
        results.append(result)
    return results


def _disabled(module):
    return SourceResult(source=module.NAME, status="disabled", detail="turned off in config.json")


def main(argv=None):
    args = parse_args(argv)
    cfg = config_module.load(args.config)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    conn = store.connect(args.db)
    run_id = store.start_run(conn)
    started = config_module.local_now(cfg)

    results = []
    if not args.no_fetch:
        fetcher = Fetcher(cfg["http"], verbose=args.verbose)
        results = sweep(cfg, fetcher, args.verbose)
        if not args.no_inbox:
            results.extend(inbox.import_saved_pages(args.inbox))

    for result in results:
        store.log_source(conn, run_id, result.source, result.status, result.count, result.detail)

    scorer = scoring.Scorer(cfg)
    jobs = []
    for result in results:
        jobs.extend(result.jobs)
    scored = scorer.score_all(jobs)
    new_rows = store.save_jobs(conn, scored)
    scorer.rescore_stored(conn)  # config edits apply to everything already stored

    all_rows = store.all_jobs(conn)
    fits_total = sum(1 for row in all_rows if row["is_fit"])
    store.finish_run(conn, run_id, len(new_rows), len(all_rows))

    generated_at = started.strftime("%d %b %Y, %H:%M")
    render.render(conn, args.out, generated_at, cfg)
    if not args.no_dashboard:
        dashboard.render(os.path.dirname(os.path.abspath(args.db)), args.dashboard_out,
                         generated_at, cfg.get("dashboard", {}).get("income_goal_egp"))

    print_digest(results, new_rows, all_rows, fits_total, args.out, started)
    return 0


def print_digest(results, new_rows, all_rows, fits_total, out_path, started):
    print()
    print("Suez & Sokhna job radar - %s" % started.strftime("%d %b %Y %H:%M"))
    print("=" * 62)

    if results:
        print("Sources")
        for result in results:
            line = "  %-22s %-8s %3d listings" % (result.source, result.status, result.count)
            if result.detail:
                line += "  (%s)" % result.detail
            print(line)

    print()
    print("Stored: %d roles, %d good fits. New this run: %d"
          % (len(all_rows), fits_total, len(new_rows)))

    new_fits = [row for row in new_rows if row["is_fit"]]
    new_fits.sort(key=lambda row: (-row["score"], row["title"]))
    if new_fits:
        print()
        print("New roles worth opening (%d)" % len(new_fits))
        for row in new_fits:
            print("  [%s] %s" % (row["tier"].upper(), row["title"]))
            print("      %s | %s | %s" % (row["company"] or "company not named",
                                          row["location"] or "location not stated",
                                          row["source"]))
            print("      %s" % row["url"])
    else:
        print()
        print("No new roles matched the fit rules this run.")

    other_new = [row for row in new_rows if not row["is_fit"]]
    if other_new:
        print()
        print("Plus %d new roles kept but marked not a fit (wrong area, wrong kind of "
              "work, or too senior)." % len(other_new))

    print()
    print("Page: %s" % out_path)


if __name__ == "__main__":
    sys.exit(main())
