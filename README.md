# Job Radar

A small Python tool that collects job openings around Suez and Ain Sokhna, scores each one against a target profile, and renders the result as a static HTML page plus a personal dashboard.

**Live demo (static snapshot):** https://mahmoudfaqer.github.io/job-radar/

The page at that link is one rendered snapshot, published as `index.html` at the root of this repository. The postings in it were collected from public job boards (Wuzzuf, LinkedIn, Tanqeeb, Indeed), scored, and rendered once. Nothing there is live and nothing updates by itself.

## What it does

1. **Collects** postings for a set of search terms and locations from job boards, and stores each one in a local SQLite database so a posting is never saved twice.
2. **Scores** each posting against the rules in `config.json`: a role tier (IT and support, data entry and analysis, admin and logistics), keyword matches, years of experience, and freshness.
3. **Renders** the scored list into one self-contained HTML file: a header with counts, filter chips per tier, and a card per opening with company, location, source and posting age.

The rendered page has no external dependencies. The CSS is inline and the only outbound links are the original job ads, so the file opens straight from a phone and works offline.

## Layout

```
run.py                 entry point: sweep, score, render
config.json            every rule the radar uses: locations, tiers, keywords, weights
jobradar/config.py     loads config.json over built-in defaults
jobradar/store.py      SQLite storage and de-duplication
jobradar/net.py        polite HTTP: one request at a time, delay, retries
jobradar/sources/      one module per job board
jobradar/scoring.py    tier and keyword scoring
jobradar/render.py     the jobs page
jobradar/dashboard.py  the personal dashboard page
jobradar/inbox.py      reads saved board pages from inbox/
data/                  the CSVs behind the dashboard
tests/                 parser and scoring tests, with captured HTML fixtures
```

## Running it

```bash
python3 run.py
```

No third-party packages. The script writes `site/index.html` and `site/dashboard.html` and prints a short digest.

Useful flags:

- `--no-fetch` rebuilds the pages from what is already stored, without touching the boards
- `--config FILE` uses a different rules file
- `--db FILE` uses a different database
- `--verbose` shows every request

## The dashboard

`site/dashboard.html` is driven by three CSV files in `data/` that you edit in Excel, Google Sheets or any text editor:

| file | columns |
| --- | --- |
| `data/applications.csv` | `company, role, source, applied_on, status, link, notes` |
| `data/money.csv` | `date, kind (income/expense), label, amount_egp, notes` |
| `data/content.csv` | `date, platform, title, status, link, notes` |

Add a row, run the script again, and the page updates. It only shows numbers it can compute from those rows: applications total, awaiting reply, needs you, replied, interviews, offers, reply rate, days out per row; income, expenses and net against a monthly target in `config.json`; content tracked, published and in progress. Status words drive the colour.

The rows shipped in `data/` are demo rows. The dashboard page is generated locally and is not published with the demo.

## Tests

```bash
python3 -m unittest discover -s tests
```

The fixtures in `tests/fixtures/` are responses captured from the live boards, so the tests fail loudly if a board changes its markup and a parser starts returning nothing.

## Notes

- Board markup changes often, so each source parser is small and separate, with its own fixture.
- Postings are de-duplicated on a normalised URL and title, so a daily run does not repeat the same role.
- The rendered page is deliberately static: a snapshot, not a service.
- Requests are throttled per host with a pause between them, and a board that blocks the sweep is reported on the page rather than retried in a loop.
