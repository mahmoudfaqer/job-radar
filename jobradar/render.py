"""The page you open on your phone.

One self-contained HTML file: styles inline, one small inline script for the
search box and the area and role buttons, no fonts or images fetched from the
network, so it opens from a file on the phone with no connection and nothing
to break.

Layout: a bold header that says what the page is and how fresh it is, the best
fits as cards with a colour-coded role band, then everything else folded away
under a summary, then a status strip showing which boards answered this sweep.
"""

from datetime import datetime
from html import escape

from . import areas as areas_module
from . import store

# Colour carries meaning: each role band gets one colour, used on the card's
# left edge and its badge, so a glance is enough to sort the page.
CSS = """
:root {
  --ink: #101828;
  --ink-soft: #475467;
  --muted: #667085;
  --paper: #eef1f6;
  --card: #ffffff;
  --line: #e4e8ef;
  --brand-a: #062b3a;
  --brand-b: #0d5c63;
  --brand-c: #12726b;
  --it: #0f8a5f;
  --data: #2b5ce6;
  --adjacent: #b26a00;
  --other: #7a869a;
  --new: #e8443a;
  --shadow: 0 1px 2px rgba(16, 24, 40, .06), 0 8px 24px rgba(16, 24, 40, .06);
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  padding: 18px 14px 64px;
  background:
    radial-gradient(1100px 420px at 50% -220px, #dfe7f1 0%, rgba(238, 241, 246, 0) 70%),
    var(--paper);
  color: var(--ink);
  font: 16px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
        "Helvetica Neue", "Noto Sans Arabic", Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
}
main { max-width: 760px; margin: 0 auto; }
nav.pages { display: flex; gap: 8px; margin: 0 0 14px; }
nav.pages a {
  flex: 1; text-align: center; text-decoration: none; font-size: 13px; font-weight: 700;
  letter-spacing: .3px; padding: 9px 12px; border-radius: 12px;
  background: #fff; color: var(--ink-soft); border: 1px solid var(--line);
}
nav.pages a.on { background: var(--ink); color: #fff; border-color: var(--ink); }

/* ---- header ---- */
header {
  background: linear-gradient(140deg, var(--brand-a) 0%, var(--brand-b) 58%, var(--brand-c) 100%);
  color: #fff;
  border-radius: 22px;
  padding: 22px 20px 18px;
  box-shadow: 0 14px 34px rgba(6, 43, 58, .28);
  position: relative;
  overflow: hidden;
}
header::after {
  content: "";
  position: absolute; inset: auto -60px -90px auto;
  width: 240px; height: 240px; border-radius: 50%;
  background: radial-gradient(circle, rgba(255,255,255,.16), rgba(255,255,255,0) 70%);
}
header .eyebrow {
  font-size: 11.5px; letter-spacing: 1.6px; text-transform: uppercase;
  color: #9fe3d3; font-weight: 700; margin: 0 0 8px;
}
header h1 {
  margin: 0 0 6px; font-size: 26px; line-height: 1.15; letter-spacing: -0.4px;
  font-weight: 800;
}
header p.lede { margin: 0 0 16px; color: #cfe6e2; font-size: 14px; max-width: 46ch; }
.stats { display: flex; gap: 8px; position: relative; z-index: 1; }
.stat {
  flex: 1 1 0; min-width: 0;
  background: rgba(255, 255, 255, .12);
  border: 1px solid rgba(255, 255, 255, .18);
  border-radius: 14px; padding: 9px 11px;
}
.stat b { display: block; font-size: 21px; font-weight: 800; line-height: 1.1; }
.stat span {
  display: block; font-size: 10.5px; letter-spacing: .7px; text-transform: uppercase;
  color: #cfe6e2; margin-top: 2px;
}
.updated {
  margin: 12px 0 0; font-size: 12px; color: #a9d8cf;
  display: flex; align-items: center; gap: 6px;
}
.dot { width: 7px; height: 7px; border-radius: 50%; background: #4ade80; display: inline-block; }

/* ---- legend ---- */
.legend { display: flex; flex-wrap: wrap; gap: 6px; margin: 16px 0 0; }
.legend span {
  font-size: 11.5px; font-weight: 700; letter-spacing: .3px;
  padding: 5px 10px; border-radius: 999px; color: #fff;
}

/* ---- sections ---- */
h2.section {
  display: flex; align-items: baseline; justify-content: space-between; gap: 10px;
  font-size: 13px; letter-spacing: 1.1px; text-transform: uppercase;
  color: var(--ink-soft); margin: 26px 2px 10px; font-weight: 800;
}
h2.section em { font-style: normal; color: var(--muted); font-weight: 600; letter-spacing: .4px; }

/* ---- job cards ---- */
.job {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 14px 15px 13px 17px;
  margin: 0 0 10px;
  box-shadow: var(--shadow);
  position: relative;
  overflow: hidden;
}
.job::before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 5px;
  background: var(--other);
}
.job.it::before { background: var(--it); }
.job.data::before { background: var(--data); }
.job.adjacent::before { background: var(--adjacent); }

.job .top { display: flex; align-items: center; gap: 6px; margin-bottom: 7px; flex-wrap: wrap; }
.chip {
  font-size: 10.5px; font-weight: 800; letter-spacing: .6px; text-transform: uppercase;
  padding: 4px 9px; border-radius: 999px; color: #fff; background: var(--other);
}
.chip.it { background: var(--it); }
.chip.data { background: var(--data); }
.chip.adjacent { background: var(--adjacent); }
.chip.new {
  background: var(--new);
  box-shadow: 0 0 0 3px rgba(232, 68, 58, .14);
}
.chip.ghost {
  background: #f2f4f7; color: var(--ink-soft); font-weight: 700;
}
.job h3 { margin: 0 0 4px; font-size: 17.5px; line-height: 1.3; letter-spacing: -0.2px; }
.job h3 a { color: var(--ink); text-decoration: none; }
.job h3 a:active, .job h3 a:hover { color: var(--brand-c); text-decoration: underline; }
.job .where { margin: 0; font-size: 14px; color: var(--ink-soft); }
.job .where b { color: var(--ink); font-weight: 650; }
.job .facts { margin: 7px 0 0; font-size: 12px; color: var(--muted); }
.job .facts span + span::before { content: " · "; }
.job .why { margin: 8px 0 0; font-size: 12.5px; color: var(--muted); }
.job .why.ok { color: #067647; }

/* ---- fold-away list ---- */
details.more {
  background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 12px 15px; box-shadow: var(--shadow);
}
details.more summary {
  cursor: pointer; font-size: 14px; font-weight: 700; color: var(--ink-soft);
  list-style: none;
}
details.more summary::-webkit-details-marker { display: none; }
details.more summary::after { content: " ▾"; color: var(--muted); }
details.more[open] summary::after { content: " ▴"; }
details.more .job { box-shadow: none; margin-top: 10px; background: #fcfcfd; }

/* ---- sources ---- */
.sources { display: grid; gap: 8px; }
.source {
  display: grid; grid-template-columns: 1fr auto; gap: 2px 10px; align-items: center;
  background: var(--card); border: 1px solid var(--line); border-radius: 12px;
  padding: 10px 13px; font-size: 13.5px;
}
.source b { font-weight: 700; }
.source .count { color: var(--muted); font-size: 12.5px; margin-left: 6px; }
.source .detail {
  grid-column: 1 / -1; margin: 3px 0 0; font-size: 12px; color: var(--muted);
}
.source .state { font-size: 11px; font-weight: 800; letter-spacing: .6px;
  text-transform: uppercase; padding: 3px 8px; border-radius: 999px; }
.state.ok { background: #e6f6ee; color: #067647; }
.state.blocked { background: #fdeceb; color: #b42318; }
.state.empty { background: #fff4e5; color: #b54708; }
.state.error { background: #fff4e5; color: #b54708; }
.state.disabled { background: #f2f4f7; color: #667085; }

/* ---- footer ---- */
footer {
  margin-top: 26px; text-align: center; color: var(--muted); font-size: 11.5px;
  line-height: 1.7;
}
footer code { background: #e7ebf2; padding: 1px 5px; border-radius: 5px; font-size: 11px; }
.empty-state {
  background: var(--card); border: 1px dashed var(--line); border-radius: 16px;
  padding: 18px; color: var(--ink-soft); font-size: 14px;
}

/* ---- filter and search ---- */
.controls {
  background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 12px 13px 13px; box-shadow: var(--shadow); margin: 14px 0 0;
}
.controls input[type=search] {
  width: 100%; font: inherit; font-size: 15px; padding: 11px 12px;
  border-radius: 12px; border: 1px solid var(--line); background: #f8fafc; color: var(--ink);
}
.controls input[type=search]:focus { outline: 2px solid var(--brand-c); outline-offset: 1px; background: #fff; }
.controls .label {
  font-size: 10.5px; letter-spacing: .9px; text-transform: uppercase;
  color: var(--muted); font-weight: 800; margin: 12px 0 0;
}
.chiprow { display: flex; flex-wrap: wrap; gap: 6px; margin: 7px 0 0; }
.chipbtn {
  font: inherit; font-size: 12.5px; font-weight: 700; letter-spacing: .2px;
  padding: 7px 11px; border-radius: 999px; border: 1px solid var(--line);
  background: #f2f4f7; color: var(--ink-soft); cursor: pointer;
}
.chipbtn.on { background: var(--ink); border-color: var(--ink); color: #fff; }
.controls .count { margin: 11px 0 0; font-size: 12px; color: var(--muted); }
[hidden] { display: none !important; }
"""

