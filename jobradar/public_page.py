"""The page a stranger lands on.

Different job from render.py: that one is the owner's page, ranked around his
own target roles. This one has to work for whoever opens the link, so it ranks
neutrally (newest first), never mentions a personal score, and asks the visitor
what field they work in and where they are, then keeps only what fits them.

The choice is stored in the visitor's own browser (localStorage). Nothing is
sent anywhere: there is no server in this project.

Matching is a keyword search over the job title, so it is a best guess. The
page says so where the visitor makes the choice, and the README says it too.
"""

from datetime import datetime
from html import escape

from . import areas as areas_module
from . import fields as fields_module
from . import store
from .render import CSS as BASE_CSS

PUBLIC_CSS = """
/* ---- setup and the who bar ---- */
.setup {
  background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 14px 15px 15px; box-shadow: var(--shadow); margin: 14px 0 0;
}
.setup h2 { margin: 0 0 4px; font-size: 17px; letter-spacing: -0.2px; }
.setup p.note { margin: 0; font-size: 12.5px; color: var(--muted); }
.setup .label {
  font-size: 10.5px; letter-spacing: .9px; text-transform: uppercase;
  color: var(--muted); font-weight: 800; margin: 9px 0 0;
}
.setup .go {
  font: inherit; font-size: 14px; font-weight: 700; padding: 10px 16px;
  border-radius: 12px; border: 1px solid var(--ink); background: var(--ink);
  color: #fff; cursor: pointer; margin: 14px 8px 0 0;
}
.setup .skip {
  font: inherit; font-size: 13px; font-weight: 600; padding: 10px 4px;
  border: 0; background: none; color: var(--ink-soft); cursor: pointer;
  text-decoration: underline;
}
.who {
  margin: 14px 0 0; padding: 11px 13px; border-radius: 12px;
  background: #e7f4f1; border: 1px solid #bfe3da; color: #08483f;
  font-size: 13.5px; display: flex; align-items: center; gap: 10px;
  justify-content: space-between; flex-wrap: wrap;
}
.who button {
  font: inherit; font-size: 13px; font-weight: 700; padding: 6px 12px;
  border-radius: 999px; border: 1px solid #08483f; background: #fff;
  color: #08483f; cursor: pointer;
}
/* ---- controls ---- */
.controls {
  background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 10px 13px 11px; box-shadow: var(--shadow); margin: 14px 0 0;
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
.chiprow { display: flex; flex-wrap: wrap; gap: 6px; margin: 5px 0 0; }
.chipbtn {
  font: inherit; font-size: 12.5px; font-weight: 700; letter-spacing: .2px;
  padding: 7px 11px; border-radius: 999px; border: 1px solid var(--line);
  background: #f2f4f7; color: var(--ink-soft); cursor: pointer;
}
.chipbtn.on { background: var(--ink); border-color: var(--ink); color: #fff; }
.controls .count { margin: 9px 0 0; font-size: 12px; color: var(--muted); }
[hidden] { display: none !important; }
/* ---- cards ---- */
.job .chip.field { background: #eef1f6; color: var(--ink-soft); }
.job h3 { margin-top: 0; }
"""

