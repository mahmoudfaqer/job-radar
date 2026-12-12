"""The second page: your own dashboard.

Three things worth seeing in one place, each backed by a plain CSV he can
open in Excel, Google Sheets or any text editor:

    data/applications.csv   every job you have applied to, and where it stands
    data/money.csv          income and expenses, one line each
    data/content.csv        videos, design work, voice work

Keeping the data in CSV rather than in code means you own it: add a row, run
`python3 run.py` again, and the page updates. The page only ever shows numbers
it can compute from those rows, so it never invents progress.
"""

import csv
import os
from datetime import date, datetime

from html import escape

APPLICATION_COLUMNS = ["company", "role", "source", "applied_on", "status", "link", "notes"]
MONEY_COLUMNS = ["date", "kind", "label", "amount_egp", "notes"]
CONTENT_COLUMNS = ["date", "platform", "title", "status", "link", "notes"]

# Statuses that mean "the ball is in someone else's court" and "the ball is in
# your court". Everything else counts as a reply.
WAITING = {"awaiting reply", "applied", "awaiting", "submitted", ""}
ACTION = {"pending your part", "pending", "to do", "needs you"}

CSS = """
:root {
  --ink: #101828; --ink-soft: #475467; --muted: #667085;
  --paper: #eef1f6; --card: #ffffff; --line: #e4e8ef;
  --brand-a: #1b1b4b; --brand-b: #2d2f7a; --brand-c: #0d5c63;
  --it: #0f8a5f; --data: #2b5ce6; --adjacent: #b26a00;
  --warn: #b54708; --bad: #b42318; --good: #067647;
  --shadow: 0 1px 2px rgba(16,24,40,.06), 0 8px 24px rgba(16,24,40,.06);
}
* { box-sizing: border-box; }
body {
  margin: 0; padding: 18px 14px 64px;
  background: radial-gradient(1100px 420px at 50% -220px, #dfe7f1 0%, rgba(238,241,246,0) 70%), var(--paper);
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

header {
  background: linear-gradient(140deg, var(--brand-a) 0%, var(--brand-b) 55%, var(--brand-c) 100%);
  color: #fff; border-radius: 22px; padding: 22px 20px 18px;
  box-shadow: 0 14px 34px rgba(27,27,75,.28); position: relative; overflow: hidden;
}
header::after {
  content: ""; position: absolute; inset: auto -60px -90px auto; width: 240px; height: 240px;
  border-radius: 50%; background: radial-gradient(circle, rgba(255,255,255,.16), rgba(255,255,255,0) 70%);
}
header .eyebrow { font-size: 11.5px; letter-spacing: 1.6px; text-transform: uppercase;
  color: #b9c4ff; font-weight: 700; margin: 0 0 8px; }
header h1 { margin: 0 0 6px; font-size: 26px; line-height: 1.15; letter-spacing: -.4px; font-weight: 800; }
header p.lede { margin: 0; color: #cfd6f5; font-size: 14px; max-width: 46ch; }

h2.section { display: flex; align-items: baseline; justify-content: space-between; gap: 10px;
  font-size: 13px; letter-spacing: 1.1px; text-transform: uppercase; color: var(--ink-soft);
  margin: 26px 2px 10px; font-weight: 800; }
h2.section em { font-style: normal; color: var(--muted); font-weight: 600; letter-spacing: .4px; }

.tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 0 0 4px; }
@media (max-width: 520px) { .tiles { grid-template-columns: repeat(2, 1fr); } }
.tile { background: var(--card); border: 1px solid var(--line); border-radius: 14px;
  padding: 11px 12px; box-shadow: var(--shadow); }
.tile b { display: block; font-size: 22px; font-weight: 800; line-height: 1.1; }
.tile span { display: block; font-size: 10.5px; letter-spacing: .7px; text-transform: uppercase;
  color: var(--muted); margin-top: 3px; }
.tile.warn b { color: var(--warn); }
.tile.good b { color: var(--good); }

.card { background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 14px 15px; box-shadow: var(--shadow); margin: 0 0 10px; }
.row { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.row h3 { margin: 0 0 3px; font-size: 16px; line-height: 1.3; letter-spacing: -.2px; }
.row h3 a { color: var(--ink); text-decoration: none; }
.row .sub { margin: 0; font-size: 13.5px; color: var(--ink-soft); }
.row .when { margin: 5px 0 0; font-size: 12px; color: var(--muted); }
.pill { font-size: 10.5px; font-weight: 800; letter-spacing: .6px; text-transform: uppercase;
  padding: 4px 9px; border-radius: 999px; white-space: nowrap; }
.pill.wait { background: #fff4e5; color: var(--warn); }
.pill.act { background: #fdeceb; color: var(--bad); }
.pill.reply { background: #e6f6ee; color: var(--good); }
.pill.other { background: #f2f4f7; color: var(--ink-soft); }
.note { margin: 6px 0 0; font-size: 12.5px; color: var(--muted); }

.money-line { display: flex; justify-content: space-between; font-size: 14px; padding: 6px 0;
  border-bottom: 1px solid var(--line); }
.money-line:last-child { border-bottom: 0; }
.money-line .amt.in { color: var(--good); font-weight: 700; }
.money-line .amt.out { color: var(--bad); font-weight: 700; }
.bar { height: 10px; border-radius: 999px; background: #eceff4; overflow: hidden; margin: 10px 0 6px; }
.bar i { display: block; height: 100%; border-radius: 999px;
  background: linear-gradient(90deg, #0f8a5f, #12a06b); }
.goal { display: flex; justify-content: space-between; font-size: 12px; color: var(--muted); }

.empty { border: 1px dashed var(--line); border-radius: 14px; padding: 14px; color: var(--ink-soft);
  font-size: 13.5px; background: #fcfcfd; }
.empty code { background: #eef1f6; padding: 1px 5px; border-radius: 5px; font-size: 12px; }
footer { margin-top: 26px; text-align: center; color: var(--muted); font-size: 11.5px; line-height: 1.7; }
footer code { background: #e7ebf2; padding: 1px 5px; border-radius: 5px; font-size: 11px; }
"""


