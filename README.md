# Job Radar

A small Python tool that collects job openings around Suez and Ain Sokhna, scores each one against a target profile, and renders the result as a static HTML page plus a personal dashboard. The published page is called **Job Radar** and covers Suez governorate, Ain Sokhna and remote roles.

**Live page:** https://mahmoudfaqer.github.io/job-radar/

The live page rebuilds itself from a scheduled GitHub Action, twice a day. It is a static file: no server, no database service, no hosting bill. Visitors can search it and narrow it by area and by role.

## What it does

1. **Collects** postings from four job boards, and stores each one in a SQLite database so a posting is never saved twice and a role that is still online tomorrow is not announced again.
2. **Scores** each posting against the rules in `config.json`: a role tier (IT and support, data entry and analysis, admin and logistics), keyword matches, years of experience, and the region.
3. **Renders** one self-contained HTML file: a header with counts, a search box, area and role buttons, and a card per opening with company, location, source and posting age.

The page has no external dependencies. The styles are inline, the filter is a few lines of plain JavaScript, and the only outbound links are the original job ads, so the file opens from a phone and works offline.

## What a visitor sees

The page is built for whoever opens the link, not for one person's targets:

- **First visit:** it asks what field you work in and where you are. Two taps, and the list keeps only roles in that field and that area. The choice is saved in the visitor's own browser (`localStorage`, key `jobradar.profile.v1`); nothing is sent anywhere, because there is no server.
- **After that:** a line at the top says what is being shown, with a **Change** button that brings the question back.
- **If they skip it:** they get every role, newest first, with a search box and field and area buttons to narrow it themselves.
- **No personal ranking:** the page never shows the owner's fit score, his tiers or his reasons. Ordering is by the date a role was first seen, newest first.

**How the matching works, and where it is wrong:** a role's field is decided by a keyword search over the job title, the longest matching keyword winning, so "technical support" beats a bare "support". It does not read the ad, and it does not know what the employer meant. In the current sweep about one role in five lands in **Other roles** because its title names no field ("Shift Coordinator", "Steel Supervisor"), and some titles land in the wrong field ("Hotel Receptionist" only beats "receptionist" because of the phrase "hotel receptionist"). The field list is the `fields` block in `config.json`: add, remove or re-word keywords there and the page follows on the next build.

## Layout

```
run.py                 entry point: sweep, score, render (his own copy)
scripts/publish.py     the scheduled entry point: sweep, check, publish
config.json            every rule the radar uses, including the region
jobradar/config.py     loads config.json over built-in defaults
jobradar/store.py      SQLite storage, de-duplication, retention
jobradar/net.py        polite HTTP: one request at a time, delay, retries
jobradar/sources/      one module per job board
jobradar/scoring.py    tier and keyword scoring
jobradar/areas.py      which part of the region a listing is in
jobradar/render.py     the owner's page, ranked around his own target roles
jobradar/public_page.py the published page: neutral order, visitor-chosen field and area
jobradar/fields.py     which field a role is in, from its title
jobradar/dashboard.py  the personal dashboard page (never published)
jobradar/inbox.py      reads saved board pages from inbox/
data/                  the job database and the dashboard CSVs
tests/                 parser, scoring, area and publish-gate tests
```

## Running it

```bash
pip install -r requirements.txt
python3 run.py
```

`run.py` sweeps the boards, writes `site/index.html` and `site/dashboard.html`, and prints a short digest. Useful flags: `--no-fetch` rebuilds from what is already stored, `--no-dashboard` skips the personal page, `--config FILE` uses a different rules file, `--verbose` shows every request.

## How the live page updates itself

`.github/workflows/refresh.yml` runs `scripts/publish.py` on a schedule, and by hand from the Actions tab:

- **Schedule:** `20 4 * * *` and `20 16 * * *` UTC, which are 06:20 and 18:20 in Cairo. Two attempts a day, because a board that refuses the morning sweep usually answers the evening one. GitHub can start a scheduled run late (a delay of an hour or more is normal); it never runs early.
- The workflow installs the requirements, runs the tests, sweeps the boards, rebuilds `index.html`, and commits it. GitHub Pages then redeploys from `main`.

`scripts/publish.py` will not replace a good page with a bad one. It publishes only when all of these hold:

- at least one board answered;
- the page would have at least `public.min_listings` roles (25 by default);
- the page would not drop below `public.max_drop_ratio` of the last published count (70% by default).

A board that is blocked or errors is a **warning**, never a reason to abort: the boards refuse whole networks, and a datacenter IP (a GitHub runner, for example) gets a 403 or a bot check while the same request answers from a home connection. Warnings go into the run log and into `site-state.json`, under `warnings`, and the page publishes from whatever boards did answer.

It fails the run, loudly, in the log, when:

- no board answered at all;
- the page would be too thin (below `public.min_listings`) or would shrink sharply (below `public.max_drop_ratio` of the last published count).

A failed run still records what the boards did in `site-state.json`, so the next run knows which blocks are new, and it leaves `index.html` untouched.

The database `data/jobs.db` is committed on purpose: it is the memory of everything the radar has seen, so a day with a small sweep still shows a full page, and a role keeps its original "first seen" date. Roles no board has listed for `public.retention_days` (45) are dropped.

## Widening the region

Everything about where the radar looks lives in the `region` block of `config.json`. Nothing else needs editing.

| key | what it does |
| --- | --- |
| `label`, `title`, `eyebrow`, `lede` | the wording at the top of the page |
| `slug` | the Wuzzuf listing path: `Jobs-in-{slug}` |
| `query` | the location string for LinkedIn and Indeed |
| `arabic` | the Arabic keyword for Tanqeeb |
| `match` | what counts as inside the region, matched against each board's own location text |
| `areas` | the filter buttons, most specific first, each with the words that identify it |

To cover all of Egypt, for example: set `label` to `Egypt`, `title` to `Egypt Job Radar`, `slug` to `Egypt`, `query` to `Egypt`, `arabic` to `مصر`, replace `match` with the governorates you want to keep (or with `["egypt"]`), and replace `areas` with one entry per governorate. Then raise `public.min_listings` and the `max_pages` of each source in `sources`, because a wider sweep returns far more rows.

## The dashboard

`site/dashboard.html` is his own page and is never published. It is driven by three CSV files in `data/` that you edit in Excel, Google Sheets or any text editor:

| file | columns |
| --- | --- |
| `data/applications.csv` | `company, role, source, applied_on, status, link, notes` |
| `data/money.csv` | `date, kind (income/expense), label, amount_egp, notes` |
| `data/content.csv` | `date, platform, title, status, link, notes` |

Add a row, run `python3 run.py` again, and the page updates. It only shows numbers it can compute from those rows. The rows shipped in `data/` are demo rows.

## Tests

```bash
python3 -m unittest discover -s tests
```

The parser tests use captured HTML fixtures in `tests/fixtures/`, so they fail loudly if a board changes its markup and a parser starts returning nothing. `tests/test_public.py` covers the area labels, the region config, the publish gate, and what the public page ships.

## Notes

- Board markup changes often, so each source parser is small and separate, with its own fixture.
- Requests are throttled per host with a pause between them, and a board that blocks the sweep is reported on the page rather than retried in a loop.
- The radar never logs in anywhere: everything it reads is a public listing page.
