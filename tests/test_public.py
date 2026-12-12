"""The public page: area labels, the publish gate, and what the page ships."""

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if os.path.join(HERE, "scripts") not in sys.path:
    sys.path.insert(0, os.path.join(HERE, "scripts"))

import publish
from jobradar import areas, config, fields, public_page, render, scoring, store
from jobradar.sources.base import Job, SourceResult


def region():
    return config.load(os.path.join(HERE, "config.json"))["region"]


class AreaTest(unittest.TestCase):
    def test_ain_sokhna_wins_over_suez(self):
        # "Ain Sokhna, As Suways" contains both words; the specific area wins.
        self.assertEqual(areas.classify("Ain Sokhna, As Suways, Egypt", region()), "sokhna")

    def test_plain_suez(self):
        self.assertEqual(areas.classify("Suez, Egypt", region()), "suez")

    def test_remote(self):
        self.assertEqual(areas.classify("Remote", region()), "remote")

    def test_outside_the_region(self):
        self.assertEqual(areas.classify("Ismailia, Egypt", region()), "elsewhere")

    def test_no_location(self):
        self.assertEqual(areas.classify("", region()), "elsewhere")


class RegionConfigTest(unittest.TestCase):
    def test_region_drives_the_scorer_locations(self):
        cfg = config.load(os.path.join(HERE, "config.json"))
        self.assertEqual(cfg["locations"], cfg["region"]["match"])
        self.assertIn("suez", cfg["locations"])

    def test_every_source_can_see_the_region(self):
        cfg = config.load(os.path.join(HERE, "config.json"))
        for name, block in cfg["sources"].items():
            self.assertEqual(block["region"]["slug"], cfg["region"]["slug"], name)

    def test_wuzzuf_url_uses_the_region(self):
        cfg = config.load(os.path.join(HERE, "config.json"))
        url = cfg["sources"]["wuzzuf"]["url_template"].format(
            region_slug=cfg["region"]["slug"], page=1)
        self.assertIn("Jobs-in-Suez", url)