# -- reading the files ---------------------------------------------------
def read_csv(path, columns):
    """Read one CSV into dicts, creating it with a header row if missing."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerow(columns)
        return []
    with open(path, newline="", encoding="utf-8") as handle:
        rows = []
        for row in csv.DictReader(handle):
            rows.append({key: (row.get(key) or "").strip() for key in columns})
        return rows


def _parse_date(value):
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, pattern).date()
        except (TypeError, ValueError):
            continue
    return None


def _days_ago(value, today):
    parsed = _parse_date(value)
    return (today - parsed).days if parsed else None


# -- the numbers ---------------------------------------------------------
def application_stats(rows, today):
    total = len(rows)
    waiting = sum(1 for row in rows if row["status"].lower() in WAITING)
    action = sum(1 for row in rows if row["status"].lower() in ACTION)
    replied = total - waiting - action
    interviews = sum(1 for row in rows if "interview" in row["status"].lower())
    offers = sum(1 for row in rows if "offer" in row["status"].lower())
    last_week = sum(1 for row in rows
                    if (_days_ago(row["applied_on"], today) or 999) <= 7)
    return {
        "total": total, "waiting": waiting, "action": action, "replied": replied,
        "interviews": interviews, "offers": offers, "last_week": last_week,
        "reply_rate": round(100 * replied / total) if total else 0,
    }


def money_stats(rows, today):
    month = today.strftime("%Y-%m")
    income = expenses = 0.0
    this_month = []
    for row in rows:
        try:
            amount = float(row["amount_egp"] or 0)
        except ValueError:
            continue
        kind = row["kind"].lower()
        if kind.startswith("in"):
            income += amount
        else:
            expenses += amount
        if (row["date"] or "").startswith(month):
            this_month.append(row)
    return {"income": income, "expenses": expenses, "net": income - expenses,
            "this_month": len(this_month), "entries": len(rows)}


def content_stats(rows):
    done = sum(1 for row in rows if row["status"].lower() in {"published", "done", "live"})
    working = sum(1 for row in rows if row["status"].lower() in {"in production", "editing", "draft"})
    return {"total": len(rows), "done": done, "working": working}


# -- the page ------------------------------------------------------------
def render(data_dir, out_path, generated_at, income_goal):
    applications = read_csv(os.path.join(data_dir, "applications.csv"), APPLICATION_COLUMNS)
    money = read_csv(os.path.join(data_dir, "money.csv"), MONEY_COLUMNS)
    content = read_csv(os.path.join(data_dir, "content.csv"), CONTENT_COLUMNS)

    today = date.today()
    apps = application_stats(applications, today)
    cash = money_stats(money, today)
    posts = content_stats(content)

    out = []
    out.append("<!doctype html>")
    out.append('<html lang="en"><head><meta charset="utf-8">')
    out.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    out.append('<meta name="theme-color" content="#1b1b4b">')
    out.append("<title>My dashboard</title>")
    out.append("<style>%s</style></head><body><main>" % CSS)

    out.append('<nav class="pages"><a href="index.html">Job radar</a>'
               '<a class="on" href="dashboard.html">My dashboard</a></nav>')

    out.append("<header>")
    out.append('<p class="eyebrow">Applications &middot; money &middot; content</p>')
    out.append("<h1>My dashboard</h1>")
    out.append('<p class="lede">Everything I am running, in one place. '
               'The numbers below are computed from my own records.</p>')
    out.append("</header>")

    # -- applications ----------------------------------------------------
    out.append('<h2 class="section"><span>Applications</span><em>%d recorded</em></h2>' % apps["total"])
    out.append('<div class="tiles">')
    out.append('<div class="tile"><b>%d</b><span>total sent</span></div>' % apps["total"])
    out.append('<div class="tile"><b>%d</b><span>awaiting</span></div>' % apps["waiting"])
    out.append('<div class="tile good"><b>%d</b><span>replied</span></div>' % apps["replied"])
    out.append('<div class="tile warn"><b>%d</b><span>needs me</span></div>' % apps["action"])
    out.append("</div>")
    out.append('<p class="note" style="margin:0 0 12px">%d sent in the last 7 days &middot; '
               'reply rate %d%% &middot; %d interviews &middot; %d offers</p>'
               % (apps["last_week"], apps["reply_rate"], apps["interviews"], apps["offers"]))

    if applications:
        for row in sorted(applications, key=lambda r: r["applied_on"], reverse=True):
            out.append(_application_card(row, today))
    else:
        out.append('<p class="empty">No applications recorded yet. Add a line to '
                   '<code>data/applications.csv</code> and run again.</p>')

    # -- money -----------------------------------------------------------
    out.append('<h2 class="section"><span>Money</span><em>%d entries</em></h2>' % cash["entries"])
    out.append('<div class="card">')
    if money:
        out.append('<div class="tiles" style="margin-bottom:10px">')
        out.append('<div class="tile good"><b>%s</b><span>income</span></div>' % _egp(cash["income"]))
        out.append('<div class="tile"><b>%s</b><span>expenses</span></div>' % _egp(cash["expenses"]))
        out.append('<div class="tile"><b>%s</b><span>net</span></div>' % _egp(cash["net"]))
        out.append('<div class="tile"><b>%d</b><span>this month</span></div>' % cash["this_month"])
        out.append("</div>")
    if income_goal:
        progress = max(0, min(100, round(100 * cash["net"] / income_goal))) if income_goal else 0
        out.append('<div class="bar"><i style="width:%d%%"></i></div>' % progress)
        out.append('<p class="goal"><span>%d%% of the %s monthly target</span>'
                   '<span>%s to go</span></p>'
                   % (progress, _egp(income_goal), _egp(max(0, income_goal - cash["net"]))))
    if money:
        for row in sorted(money, key=lambda r: r["date"], reverse=True)[:12]:
            incoming = row["kind"].lower().startswith("in")
            out.append('<div class="money-line"><span>%s <span style="color:#98a2b3">'
                       '&middot; %s</span></span><span class="amt %s">%s%s</span></div>'
                       % (escape(row["label"] or row["kind"]),
                          escape(row["date"]), "in" if incoming else "out",
                          "" if incoming else "−", _egp(_amount(row))))
    else:
        out.append('<p class="empty">No money lines yet. Add income and expenses to '
                   '<code>data/money.csv</code> (columns: date, kind, label, amount_egp, notes).</p>')
    out.append("</div>")

    # -- content ---------------------------------------------------------
    out.append('<h2 class="section"><span>Content &amp; side work</span><em>%d items</em></h2>'
               % posts["total"])
    out.append('<div class="tiles" style="grid-template-columns:repeat(3,1fr)">')
    out.append('<div class="tile"><b>%d</b><span>tracked</span></div>' % posts["total"])
    out.append('<div class="tile good"><b>%d</b><span>published</span></div>' % posts["done"])
    out.append('<div class="tile warn"><b>%d</b><span>in progress</span></div>' % posts["working"])
    out.append("</div>")
    out.append('<div style="height:10px"></div>')
    if content:
        for row in sorted(content, key=lambda r: r["date"], reverse=True):
            out.append(_content_card(row))
    else:
        out.append('<p class="empty">Nothing tracked yet. Add rows to '
                   '<code>data/content.csv</code>.</p>')

    out.append("<footer>Data lives in <code>data/applications.csv</code>, "
               "<code>data/money.csv</code> and <code>data/content.csv</code> &middot; "
               "rebuilt on every run</footer>")
    out.append("</main></body></html>")

    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out))
    return out_path


def _application_card(row, today):
    status = row["status"] or "applied"
    lowered = status.lower()
    if lowered in ACTION:
        css = "act"
    elif lowered in WAITING:
        css = "wait"
    elif lowered in {"interview", "offer", "assessment done", "replied"}:
        css = "reply"
    else:
        css = "other"

    title = '<span dir="auto">%s</span>' % escape(row["role"] or "Role not named")
    if row["link"]:
        title = '<a href="%s" target="_blank" rel="noreferrer">%s</a>' % (escape(row["link"]), title)

    days = _days_ago(row["applied_on"], today)
    when = "applied %s" % escape(_pretty_date(row["applied_on"]))
    if days is not None:
        when += " &middot; %d day%s ago" % (days, "" if days == 1 else "s")
    if row["source"]:
        when += " &middot; %s" % escape(row["source"])

    note = ('<p class="note">%s</p>' % escape(row["notes"])) if row["notes"] else ""
    return ('<article class="card"><div class="row"><div>'
            '<h3>%s</h3><p class="sub">%s</p><p class="when">%s</p></div>'
            '<span class="pill %s">%s</span></div>%s</article>'
            % (title, escape(row["company"] or "Company not named"), when,
               css, escape(status), note))


def _pretty_date(value):
    """'2026-12-11' -> '11 Dec 2026'."""
    parsed = _parse_date(value)
    return parsed.strftime("%d %b %Y") if parsed else (value or "date not set")


def _content_card(row):
    title = '<span dir="auto">%s</span>' % escape(row["title"] or "Untitled")
    if row["link"]:
        title = '<a href="%s" target="_blank" rel="noreferrer">%s</a>' % (escape(row["link"]), title)
    note = ('<p class="note">%s</p>' % escape(row["notes"])) if row["notes"] else ""
    return ('<article class="card"><div class="row"><div>'
            '<h3>%s</h3><p class="sub">%s</p><p class="when">%s</p></div>'
            '<span class="pill %s">%s</span></div>%s</article>'
            % (title, escape(row["platform"] or "—"), escape(_pretty_date(row["date"])),
               _content_pill(row["status"]), escape(row["status"] or "tracked"), note))


def _content_pill(status):
    lowered = (status or "").lower()
    if lowered in {"in production", "editing", "draft"}:
        return "wait"
    if lowered in {"published", "done", "live"}:
        return "reply"
    return "other"


def _amount(row):
    try:
        return float(row["amount_egp"] or 0)
    except ValueError:
        return 0.0


def _egp(value):
    return "EGP %s" % format(round(value), ",d")