PUBLIC_JS = """
(function () {
  var KEY = 'jobradar.profile.v1';
  var cards = [].slice.call(document.querySelectorAll('article.job'));
  if (!cards.length) { return; }
  var box = document.getElementById('q');
  var counter = document.getElementById('count');
  var none = document.getElementById('none');
  var setup = document.getElementById('setup');
  var who = document.getElementById('who');
  var whoText = document.getElementById('who-text');
  var go = document.getElementById('setup-go');
  var skip = document.getElementById('setup-skip');
  var change = document.getElementById('who-change');
  var state = { field: 'all', area: 'all' };
  var total = cards.length;

  function read() {
    try { return JSON.parse(window.localStorage.getItem(KEY) || 'null'); } catch (e) { return null; }
  }
  function write(profile) {
    try { window.localStorage.setItem(KEY, JSON.stringify(profile)); } catch (e) {}
  }
  function nameOf(group, value) {
    var button = document.querySelector('.chipbtn[data-group="' + group + '"][data-value="' + value + '"]');
    return button ? button.getAttribute('data-name') : value;
  }
  function paint() {
    var buttons = document.querySelectorAll('.chipbtn');
    for (var i = 0; i < buttons.length; i += 1) {
      var group = buttons[i].getAttribute('data-group');
      buttons[i].classList.toggle('on', buttons[i].getAttribute('data-value') === state[group]);
    }
  }
  function apply() {
    var term = (box.value || '').trim().toLowerCase();
    var shown = 0;
    cards.forEach(function (card) {
      var ok = (state.field === 'all' || card.getAttribute('data-field') === state.field) &&
               (state.area === 'all' || card.getAttribute('data-area') === state.area) &&
               (!term || card.getAttribute('data-text').indexOf(term) !== -1);
      card.hidden = !ok;
      if (ok) { shown += 1; }
    });
    counter.textContent = shown + ' of ' + total + (total === 1 ? ' role' : ' roles');
    none.hidden = shown !== 0;
  }
  function summary() {
    if (state.field === 'all' && state.area === 'all') { return ''; }
    var what = state.field === 'all' ? 'All fields' : nameOf('field', state.field);
    var where = state.area === 'all' ? 'anywhere in the area' : nameOf('area', state.area);
    return 'Showing ' + what + ' in ' + where + '.';
  }
  function refresh() {
    paint();
    apply();
    var line = summary();
    whoText.textContent = line;
    who.hidden = line === '';
  }
  function choose(group, value) {
    state[group] = value;
    write(state);
    refresh();
  }

  box.addEventListener('input', apply);

  var buttons = document.querySelectorAll('.chipbtn');
  for (var i = 0; i < buttons.length; i += 1) {
    buttons[i].addEventListener('click', function () {
      choose(this.getAttribute('data-group'), this.getAttribute('data-value'));
    });
  }

  go.addEventListener('click', function () {
    write(state);
    setup.hidden = true;
    refresh();
  });
  skip.addEventListener('click', function () {
    state = { field: 'all', area: 'all' };
    write(state);
    setup.hidden = true;
    refresh();
  });
  change.addEventListener('click', function () {
    setup.hidden = false;
    setup.scrollIntoView({ behavior: 'smooth', block: 'center' });
  });

  var saved = read();
  if (saved && (saved.field || saved.area)) {
    state = { field: saved.field || 'all', area: saved.area || 'all' };
    setup.hidden = true;
  } else {
    setup.hidden = false;
  }
  refresh();
})();
"""


def render(conn, out_path, generated_at, cfg=None):
    """Write the public page: neutral order, visitor-chosen field and area."""
    cfg = cfg or {}
    region = cfg.get("region") or {}
    field_defs = cfg.get("fields") or fields_module.DEFAULTS
    field_labels = fields_module.labels(field_defs)

    jobs = [dict(row) for row in store.all_jobs(conn)]
    for row in jobs:
        row["field"] = fields_module.classify(row["title"], field_defs)
        row["area"] = areas_module.classify(row["location"], region)
    jobs.sort(key=lambda row: (row["first_seen"] or "", row["title"] or ""), reverse=True)

    runs = store.last_runs(conn, 1)
    run = runs[0] if runs else None
    sources = store.run_sources(conn, run["id"]) if run else []

    new_count = sum(1 for row in jobs if store.is_new(row["first_seen"]))
    area_count = len({row["field"] for row in jobs})
    title = region.get("title") or "Job radar"

    out = []
    out.append("<!doctype html>")
    out.append('<html lang="en"><head><meta charset="utf-8">')
    out.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    out.append('<meta name="theme-color" content="#062b3a">')
    out.append("<title>%s</title>" % escape(title))
    out.append("<style>%s%s</style></head><body><main>" % (BASE_CSS, PUBLIC_CSS))

    out.append("<header>")
    out.append('<p class="eyebrow">%s</p>' % escape(region.get("eyebrow") or ""))
    out.append("<h1>%s</h1>" % escape(title))
    out.append('<p class="lede">%s</p>'
               % escape(region.get("public_lede") or region.get("lede") or ""))
    out.append('<div class="stats">')
    out.append('<div class="stat"><b>%d</b><span>open roles</span></div>' % len(jobs))
    out.append('<div class="stat"><b>%d</b><span>fields</span></div>' % area_count)
    out.append('<div class="stat"><b>%d</b><span>new today</span></div>' % new_count)
    out.append("</div>")
    out.append('<p class="updated"><span class="dot"></span>Updated %s</p>' % escape(generated_at))
    out.append("</header>")

    # -- first visit -----------------------------------------------------
    out.append('<section class="setup" id="setup" hidden>')
    out.append("<h2>What do you work in?</h2>")
    out.append('<p class="note">Pick a field and an area and this page keeps only the roles that '
               'fit you. It stays in your browser. Matching looks at the job title, so a few '
               'roles will land in the wrong field.</p>')
    out.append('<p class="label">Your field</p><div class="chiprow">')
    for field_id, label in _fields_with_jobs(jobs, field_defs):
        out.append(_chip("field", field_id, label, _count(jobs, "field", field_id)))
    out.append("</div>")
    out.append('<p class="label">Your area</p><div class="chiprow">')
    for area_id, label in _areas_with_jobs(jobs, region):
        out.append(_chip("area", area_id, label, _count(jobs, "area", area_id)))
    out.append("</div>")
    out.append('<button type="button" class="go" id="setup-go">Show these roles</button>')
    out.append('<button type="button" class="skip" id="setup-skip">Skip, show everything</button>')
    out.append("</section>")

    out.append('<p class="who" id="who" hidden><span id="who-text"></span>'
               '<button type="button" id="who-change">Change</button></p>')

    # -- search and filters ----------------------------------------------
    out.append('<section class="controls">')
    out.append('<input id="q" type="search" autocomplete="off" '
               'placeholder="Search title, company or place" aria-label="Search roles">')
    out.append('<p class="count" id="count">%d roles</p>' % len(jobs))
    out.append('<p class="label">Field</p><div class="chiprow">')
    out.append(_chip("field", "all", "All fields", len(jobs)))
    for field_id, label in _fields_with_jobs(jobs, field_defs):
        out.append(_chip("field", field_id, label, _count(jobs, "field", field_id)))
    out.append("</div>")
    out.append('<p class="label">Area</p><div class="chiprow">')
    out.append(_chip("area", "all", "All areas", len(jobs)))
    for area_id, label in _areas_with_jobs(jobs, region):
        out.append(_chip("area", area_id, label, _count(jobs, "area", area_id)))
    out.append("</div>")
    out.append("</section>")

    out.append('<p class="empty-state" id="none" hidden>Nothing matches that. '
               'Try a shorter word, or pick another field.</p>')

    # -- the list ---------------------------------------------------------
    out.append('<h2 class="section"><span>Roles</span><em>newest first</em></h2>')
    for row in jobs:
        out.append(_job_card(row, field_labels))
    if not jobs:
        out.append('<p class="empty-state">No roles yet. The sweep runs on a schedule; this page shows when it last updated.</p>')

    # -- sources ----------------------------------------------------------
    # Only the boards that answered this run. Which boards refused, and why,
    # is a diagnostic for the run log and site-state.json, not for a visitor.
    answered = [source for source in sources if source["status"] == "ok"]
    if answered:
        out.append('<h2 class="section"><span>Boards swept</span><em>%s</em></h2>'
                   % escape(generated_at))
        out.append('<div class="sources">')
        for source in answered:
            out.append(
                '<div class="source">'
                '<span><b>%s</b><span class="count">%d listings</span></span></div>'
                % (escape(_pretty(source["source"])), source["found"])
            )
        out.append("</div>")

    out.append("<footer>Swept by a scheduled build &middot; "
               "your field and area stay in this browser</footer>")
    out.append("</main>")
    out.append("<script>%s</script>" % PUBLIC_JS)
    out.append("</body></html>")

    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out))
    return out_path