class GateTest(unittest.TestCase):
    """What the workflow is allowed to publish."""

    public = {"min_listings": 25, "max_drop_ratio": 0.7}

    def result(self, source, status, count=10):
        jobs = [Job(source=source, title="t")] * count if status == "ok" else []
        return SourceResult(source=source, status=status, jobs=jobs,
                            detail="" if status == "ok" else "HTTP 403")

    def test_healthy_sweep_publishes(self):
        fatal, notes = publish.evaluate(
            [self.result("wuzzuf", "ok"), self.result("tanqeeb", "ok")],
            listings=80, previous={"listings": 90, "sources": {"wuzzuf": "ok"}},
            public=self.public)
        self.assertEqual(fatal, [])
        self.assertEqual(notes, [])

    def test_board_that_just_started_blocking_only_warns(self):
        # Boards refuse whole networks (a runner IP gets a 403), so a board
        # going silent is recorded as a warning and the healthy page publishes.
        fatal, notes = publish.evaluate(
            [self.result("wuzzuf", "blocked"), self.result("tanqeeb", "ok")],
            listings=80, previous={"listings": 90, "sources": {"wuzzuf": "ok"}},
            public=self.public)
        self.assertEqual(fatal, [])
        self.assertTrue(any("blocked now" in note for note in notes))

    def test_board_blocked_last_time_is_only_a_note(self):
        fatal, notes = publish.evaluate(
            [self.result("indeed", "blocked"), self.result("tanqeeb", "ok")],
            listings=80, previous={"listings": 90, "sources": {"indeed": "blocked"}},
            public=self.public)
        self.assertEqual(fatal, [])
        self.assertEqual(len(notes), 1)

    def test_partial_block_still_publishes_with_a_note(self):
        # LinkedIn answers a page, then rate-limits the next one: what it did
        # return is worth publishing, so this is a warning and not a stop.
        partial = SourceResult(source="linkedin", status="blocked",
                               jobs=[Job(source="linkedin", title="t")] * 30,
                               detail="HTTP 429")
        fatal, notes = publish.evaluate(
            [partial, self.result("tanqeeb", "ok")],
            listings=97, previous={"listings": 96, "sources": {"linkedin": "ok"}},
            public=self.public)
        self.assertEqual(fatal, [])
        self.assertTrue(any("partial sweep" in note for note in notes))

    def test_only_partial_sweeps_still_publish(self):
        # Every board refused, but one delivered listings before it did: that
        # is a page worth publishing, so it must not read as "no board answered".
        partial = SourceResult(source="linkedin", status="blocked",
                               jobs=[Job(source="linkedin", title="t")] * 80,
                               detail="HTTP 429")
        fatal, notes = publish.evaluate(
            [partial, self.result("wuzzuf", "blocked")],
            listings=97, previous={"listings": 96, "sources": {"linkedin": "ok"}},
            public=self.public)
        self.assertEqual(fatal, [])
        self.assertTrue(any("partial sweep" in note for note in notes))

    def test_no_board_answering_fails(self):
        fatal, _ = publish.evaluate(
            [self.result("wuzzuf", "blocked"), self.result("tanqeeb", "blocked")],
            listings=80, previous={"listings": 90, "sources": {"wuzzuf": "blocked"}},
            public=self.public)
        self.assertTrue(any("no board answered" in reason for reason in fatal))

    def test_too_few_listings_fails(self):
        fatal, _ = publish.evaluate(
            [self.result("tanqeeb", "ok")],
            listings=8, previous={"listings": 8}, public=self.public)
        self.assertTrue(any("below the 25" in reason for reason in fatal))

    def test_shrinking_page_is_refused(self):
        fatal, _ = publish.evaluate(
            [self.result("tanqeeb", "ok")],
            listings=40, previous={"listings": 96, "sources": {"tanqeeb": "ok"}},
            public=self.public)
        self.assertTrue(any("shrink" in reason for reason in fatal))


class FieldTest(unittest.TestCase):
    def field(self, title):
        return fields.classify(title, config.load(os.path.join(HERE, "config.json"))["fields"])

    def test_common_market_titles_land_in_their_field(self):
        cases = {
            "IT Support Specialist": "it",
            "Software Developer": "it",
            "Data Entry Clerk": "data",
            "Chief Accountant": "finance",
            "Civil Site Engineer": "engineering",
            "Production Operator": "manufacturing",
            "Sales Representative": "sales",
            "Marketing Specialist": "marketing",
            "Graphic Designer": "design",
            "Customer Service Agent": "customer",
            "HR Generalist": "hr",
            "Warehouse Supervisor": "logistics",
            "Pharmacist": "healthcare",
            "English Teacher": "education",
            "Hotel Receptionist": "hospitality",
            "Legal Counsel": "legal",
            "Chinese Translator": "translation",
            "Document Controller": "admin",
        }
        for title, expected in cases.items():
            self.assertEqual(self.field(title), expected, title)

    def test_specific_phrase_beats_a_generic_word(self):
        self.assertEqual(self.field("Technical Support Engineer"), "it")
        self.assertEqual(self.field("Customer Support Agent"), "customer")

    def test_unknown_titles_fall_back_to_other(self):
        self.assertEqual(self.field("Shift Coordinator"), "other")
        self.assertEqual(self.field(""), "other")

    def test_every_field_has_a_label(self):
        labels = fields.labels(config.load(os.path.join(HERE, "config.json"))["fields"])
        self.assertEqual(labels["it"], "IT & software")
        self.assertIn("hospitality", labels)


