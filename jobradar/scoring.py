"""Turning listings into a ranked, honest shortlist.

Three questions, in order:

1. Is it somewhere he can actually get to (Suez governorate, or remote)?
2. Does the title say the kind of work he wants (IT first, then data, then the
   adjacent things he would take)?
3. Would the employer even look at you (seniority, years of experience)?

Everything is kept in the database either way. A role that fails these gates is
marked "not a fit" with the reason, so the page can show why rather than just
hiding it, and the rules can be tuned in config.json without touching code.
"""


class Scorer:
    def __init__(self, config):
        self.locations = [value.lower() for value in config.get("locations", [])]
        self.region_label = (config.get("region") or {}).get("label", "your area")
        self.allow_remote = bool(config.get("allow_remote", True))
        self.max_years = config.get("max_years_experience")
        self.not_a_fit_titles = [value.lower() for value in config.get("not_a_fit_titles", [])]
        self.tiers = config.get("tiers", [])

    # -- gates -----------------------------------------------------------
    def in_area(self, job):
        haystack = " ".join([job.location, " ".join(job.tags)]).lower()
        if any(place in haystack for place in self.locations):
            return True
        if self.allow_remote and ("remote" in haystack or "عن بعد" in haystack
                                  or "work from home" in haystack):
            return True
        return False

    def seniority_problem(self, title):
        lowered = title.lower()
        for phrase in self.not_a_fit_titles:
            if phrase in lowered:
                return phrase
        return None

    # -- the scoring call ------------------------------------------------
    def score(self, job):
        """Return the job as a storage dict with tier, score and verdict."""
        row = {
            "key": job.key(),
            "source": job.source,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "url": job.url,
            "posted": job.posted,
            "years_min": job.years_min,
            "tier": "other",
            "tier_label": "Outside the target roles",
            "score": 0,
            "is_fit": False,
            "reason": "",
        }

        tier = self._match_tier(job.title)
        if tier is not None:
            row["tier"] = tier["id"]
            row["tier_label"] = tier["label"]
            row["score"] = int(tier.get("score", 0))

        if not self.in_area(job):
            row["reason"] = "outside %s and not remote" % self.region_label
            return row

        senior = self.seniority_problem(job.title)
        if senior:
            row["reason"] = 'title reads as senior or management ("%s")' % senior
            return row

        if tier is None:
            row["reason"] = "not IT, data or an adjacent role"
            return row

        if (self.max_years is not None and job.years_min is not None
                and job.years_min > self.max_years):
            row["reason"] = "asks for %d+ years of experience" % job.years_min
            return row

        row["is_fit"] = True
        row["reason"] = "matches the %s tier" % tier["label"]
        return row

    def _match_tier(self, title):
        lowered = title.lower()
        for tier in self.tiers:
            for keyword in tier.get("keywords", []):
                if keyword.lower() in lowered:
                    return tier
        return None

    def score_all(self, jobs):
        return [self.score(job) for job in jobs]

    def rescore_stored(self, conn):
        """Apply the current rules to every stored job.

        Without this, editing config.json would only affect roles seen after the
        edit. Re-scoring the whole table on each run makes a rules change take
        effect immediately, which is what the README promises.
        """
        from .sources.base import Job

        rows = conn.execute(
            "SELECT key, source, title, company, location, url, posted, years_min FROM jobs"
        ).fetchall()
        updates = []
        for row in rows:
            job = Job(source=row["source"], title=row["title"], company=row["company"] or "",
                      location=row["location"] or "", url=row["url"] or "",
                      posted=row["posted"] or "", years_min=row["years_min"])
            scored = self.score(job)
            updates.append((scored["tier"], scored["tier_label"], scored["score"],
                            int(scored["is_fit"]), scored["reason"], row["key"]))
        conn.executemany(
            "UPDATE jobs SET tier = ?, tier_label = ?, score = ?, is_fit = ?, reason = ? WHERE key = ?",
            updates,
        )
        conn.commit()
        return len(updates)