def _chip(group, value, label, count):
    return ('<button type="button" class="chipbtn" data-group="%s" data-value="%s" '
            'data-name="%s">%s <span class="n">%d</span></button>'
            % (escape(group), escape(value), escape(label), escape(label), count))


def _count(jobs, attribute, value):
    return sum(1 for row in jobs if row.get(attribute) == value)


def _fields_with_jobs(jobs, field_defs):
    present = {row["field"] for row in jobs}
    return [(field["id"], field.get("label") or field["id"])
            for field in field_defs if field.get("id") in present]


def _areas_with_jobs(jobs, region):
    present = {row["area"] for row in jobs}
    return [(area.get("id"), area.get("label") or area.get("id"))
            for area in region.get("areas", []) if area.get("id") in present]


def _short_date(value):
    try:
        return datetime.fromisoformat(value).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return (value or "")[:10]


def _pretty(name):
    return {"wuzzuf": "Wuzzuf", "linkedin": "LinkedIn", "tanqeeb": "Tanqeeb",
            "indeed": "Indeed"}.get(name, name.capitalize())


def _job_card(row, field_labels):
    searchable = " ".join([row["title"] or "", row["company"] or "", row["location"] or ""])
    label = field_labels.get(row["field"]) or "Other roles"
    bits = ['<article class="job" data-field="%s" data-area="%s" data-seen="%s" data-text="%s">'
            % (escape(row["field"]), escape(row["area"] or "elsewhere"),
               escape(row["first_seen"] or ""), escape(searchable.lower()))]

    top = ['<span class="chip field">%s</span>' % escape(label)]
    if store.is_new(row["first_seen"]):
        top.append('<span class="chip new">New</span>')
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
    facts.append("<span>added %s</span>" % escape(_short_date(row["first_seen"])))
    if row["posted"]:
        facts.append("<span>posted %s</span>" % escape(row["posted"]))
    bits.append('<p class="facts">%s</p>' % "".join(facts))

    bits.append("</article>")
    return "\n".join(bits)