TIER_CLASS = {"it": "it", "data": "data", "adjacent": "adjacent"}

# Search and the two chip rows, in plain JavaScript: no framework, no request,
# nothing to load. Without it every card stays visible, so the page still works.
FILTER_JS = """
(function () {
  var cards = [].slice.call(document.querySelectorAll('article.job'));
  if (!cards.length) { return; }
  var box = document.getElementById('q');
  var counter = document.getElementById('count');
  var none = document.getElementById('none');
  var state = {area: 'all', role: 'all'};
  var total = cards.length;

  function apply() {
    var term = (box.value || '').trim().toLowerCase();
    var shown = 0;
    cards.forEach(function (card) {
      var ok = (state.area === 'all' || card.getAttribute('data-area') === state.area) &&
               (state.role === 'all' || card.getAttribute('data-role') === state.role) &&
               (!term || card.getAttribute('data-text').indexOf(term) !== -1);
      card.hidden = !ok;
      if (ok) { shown += 1; }
    });
    counter.textContent = shown + ' of ' + total + (total === 1 ? ' role' : ' roles');
    none.hidden = shown !== 0;
    var blocks = document.querySelectorAll('[data-block]');
    for (var i = 0; i < blocks.length; i += 1) {
      blocks[i].hidden = blocks[i].querySelectorAll('article.job:not([hidden])').length === 0;
    }
  }

  box.addEventListener('input', apply);
  var buttons = document.querySelectorAll('.chipbtn');
  for (var i = 0; i < buttons.length; i += 1) {
    buttons[i].addEventListener('click', function () {
      var group = this.getAttribute('data-group');
      state[group] = this.getAttribute('data-value');
      var same = document.querySelectorAll('.chipbtn[data-group="' + group + '"]');
      for (var j = 0; j < same.length; j += 1) {
        same[j].classList.toggle('on', same[j] === this);
      }
      apply();
    });
  }

  var hash = (location.hash || '').replace('#', '');
  if (hash.indexOf('area=') === 0) {
    var wanted = document.querySelector('.chipbtn[data-group="area"][data-value="' + hash.slice(5) + '"]');
    if (wanted) { wanted.click(); }
  }
  apply();
})();
"""


