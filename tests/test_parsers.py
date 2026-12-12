"""Parser and logic tests. Run with:  python3 -m unittest discover -s tests

The HTML fixtures in tests/fixtures are real responses captured from the live
sites, so these tests catch a board changing its markup before the radar
silently starts returning nothing.
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from jobradar import config, dashboard, scoring, store
from jobradar.sources import linkedin, tanqeeb, wuzzuf
from jobradar.sources.base import Job, parse_years

HERE = os.path.dirname(os.path.abspath(__file__))


def fixture(name):
    with open(os.path.join(HERE, "fixtures", name), encoding="utf-8", errors="replace") as handle:
        return handle.read()


class WuzzufParserTest(unittest.TestCase):
    def test_page_one(self):
        jobs = wuzzuf.parse_listing(fixture("wuzzuf_suez_p1.html"), "https://wuzzuf.net/a/Jobs-in-Suez")
        self.assertEqual(len(jobs), 20)
        first = jobs[0]
        self.assertEqual(first.title, "Senior Electrical Engineer")
        self.assertEqual(first.company, "EKC Egypt")
        self.assertEqual(first.location, "Ain Sokhna, Suez, Egypt")
        self.assertEqual(first.posted, "10 days ago")
        self.assertTrue(first.url.startswith("https://wuzzuf.net/jobs/p/"))

    def test_experience_range_read(self):
        jobs = wuzzuf.parse_listing(fixture("wuzzuf_suez_p1.html"), "https://wuzzuf.net/")
        self.assertEqual((jobs[0].years_min, jobs[0].years_max), (5, 10))


class LinkedInParserTest(unittest.TestCase):
    def test_cards(self):
        jobs = linkedin.parse_listing(fixture("linkedin_suez.html"), "https://www.linkedin.com/")
        self.assertEqual(len(jobs), 9)
        self.assertTrue(all(job.url for job in jobs), "every card must carry a link")
        self.assertTrue(any(job.location.startswith("Ain Sokhna") for job in jobs))


class TanqeebParserTest(unittest.TestCase):
    def test_cards_and_area_filter(self):
        jobs = tanqeeb.parse_listing(fixture("tanqeeb_search.html"), "https://egypt.tanqeeb.com/")
        self.assertEqual(len(jobs), 20)
        self.assertTrue(all(job.url.startswith("https://egypt.tanqeeb.com/") for job in jobs))
        self.assertFalse(any(tanqeeb.in_area(job) for job in jobs),
                         "this fixture is Cairo/Luxor only")


class ScoringTest(unittest.TestCase):
    def setUp(self):
        self.scorer = scoring.Scorer(config.load(os.path.join(HERE, "..", "config.json")))

    def job(self, title, location="Suez, Egypt", years_min=None):
        return Job(source="test", title=title, location=location, years_min=years_min)

    def test_it_role_is_top_fit(self):
        row = self.scorer.score(self.job("IT Support Specialist"))
        self.assertTrue(row["is_fit"])
        self.assertEqual(row["tier"], "it")
        self.assertEqual(row["score"], 100)

    def test_data_role(self):
        row = self.scorer.score(self.job("Data Entry Clerk"))
        self.assertEqual(row["tier"], "data")
        self.assertTrue(row["is_fit"])

    def test_adjacent_role(self):
        row = self.scorer.score(self.job("Document Controller"))
        self.assertEqual(row["tier"], "adjacent")
        self.assertTrue(row["is_fit"])

    def test_outside_area_is_kept_but_not_a_fit(self):
        row = self.scorer.score(self.job("IT Support Specialist", location="Cairo, Egypt"))
        self.assertFalse(row["is_fit"])
        self.assertIn("outside Suez", row["reason"])

    def test_remote_counts(self):
        row = self.scorer.score(self.job("Data Analyst", location="Remote"))
        self.assertTrue(row["is_fit"])

    def test_senior_title_rejected(self):
        row = self.scorer.score(self.job("IT Manager"))
        self.assertFalse(row["is_fit"])
        self.assertIn("senior", row["reason"])

    def test_experience_gate(self):
        row = self.scorer.score(self.job("IT Support Engineer", years_min=5))
        self.assertFalse(row["is_fit"])
        self.assertIn("years", row["reason"])

    def test_unrelated_role(self):
        row = self.scorer.score(self.job("Spa Therapist"))
        self.assertFalse(row["is_fit"])
        self.assertEqual(row["tier"], "other")


class StoreTest(unittest.TestCase):
    def test_second_run_is_not_new(self):
        with tempfile.TemporaryDirectory() as folder:
            conn = store.connect(os.path.join(folder, "jobs.db"))
            job = Job(source="test", title="IT Officer", company="Acme",
                      location="Suez, Egypt", url="https://example.test/1")
            row = scoring.Scorer(config.load(os.path.join(HERE, "..", "config.json"))).score(job)

            self.assertEqual(len(store.save_jobs(conn, [row])), 1)
            self.assertEqual(len(store.save_jobs(conn, [row])), 0)
            stored = store.all_jobs(conn)
            self.assertEqual(len(stored), 1)
            self.assertEqual(stored[0]["seen_count"], 2)


class DashboardTest(unittest.TestCase):
    def test_stats_and_page(self):
        import datetime
        today = datetime.date(2026, 12, 12)
        rows = [
            {"company": "A", "role": "IT Support", "source": "Wuzzuf",
             "applied_on": "2026-12-11", "status": "awaiting reply", "link": "", "notes": ""},
            {"company": "B", "role": "Data Entry", "source": "Email",
             "applied_on": "2026-12-10", "status": "pending your part", "link": "", "notes": ""},
            {"company": "C", "role": "Analyst", "source": "Site",
             "applied_on": "2026-12-09", "status": "interview", "link": "", "notes": ""},
        ]
        stats = dashboard.application_stats(rows, today)
        self.assertEqual(stats["total"], 3)
        self.assertEqual(stats["waiting"], 1)
        self.assertEqual(stats["action"], 1)
        self.assertEqual(stats["replied"], 1)
        self.assertEqual(stats["interviews"], 1)

        money = [{"date": "2026-12-01", "kind": "income", "label": "Salary",
                  "amount_egp": "20000", "notes": ""},
                 {"date": "2026-12-02", "kind": "expense", "label": "Rent",
                  "amount_egp": "3000", "notes": ""}]
        cash = dashboard.money_stats(money, today)
        self.assertEqual(cash["income"], 20000)
        self.assertEqual(cash["expenses"], 3000)
        self.assertEqual(cash["net"], 17000)

    def test_render_writes_a_page(self):
        with tempfile.TemporaryDirectory() as folder:
            out = os.path.join(folder, "dashboard.html")
            dashboard.render(folder, out, "12 Dec 2026, 01:00", 20000)
            html = open(out, encoding="utf-8").read()
            self.assertIn("My dashboard", html)
            self.assertIn("Applications", html)
            self.assertIn("EGP 20,000", html)
            # the CSVs are created on first render, ready to fill in
            self.assertTrue(os.path.exists(os.path.join(folder, "applications.csv")))


class ParseYearsTest(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(parse_years("5 - 10 Yrs of Exp"), (5, 10))
        self.assertEqual(parse_years("3+ years"), (3, None))
        self.assertEqual(parse_years("No experience required"), (0, 0))
        self.assertEqual(parse_years(""), (None, None))


if __name__ == "__main__":
    unittest.main()
