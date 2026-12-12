# Job Radar

A small Python tool that collects job openings around Suez and Ain Sokhna, scores each one against a target profile, and renders the result as a single static HTML page.

**Live demo:** https://mahmoudfaqer.github.io/job-radar/

The demo is a static snapshot: the openings were collected from public job boards (Wuzzuf, LinkedIn, Tanqeeb, Indeed), scored, and rendered once. Nothing on the page is interactive beyond the filters that ship with the HTML.

## What it does

1. **Collects** postings for a set of search terms and locations from job boards, saving each one to a local SQLite database so a posting is never stored twice.
2. **Scores** each posting against a profile: a role tier (IT and support, data entry and analysis, admin and logistics), keyword matches, and freshness.
3. **Renders** the scored list into one self-contained HTML file: a header with counts, a legend, filters by tier, and a card per opening with company, location, source and posting age.

The page has no external dependencies. The CSS is inline and the only outbound links are the original job postings, so the file works offline and can be opened straight from a phone.

## Layout

```
run.py                 entry point: collect, score, render
jobradar/config.py     search terms, locations, tiers, weights
jobradar/store.py      SQLite storage and de-duplication
jobradar/sources/      one module per job board
jobradar/scoring.py    tier and keyword scoring
jobradar/render.py     HTML rendering
site/index.html        the rendered page (the demo)
```

## Running it

```bash
python3 run.py
```

The script writes `site/index.html`. No third-party packages are required.

## Notes

- Board layouts change, so the parsers are kept small and separate per source, with fixture pages in `tests/` for each one.
- Postings are de-duplicated on a normalised URL and title so a daily run does not repeat the same role.
- The rendered page is deliberately static: it is a snapshot, not a live service.
