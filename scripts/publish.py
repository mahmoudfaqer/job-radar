#!/usr/bin/env python3
"""One sweep, checked before it is allowed to replace the published page.

Run by the scheduled workflow (.github/workflows/refresh.yml) and by hand:

    python3 scripts/publish.py

It sweeps the boards, merges what it finds into data/jobs.db, renders the
public page to a temporary file, and only then decides whether the sweep is
healthy enough to publish:

* a board that is blocked or errors is a warning, recorded in site-state.json
  and in the run log, never a reason to abort: the boards refuse some networks
  outright (a datacenter IP gets a 403 or a bot check), so one silent board
  must not stop a page the answering boards can still fill;
* a sweep that returns too few listings, or a page that would shrink sharply,
  leaves the published page exactly as it was and fails the run.

The personal dashboard is never rendered here: this script writes the public
page and nothing else.
"""

import argparse
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import run as runner
from jobradar import config as config_module
from jobradar import public_page, scoring, store
from jobradar.net import Fetcher


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Sweep, check, then publish the public page.")
    parser.add_argument("--config", default=os.path.join(HERE, "config.json"))
    parser.add_argument("--db", default=os.path.join(HERE, "data", "jobs.db"))
    parser.add_argument("--out", default=os.path.join(HERE, "index.html"))
    parser.add_argument("--state", default=os.path.join(HERE, "site-state.json"))
    parser.add_argument("--no-fetch", action="store_true",
                        help="skip the boards and rebuild from the database")
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args(argv)


def evaluate(results, listings, previous, public):
    """Decide whether this sweep may replace the page.

    Returns (fatal, notes). Fatal reasons stop the publish and fail the run;
    notes are boards that did not answer cleanly, kept as warnings because a
    blocked board is a fact about the network, not a reason to publish nothing.
    Kept pure so the tests can drive it without touching the network.
    """
    fatal = []
    notes = []
    previous_sources = (previous or {}).get("sources") or {}
    # A board cut off part-way still answered: it delivered listings, and the
    # count checks below are what decide whether the page is safe to publish.
    answered = [result for result in results
                if result.status == "ok" or result.count]
    blocked = [result for result in results if result.status in ("blocked", "error")]

    for result in blocked:
        line = "%s reported %s (%s)" % (result.source, result.status,
                                        result.detail or "no detail")
        if result.count:
            # Cut off part-way but still delivered listings: the page is fine,
            # the run should not stop, but the log has to say so.
            notes.append("partial sweep from " + line)
        elif previous_sources.get(result.source) == "ok":
            notes.append("board that answered on the last run is blocked now: " + line)
        else:
            notes.append(line)

    if results and not answered:
        fatal.append("no board answered this sweep")

    minimum = int(public.get("min_listings", 25))
    if listings < minimum:
        fatal.append("only %d listings, below the %d needed for a usable page"
                     % (listings, minimum))

    was = int((previous or {}).get("listings") or 0)
    floor = int(was * float(public.get("max_drop_ratio", 0.7)))
    if was and listings < floor:
        fatal.append("the page would shrink from %d to %d listings" % (was, listings))

    return fatal, notes


def read_state(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def write_state(path, previous, results, listings, published, reasons=None, warnings=None):
    state = dict(previous or {})
    state["checked_at"] = datetime.now().isoformat(timespec="seconds")
    if results:
        state["sources"] = {result.source: result.status for result in results}
    if warnings is not None:
        state["warnings"] = list(warnings)
    if published:
        state["published_at"] = state["checked_at"]
        state["listings"] = listings
        state.pop("last_problem", None)
    elif reasons:
        state["last_problem"] = reasons
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")


def main(argv=None):
    args = parse_args(argv)
    cfg = config_module.load(args.config)
    public = cfg.get("public") or {}
    previous = read_state(args.state)

    conn = store.connect(args.db)
    run_id = store.start_run(conn)
    started = config_module.local_now(cfg)

    results = []
    if not args.no_fetch:
        fetcher = Fetcher(cfg["http"], verbose=args.verbose)
        results = runner.sweep(cfg, fetcher, args.verbose)

    for result in results:
        store.log_source(conn, run_id, result.source, result.status, result.count, result.detail)

    scorer = scoring.Scorer(cfg)
    jobs = []
    for result in results:
        jobs.extend(result.jobs)
    new_rows = store.save_jobs(conn, scorer.score_all(jobs))
    scorer.rescore_stored(conn)
    dropped = store.drop_stale(conn, int(public.get("retention_days", 45)))

    all_rows = store.all_jobs(conn)
    store.finish_run(conn, run_id, len(new_rows), len(all_rows))
    listings = len(all_rows)

    print("Sweep: %d new roles, %d in the store, %d dropped as stale"
          % (len(new_rows), listings, dropped))
    for result in results:
        print("  %-9s %-8s %3d listings  %s"
              % (result.source, result.status, result.count, result.detail or ""))

    fatal, notes = evaluate(results, listings, previous, public)
    generated_at = started.strftime("%d %b %Y, %H:%M")

    temporary = args.out + ".new"
    public_page.render(conn, temporary, generated_at, cfg)

    for note in notes:
        print("::warning::board did not answer cleanly: %s" % note)

    if fatal:
        os.remove(temporary)
        for reason in fatal:
            print("::error::%s" % reason)
        print()
        print("NOT PUBLISHING. %s is unchanged; the sweep above is why."
              % os.path.basename(args.out))
        write_state(args.state, previous, results, listings, published=False,
                    reasons=fatal, warnings=notes)
        return 1

    os.replace(temporary, args.out)
    write_state(args.state, previous, results, listings, published=True, warnings=notes)
    print()
    print("Published %s: %d roles, rebuilt %s." % (args.out, listings, generated_at))
    return 0


if __name__ == "__main__":
    sys.exit(main())