def render(conn, out_path, generated_at, cfg=None, dashboard_link=True):
    """Write the page for one sweep.

    cfg carries the region wording and the role tiers; dashboard_link is off
    for the public copy, which must never point at the personal dashboard.
    """
    cfg = cfg or {}
    region = cfg.get("region") or {}
    jobs = [dict(row) for row in store.all_jobs(conn)]
    runs = store.last_runs(conn, 1)
    run = runs[0] if runs else None
    sources = store.run_sources(conn, run["id"]) if run else []

    for row in jobs:
        row["area"] = areas_module.classify(row["location"], region)

    fits = [row for row in jobs if row["is_fit"]]
    rest = [row for row in jobs if not row["is_fit"]]
    new_count = sum(1 for row in jobs if store.is_new(row["first_seen"]))
    title = region.get("title") or "Job radar"
    eyebrow = region.get("eyebrow") or ""
    lede = region.get("lede") or ""

    out = []
    out.append("<!doctype html>")
    out.append('<html lang="en"><head><meta charset="utf-8">')
    out.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    out.append('<meta name="theme-color" content="#062b3a">')
    out.append("<title>%s</title>" % escape(title))
    out.append("<style>%s</style></head><body><main>" % CSS)
    if dashboard_link:
        out.append('<nav class="pages"><a class="on" href="index.html">Job radar</a>'
                   '<a href="dashboard.html">My dashboard</a></nav>')

    # -- header ---------------------------------------------------------
    out.append("<header>")
    out.append('<p class="eyebrow">%s</p>' % escape(eyebrow))
    out.append("<h1>%s</h1>" % escape(title))
    out.append('<p class="lede">%s</p>' % escape(lede))
    out.append('<div class="stats">')
    out.append('<div class="stat"><b>%d</b><span>open roles</span></div>' % len(jobs))
    out.append('<div class="stat"><b>%d</b><span>good fits</span></div>' % len(fits))
    out.append('<div class="stat"><b>%d</b><span>new today</span></div>' % new_count)
    out.append("</div>")
    out.append('<p class="updated"><span class="dot"></span>Updated %s</p>' % escape(generated_at))
    out.append("</header>")

    # -- search and filters ----------------------------------------------
    out.append('<section class="controls">')
    out.append('<input id="q" type="search" autocomplete="off" '
               'placeholder="Search title, company or place" aria-label="Search roles">')
    out.append('<p class="label">Area</p><div class="chiprow">')
    out.append(_chip("area", "all", "All areas", len(jobs), True))
    for area_id, label in _areas_with_jobs(jobs, region):
        out.append(_chip("area", area_id, label,
                         sum(1 for row in jobs if row["area"] == area_id), False))
    out.append("</div>")
    out.append('<p class="label">Role</p><div class="chiprow">')
    out.append(_chip("role", "all", "All roles", len(jobs), True))
    for tier_id, label in _roles_with_jobs(jobs, cfg):
        out.append(_chip("role", tier_id, label,
                         sum(1 for row in jobs if (row["tier"] or "other") == tier_id), False))
    out.append("</div>")
    out.append('<p class="count" id="count">%d roles</p>' % len(jobs))
    out.append("</section>")

    out.append('<p class="empty-state" id="none" hidden>No role matches that search. '
               'Try a shorter word, or pick another area.</p>')

    # -- best fits ------------------------------------------------------
    out.append('<div data-block>')
    out.append('<h2 class="section"><span>Best fits</span><em>%d</em></h2>' % len(fits))
    if fits:
        for row in fits:
            out.append(_job_card(row, detailed=True))
    else:
        out.append('<p class="empty-state">No role matched the fit rules this sweep. '
                   'The boards still ran; the roles they returned are below.</p>')
    out.append("</div>")

    # -- everything else -------------------------------------------------
    if rest:
        out.append('<div data-block>')
        out.append('<h2 class="section"><span>Kept, not a fit</span><em>%d</em></h2>' % len(rest))
        out.append('<details class="more"><summary>Show the %d roles that did not match '
                   '(wrong area, wrong kind of work, or too senior)</summary>' % len(rest))
        for row in rest:
            out.append(_job_card(row, detailed=False))
        out.append("</details>")
        out.append("</div>")

    # -- sources ---------------------------------------------------------
    if sources:
        out.append('<div data-block>')
        out.append('<h2 class="section"><span>Boards swept</span><em>this run</em></h2>')
        out.append('<div class="sources">')
        for source in sources:
            detail = ('<p class="detail">%s</p>' % escape(source["detail"])
                      if source["detail"] else "")
            out.append(
                '<div class="source">'
                '<span><b>%s</b><span class="count">%d listings</span></span>'
                '<span class="state %s">%s</span>%s</div>'
                % (escape(_pretty(source["source"])), source["found"],
                   escape(source["status"]), escape(source["status"]), detail)
            )
        out.append("</div>")
        out.append("</div>")

    out.append("<footer>Swept every morning by a scheduled build &middot; history in "
               "<code>data/jobs.db</code> &middot; fit rules in <code>config.json</code></footer>")
    out.append("</main>")
    out.append("<script>%s</script>" % FILTER_JS)
    out.append("</body></html>")

    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out))
    return out_path


