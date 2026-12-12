"""SQLite storage.

One table of jobs keyed by a stable identity (source + URL), so a role that is
still online tomorrow is not announced twice, and a role we have never seen is
flagged as new. A small run log keeps what each sweep found, which is what the
"how reliable is this?" question needs answered from data rather than memory.
"""

import os
import sqlite3
from datetime import datetime, timedelta, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    key          TEXT PRIMARY KEY,
    source       TEXT NOT NULL,
    title        TEXT NOT NULL,
    company      TEXT,
    location     TEXT,
    url          TEXT,
    posted       TEXT,
    first_seen   TEXT NOT NULL,
    last_seen    TEXT NOT NULL,
    seen_count   INTEGER NOT NULL DEFAULT 1,
    tier         TEXT,
    tier_label   TEXT,
    score        INTEGER NOT NULL DEFAULT 0,
    is_fit       INTEGER NOT NULL DEFAULT 0,
    reason       TEXT,
    status       TEXT NOT NULL DEFAULT 'open',
    years_min    INTEGER
);

CREATE TABLE IF NOT EXISTS runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    new_count   INTEGER DEFAULT 0,
    total_count INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS source_runs (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id  INTEGER NOT NULL REFERENCES runs(id),
    source  TEXT NOT NULL,
    status  TEXT NOT NULL,
    found   INTEGER NOT NULL DEFAULT 0,
    detail  TEXT
);

CREATE INDEX IF NOT EXISTS jobs_score_idx ON jobs(score DESC, first_seen DESC);
"""


def connect(path):
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    _migrate(conn)
    conn.commit()
    return conn


def _migrate(conn):
    """Add columns introduced after the first version of the database."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(jobs)")}
    if "years_min" not in columns:
        conn.execute("ALTER TABLE jobs ADD COLUMN years_min INTEGER")


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def start_run(conn):
    cursor = conn.execute("INSERT INTO runs (started_at) VALUES (?)", (now_iso(),))
    conn.commit()
    return cursor.lastrowid


def finish_run(conn, run_id, new_count, total_count):
    conn.execute(
        "UPDATE runs SET finished_at = ?, new_count = ?, total_count = ? WHERE id = ?",
        (now_iso(), new_count, total_count, run_id),
    )
    conn.commit()


def log_source(conn, run_id, source, status, found, detail=""):
    conn.execute(
        "INSERT INTO source_runs (run_id, source, status, found, detail) VALUES (?, ?, ?, ?, ?)",
        (run_id, source, status, found, detail or ""),
    )
    conn.commit()


def save_jobs(conn, scored_jobs):
    """Insert or refresh rows. Returns the rows that are new to the store."""
    now = now_iso()
    new_rows = []
    for job in scored_jobs:
        key = job["key"]
        row = conn.execute("SELECT first_seen, seen_count FROM jobs WHERE key = ?", (key,)).fetchone()
        if row is None:
            conn.execute(
                """INSERT INTO jobs (key, source, title, company, location, url, posted,
                                     first_seen, last_seen, seen_count, tier, tier_label,
                                     score, is_fit, reason, years_min)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)""",
                (key, job["source"], job["title"], job["company"], job["location"],
                 job["url"], job["posted"], now, now, job["tier"], job["tier_label"],
                 job["score"], int(job["is_fit"]), job["reason"], job.get("years_min")),
            )
            new_rows.append(job)
        else:
            conn.execute(
                """UPDATE jobs SET last_seen = ?, seen_count = seen_count + 1, posted = ?,
                                   tier = ?, tier_label = ?, score = ?, is_fit = ?, reason = ?,
                                   years_min = ?
                   WHERE key = ?""",
                (now, job["posted"], job["tier"], job["tier_label"], job["score"],
                 int(job["is_fit"]), job["reason"], job.get("years_min"), key),
            )
    conn.commit()
    return new_rows


def all_jobs(conn):
    return conn.execute(
        """SELECT * FROM jobs
           ORDER BY is_fit DESC, score DESC, first_seen DESC, title ASC"""
    ).fetchall()


def last_runs(conn, limit=1):
    return conn.execute(
        "SELECT * FROM runs WHERE finished_at IS NOT NULL ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def run_sources(conn, run_id):
    return conn.execute(
        "SELECT * FROM source_runs WHERE run_id = ? ORDER BY id", (run_id,)
    ).fetchall()


def is_new(first_seen, hours=24):
    """A job counts as new for the page if we first saw it recently."""
    try:
        seen_at = datetime.fromisoformat(first_seen)
    except (TypeError, ValueError):
        return False
    return datetime.now(timezone.utc).astimezone() - seen_at < timedelta(hours=hours)


def drop_stale(conn, days):
    """Forget roles no board has listed for this many days.

    Without it the database only grows, and the page fills with roles that
    closed months ago.
    """
    if not days:
        return 0
    cutoff = (datetime.now(timezone.utc).astimezone()
              - timedelta(days=int(days))).isoformat(timespec="seconds")
    cursor = conn.execute("DELETE FROM jobs WHERE last_seen < ?", (cutoff,))
    conn.commit()
    return cursor.rowcount