class PublicPageTest(unittest.TestCase):
    def build(self, dashboard_link):
        cfg = config.load(os.path.join(HERE, "config.json"))
        tmp = tempfile.mkdtemp()
        conn = store.connect(os.path.join(tmp, "jobs.db"))
        scorer = scoring.Scorer(cfg)
        jobs = [
            Job(source="wuzzuf", title="IT Support Specialist", company="Delta Cables",
                location="Ain Sokhna, As Suways, Egypt", url="https://example.test/1"),
            Job(source="tanqeeb", title="Data Entry Clerk", company="Suez Works",
                location="Suez, Egypt", url="https://example.test/2"),
        ]
        store.save_jobs(conn, scorer.score_all(jobs))
        out = os.path.join(tmp, "index.html")
        if dashboard_link:
            render.render(conn, out, "12 Dec 2026, 06:20", cfg, dashboard_link=True)
        else:
            public_page.render(conn, out, "12 Dec 2026, 06:20", cfg)
        with open(out, encoding="utf-8") as handle:
            return handle.read()

    def test_boards_section_lists_only_the_boards_that_answered(self):
        cfg = config.load(os.path.join(HERE, "config.json"))
        tmp = tempfile.mkdtemp()
        conn = store.connect(os.path.join(tmp, "jobs.db"))
        scorer = scoring.Scorer(cfg)
        store.save_jobs(conn, scorer.score_all([
            Job(source="linkedin", title="Production Engineer", company="Steel Works",
                location="Suez, Egypt", url="https://example.test/3"),
        ]))
        run_id = store.start_run(conn)
        store.log_source(conn, run_id, "linkedin", "ok", 13, "")
        store.log_source(conn, run_id, "wuzzuf", "blocked", 0,
                         "wuzzuf.net answered 403 with a block or bot-check page")
        store.finish_run(conn, run_id, 1, 1)
        out = os.path.join(tmp, "index.html")
        public_page.render(conn, out, "12 Dec 2026, 10:14", cfg)
        with open(out, encoding="utf-8") as handle:
            html = handle.read()
        self.assertIn("Boards swept", html)
        self.assertIn("LinkedIn", html)
        self.assertIn("12 Dec 2026, 10:14", html)
        self.assertNotIn("Wuzzuf", html)
        self.assertNotIn("bot-check page", html)
        self.assertNotIn(">blocked<", html)

    def test_page_has_search_and_both_filters(self):
        html = self.build(dashboard_link=False)
        self.assertIn('id="q"', html)
        self.assertIn('data-group="area"', html)
        self.assertIn('data-group="field"', html)
        self.assertIn('data-value="sokhna"', html)
        self.assertIn('data-area="suez"', html)
        self.assertIn('data-field=', html)

    def test_first_visit_step_is_there_and_remembers_in_the_browser(self):
        html = self.build(dashboard_link=False)
        self.assertIn('id="setup"', html)
        self.assertIn("What do you work in?", html)
        self.assertIn("jobradar.profile.v1", html)
        self.assertIn("localStorage", html)
        self.assertIn('id="who-change"', html)
        self.assertIn("looks at the job title", html)
        # the panel ships hidden so a reader without JavaScript sees the list,
        # and the script opens it when the browser has no saved choice
        self.assertIn('id="setup" hidden', html)
        self.assertIn("setup.hidden = false", html)

    def test_public_page_is_neutral(self):
        html = self.build(dashboard_link=False)
        self.assertNotIn("pts</span>", html)
        self.assertNotIn("IT &amp; support", html)
        self.assertNotIn('class="why', html)
        self.assertNotIn("Best fits", html)
        self.assertNotIn("ranked by how well they fit", html)

    def test_public_page_never_links_the_dashboard(self):
        html = self.build(dashboard_link=False)
        self.assertNotIn("dashboard.html", html)
        self.assertIn("dashboard.html", self.build(dashboard_link=True))

    def test_page_says_where_it_looks(self):
        html = self.build(dashboard_link=False)
        self.assertIn("<h1>Job Radar</h1>", html)
        self.assertIn("<title>Job Radar</title>", html)
        # the name no longer names the area, so the page must still say it
        self.assertIn("Suez governorate", html)
        self.assertIn("Suez and Ain Sokhna", html)


if __name__ == "__main__":
    unittest.main()