def _chip(group, value, label, count, active):
    return ('<button type="button" class="chipbtn%s" data-group="%s" data-value="%s">'
            '%s <span class="n">%d</span></button>'
            % (" on" if active else "", escape(group), escape(value),
               escape(label), count))


def _areas_with_jobs(jobs, region):
    """Area id and label for every area that has at least one listing."""
    present = {row["area"] for row in jobs}
    out = []
    for area in region.get("areas", []):
        area_id = area.get("id")
        if area_id in present:
            out.append((area_id, area.get("label") or area_id))
    return out


def _roles_with_jobs(jobs, cfg):
    """Tier id and label for every role tier that has at least one listing."""
    present = {(row["tier"] or "other") for row in jobs}
    out = []
    for tier in cfg.get("tiers", []):
        if tier.get("id") in present:
            out.append((tier["id"], tier.get("label") or tier["id"]))
    if "other" in present:
        out.append(("other", "Other roles"))
    return out


def _short_date(value):
    """'2026-12-12T00:25:00+02:00' -> '12 Dec 2026'."""
    try:
        return datetime.fromisoformat(value).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return (value or "")[:10]


def _pretty(name):
    return {"wuzzuf": "Wuzzuf", "linkedin": "LinkedIn", "tanqeeb": "Tanqeeb",
            "indeed": "Indeed"}.get(name, name.capitalize())


def _job_card(row, detailed):
    tier = row["tier"] or "other"
    css_class = TIER_CLASS.get(tier, "other")
    searchable = " ".join([row["title"] or "", row["company"] or "", row["location"] or ""])
    bits = ['<article class="job %s" data-role="%s" data-area="%s" data-text="%s">'
            % (css_class, escape(tier), escape(row["area"] or "elsewhere"),
               escape(searchable.lower()))]

    top = ['<span class="chip %s">%s</span>' % (css_class, escape(row["tier_label"]))]
    if store.is_new(row["first_seen"]):
        top.append('<span class="chip new">New</span>')
    if detailed and row["score"]:
        top.append('<span class="chip ghost">%d pts</span>' % row["score"])
    bits.append('<div class="top">%s</div>' % "".join(top))

    if row["url"]:
        title = ('<a href="%s" target="_blank" rel="noreferrer" dir="auto">%s</a>'
                 % (escape(row["url"]), escape(row["title"])))
    else:
        title = '<span dir="auto">%s</span>' % escape(row["title"])
    bits.append("<h3>%s</h3>" % title)

    bits.append('<p class="where"><b>%s</b> &middot; %s</p>'
                % (escape(row["company"] or "Company not named"),
                   escape(row["location"] or "Location not stated")))

    facts = ['<span>%s</span>' % escape(_pretty(row["source"]))]
    facts.append("<span>first seen %s</span>" % escape(_short_date(row["first_seen"])))
    if row["posted"]:
        facts.append("<span>posted %s</span>" % escape(row["posted"]))
    bits.append('<p class="facts">%s</p>' % "".join(facts))

    if row["reason"]:
        bits.append('<p class="why%s">%s</p>'
                    % (" ok" if row["is_fit"] else "", escape(row["reason"])))
    bits.append("</article>")
    return "\n".join(bits)
