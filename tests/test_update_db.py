#!/usr/bin/env python3
"""
Smoke test for .claude/hooks/update-db.py.

Runs the script against a fresh fixture DB in a temp dir, feeds it a sample
session report, and asserts schema invariants on the output files.

Usage:
    python3 tests/test_update_db.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / ".claude" / "hooks" / "update-db.py"


def make_fixtures(data_dir: Path):
    (data_dir / "learner-profile.json").write_text(json.dumps({
        "learner": {"name": "Test", "target_language": "Dutch",
                    "current_level": "A1", "target_level": "A2"},
        "profile_created": "2026-04-20",
        "last_updated": "2026-04-23",
        "current_streak_days": 2,
        "total_sessions": 1,
        "total_study_minutes": 10,
        "skills": {
            "vocabulary": {"current_level": 1, "confidence": 60,
                           "last_practiced": "2026-04-23",
                           "total_practice_time": 10}
        },
        "focus_areas": [],
        "achievements": [],
        "preferences": {}
    }))
    (data_dir / "progress-db.json").write_text(json.dumps({
        "metadata": {"last_updated": "2026-04-23", "language": "Dutch",
                     "tracking_started": "2026-04-20"},
        "overall_stats": {"total_sessions": 1, "total_exercises": 4,
                          "total_correct": 3, "total_incorrect": 1,
                          "accuracy_rate": 0.75,
                          "total_study_minutes": 10,
                          "average_session_duration": 10},
        "accuracy_trend": [{"date": "2026-04-23", "accuracy": 0.75,
                            "exercises": 4}],
        "skill_progress": {
            "vocabulary": {"sessions": 1, "accuracy": 0.75,
                           "last_practiced": "2026-04-23",
                           "exercises_completed": 4, "correct_count": 3,
                           "incorrect_count": 1}
        },
        "weekly_summary": []
    }))
    (data_dir / "mistakes-db.json").write_text(json.dumps({
        "metadata": {"last_updated": "2026-04-23",
                     "total_patterns_tracked": 0, "language": "Dutch"},
        "error_patterns": {}
    }))
    (data_dir / "mastery-db.json").write_text(json.dumps({
        "metadata": {"last_updated": "2026-04-23", "language": "Dutch"},
        "skills": {
            "vocabulary": {"mastery_level": 1, "confidence_score": 0.75,
                           "total_practice_time": 10,
                           "last_practiced": "2026-04-23",
                           "practice_count": 4, "avg_accuracy": 0.75}
        },
        "patterns": {}
    }))
    (data_dir / "spaced-repetition.json").write_text(json.dumps({
        "metadata": {"algorithm": "SM-2", "last_updated": "2026-04-23",
                     "total_items_tracked": 1, "language": "Dutch"},
        "review_queue": {"today": [], "tomorrow": ["vocab_dag"],
                         "this_week": [], "later": []},
        "items": {
            "vocab_dag": {
                "id": "vocab_dag", "type": "vocabulary", "content": "dag",
                "answer": "day / hi-bye", "category": "greetings",
                "difficulty": "A1", "created_date": "2026-04-23",
                "due_date": "2026-04-24", "interval_days": 1,
                "repetitions": 1, "easiness_factor": 2.5,
                "consecutive_correct": 1, "consecutive_incorrect": 0,
                "last_reviewed": "2026-04-23", "last_quality": 4,
                "mastery_level": 1, "total_reviews": 1, "priority": "medium"
            }
        }
    }))
    (data_dir / "session-log.json").write_text(json.dumps({
        "metadata": {"language": "Dutch", "learner_name": "Test",
                     "total_sessions": 1},
        "sessions": [{
            "session_id": "session-001", "date": "2026-04-23",
            "duration_minutes": 10,
            "skills_practiced": ["vocabulary"],
            "exercises_completed": 4, "accuracy": 0.75,
            "score_breakdown": {"vocabulary": 0.75},
            "topics_covered": [], "breakthroughs": [],
            "focus_next_session": [], "notes": "",
            "achievements_earned": []
        }],
        "milestones": []
    }))


SESSION_PAYLOAD = {
    "session_id": "session-002",
    "date": "2026-04-24",
    "duration_minutes": 15,
    "command_used": "/fluent-learn",
    "skills_practiced": ["vocabulary"],
    "skill_scores": {
        "vocabulary": {"exercises": 5, "correct": 4, "time_minutes": 15}
    },
    "errors": [{
        "pattern_id": "verb_spreek",
        "category": "grammar",
        "subcategory": "verb_conjugation",
        "your_answer": "Hij spreek",
        "correct_answer": "Hij spreekt",
        "context": "3rd person",
        "severity": "critical",
        "difficulty_score": 0.7
    }],
    "new_vocabulary": [{
        "item_id": "het_huis",
        "item_type": "vocabulary",
        "content": "het huis",
        "answer": "the house",
        "category": "nouns",
        "difficulty": "A1",
        "initial_quality": 4
    }],
    "review_results": [{"item_id": "vocab_dag", "quality": 5}],
    "topics_covered": ["house_vocab"],
    "breakthroughs": ["Got 'het huis' on first try"],
    "focus_next_session": ["de/het drill"],
    "session_notes": "Good session.",
    "milestones": []
}


class UpdateDbSmokeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fluent-test-"))
        (self.tmp / "data").mkdir()
        make_fixtures(self.tmp / "data")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, payload: dict):
        # Pin the data dir: an inherited CLAUDE_PROJECT_DIR (set inside Claude
        # Code) would otherwise point the script at the real learner data.
        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT")}
        env["FLUENT_DATA_DIR"] = str(self.tmp / "data")
        proc = subprocess.run(
            ["python3", str(SCRIPT)],
            input=json.dumps(payload).encode(),
            cwd=str(self.tmp),
            env=env,
            capture_output=True,
        )
        return proc

    def test_happy_path(self):
        proc = self._run(SESSION_PAYLOAD)
        self.assertEqual(proc.returncode, 0,
                         msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}")

        with open(self.tmp / "data" / "session-log.json") as f:
            log = json.load(f)
        latest = log["sessions"][-1]
        self.assertEqual(latest["session_id"], "session-002")
        self.assertIn("skills_practiced", latest)
        self.assertIsInstance(latest["skills_practiced"], list)
        self.assertIn("score_breakdown", latest)
        self.assertIn("topics_covered", latest)
        self.assertIn("breakthroughs", latest)
        self.assertIn("focus_next_session", latest)
        self.assertIn("achievements_earned", latest)
        self.assertEqual(latest["streak_day"], 3)  # was 2, yesterday -> +1

        with open(self.tmp / "data" / "learner-profile.json") as f:
            profile = json.load(f)
        self.assertEqual(profile["current_streak_days"], 3)
        conf = profile["skills"]["vocabulary"]["confidence"]
        self.assertIsInstance(conf, int)
        self.assertGreaterEqual(conf, 0)
        self.assertLessEqual(conf, 100)

        with open(self.tmp / "data" / "spaced-repetition.json") as f:
            sr = json.load(f)
        dag = sr["items"]["vocab_dag"]
        # Schema preserved
        for k in ("consecutive_correct", "consecutive_incorrect",
                  "mastery_level", "total_reviews", "priority",
                  "content", "answer", "category", "difficulty"):
            self.assertIn(k, dag, f"lost field {k} on vocab_dag")
        self.assertEqual(dag["total_reviews"], 2)  # was 1, +1 review
        self.assertEqual(dag["last_quality"], 5)

        # New vocabulary item fully populated
        huis = sr["items"]["het_huis"]
        for k in ("id", "type", "content", "answer", "category",
                  "difficulty", "due_date", "interval_days", "repetitions",
                  "easiness_factor", "consecutive_correct",
                  "consecutive_incorrect", "mastery_level",
                  "total_reviews", "priority"):
            self.assertIn(k, huis, f"new item missing {k}")

        with open(self.tmp / "data" / "mistakes-db.json") as f:
            mistakes = json.load(f)
        self.assertIn("verb_spreek", mistakes["error_patterns"])
        pat = mistakes["error_patterns"]["verb_spreek"]
        self.assertEqual(pat["consecutive_incorrect"], 1)
        self.assertEqual(pat["examples"][-1]["incorrect"], "Hij spreek")
        self.assertEqual(pat["examples"][-1]["correct"], "Hij spreekt")

        # Backup directory exists (nested inside data/ to avoid collisions
        # with other plugins when the global fallback ~/.claude/fluent-data is used).
        backup = self.tmp / "data" / ".backups" / "pre-update-session-002"
        self.assertTrue(backup.exists(), "pre-update backup missing")

    def test_missing_required_field_exits_1(self):
        proc = self._run({"date": "2026-04-24"})  # no session_id
        self.assertEqual(proc.returncode, 1)

    def _seed_pattern(self, pid: str, sr_overrides: dict, mistake_overrides: dict = None):
        """Add an error pattern to both mistakes-db and spaced-repetition."""
        data = self.tmp / "data"
        mistakes = json.loads((data / "mistakes-db.json").read_text())
        mistakes["error_patterns"][pid] = {
            "category": "grammar", "subcategory": "", "description": "",
            "severity": "moderate", "frequency": 3, "mastery_level": 0,
            "difficulty_score": 0.5, "last_seen": "2026-04-20",
            "last_occurred": "2026-04-20", "next_review": "2026-04-21",
            "consecutive_correct": 0, "consecutive_incorrect": 3,
            "examples": [], "notes": "",
            **(mistake_overrides or {}),
        }
        (data / "mistakes-db.json").write_text(json.dumps(mistakes))
        sr = json.loads((data / "spaced-repetition.json").read_text())
        sr["items"][pid] = {
            "id": pid, "type": "error_pattern", "content": "x", "answer": "y",
            "category": "grammar", "difficulty": "", "created_date": "2026-04-20",
            "due_date": "2026-04-24", "interval_days": 6, "repetitions": 2,
            "easiness_factor": 2.5, "consecutive_correct": 1,
            "consecutive_incorrect": 0, "last_reviewed": "2026-04-18",
            "last_quality": 4, "mastery_level": 1, "total_reviews": 2,
            "priority": "high",
            **sr_overrides,
        }
        (data / "spaced-repetition.json").write_text(json.dumps(sr))

    def _load(self, name: str) -> dict:
        return json.loads((self.tmp / "data" / name).read_text())

    def test_correct_review_syncs_pattern_mastery_to_mistakes_db(self):
        self._seed_pattern("word_order_omdat", {})
        payload = dict(SESSION_PAYLOAD)
        payload["errors"] = []
        payload["review_results"] = [{"item_id": "word_order_omdat", "quality": 5}]
        proc = self._run(payload)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        item = self._load("spaced-repetition.json")["items"]["word_order_omdat"]
        pat = self._load("mistakes-db.json")["error_patterns"]["word_order_omdat"]
        self.assertEqual(item["mastery_level"], 2)  # was 1, reps>=2 + q5 -> +1
        self.assertEqual(pat["mastery_level"], item["mastery_level"])
        self.assertEqual(pat["consecutive_correct"], item["consecutive_correct"])
        self.assertEqual(pat["consecutive_incorrect"], 0)
        self.assertEqual(pat["next_review"], item["due_date"])
        self.assertEqual(pat["last_reviewed"], "2026-04-24")
        # A correct review is not an occurrence of the mistake.
        self.assertEqual(pat["frequency"], 3)
        self.assertEqual(pat["last_seen"], "2026-04-20")

    def test_failed_review_with_logged_error_does_not_double_count(self):
        self._seed_pattern("word_order_omdat", {},
                           {"consecutive_correct": 0, "consecutive_incorrect": 0})
        payload = dict(SESSION_PAYLOAD)
        payload["errors"] = [{
            "pattern_id": "word_order_omdat", "category": "grammar",
            "your_answer": "omdat ik ben moe", "correct_answer": "omdat ik moe ben",
        }]
        payload["review_results"] = [{"item_id": "word_order_omdat", "quality": 1}]
        proc = self._run(payload)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        item = self._load("spaced-repetition.json")["items"]["word_order_omdat"]
        pat = self._load("mistakes-db.json")["error_patterns"]["word_order_omdat"]
        self.assertEqual(pat["consecutive_incorrect"], 1)
        self.assertEqual(pat["consecutive_correct"], 0)
        self.assertEqual(pat["frequency"], 4)
        self.assertEqual(pat["next_review"], item["due_date"])

    def test_unreviewed_patterns_backfill_mastery_from_sr(self):
        # Historical drift: SR has mastery 3, mistakes-db still says 0.
        self._seed_pattern("gerund_after_to",
                           {"mastery_level": 3, "due_date": "2026-05-20",
                            "interval_days": 30, "repetitions": 5,
                            "consecutive_correct": 5})
        proc = self._run(SESSION_PAYLOAD)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        pat = self._load("mistakes-db.json")["error_patterns"]["gerund_after_to"]
        self.assertEqual(pat["mastery_level"], 3)
        self.assertEqual(pat["next_review"], "2026-05-20")
        # SR last_reviewed (04-18) predates the last occurrence (04-20), so the
        # mistake is the newer evidence: counters are left alone.
        self.assertEqual(pat["consecutive_incorrect"], 3)

    def test_backfill_counters_when_review_is_newer_than_last_mistake(self):
        self._seed_pattern("gerund_after_to",
                           {"mastery_level": 3, "due_date": "2026-05-20",
                            "repetitions": 5, "consecutive_correct": 5,
                            "last_reviewed": "2026-04-22"},
                           {"last_seen": "2026-04-10",
                            "consecutive_incorrect": 4})
        proc = self._run(SESSION_PAYLOAD)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        pat = self._load("mistakes-db.json")["error_patterns"]["gerund_after_to"]
        self.assertEqual(pat["consecutive_correct"], 5)
        self.assertEqual(pat["consecutive_incorrect"], 0)
        self.assertEqual(pat["last_reviewed"], "2026-04-22")

    def test_same_day_does_not_bump_streak(self):
        # Profile last_updated = 2026-04-23; send a session on 2026-04-23.
        payload = dict(SESSION_PAYLOAD)
        payload["session_id"] = "session-003"
        payload["date"] = "2026-04-23"
        proc = self._run(payload)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        with open(self.tmp / "data" / "learner-profile.json") as f:
            profile = json.load(f)
        self.assertEqual(profile["current_streak_days"], 2)

    def test_same_day_accuracy_trend_merges_sessions(self):
        # Fixture: 2026-04-23 has 3/4 correct. Add 1/4 on the same day -> 4/8.
        payload = dict(SESSION_PAYLOAD)
        payload["session_id"] = "session-003"
        payload["date"] = "2026-04-23"
        payload["skill_scores"] = {
            "vocabulary": {"exercises": 4, "correct": 1, "time_minutes": 10}
        }
        proc = self._run(payload)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        with open(self.tmp / "data" / "progress-db.json") as f:
            progress = json.load(f)
        day = [t for t in progress["accuracy_trend"] if t["date"] == "2026-04-23"]
        self.assertEqual(len(day), 1)
        self.assertEqual(day[0]["exercises"], 8)
        self.assertEqual(day[0]["accuracy"], 0.5)

    def test_weekly_summary_accuracy_weighted_by_exercises(self):
        # Two sessions in the same week: 2/20 then 6/6 -> 8/26, not (0.1 + 1.0) / 2.
        first = dict(SESSION_PAYLOAD)
        first["session_id"] = "session-003"
        first["skill_scores"] = {
            "vocabulary": {"exercises": 20, "correct": 2, "time_minutes": 10}
        }
        second = dict(first)
        second["session_id"] = "session-004"
        second["skill_scores"] = {
            "vocabulary": {"exercises": 6, "correct": 6, "time_minutes": 5}
        }
        for payload in (first, second):
            proc = self._run(payload)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        with open(self.tmp / "data" / "progress-db.json") as f:
            progress = json.load(f)
        week = progress["weekly_summary"][-1]
        self.assertEqual(week["sessions"], 2)
        self.assertEqual(week["exercises"], 26)
        self.assertEqual(week["accuracy"], round(8 / 26, 3))

    # --- Milestones (issue #8) ---

    def _payload_with(self, session_id, milestones, date="2026-04-24"):
        payload = dict(SESSION_PAYLOAD)
        payload["session_id"] = session_id
        payload["date"] = date
        payload["milestones"] = milestones
        return payload

    def _load(self, name):
        with open(self.tmp / "data" / name) as f:
            return json.load(f)

    def test_milestone_string_form(self):
        text = "Reached A2 vocabulary milestone"
        proc = self._run(self._payload_with("session-100", [text]))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        log = self._load("session-log.json")
        m = log["milestones"][-1]
        self.assertEqual(m["milestone"], text)
        self.assertEqual(m["date"], "2026-04-24")
        self.assertEqual(m["session_id"], "session-100")

        profile = self._load("learner-profile.json")
        ach = profile["achievements"][-1]
        self.assertEqual(ach["name"], text)
        self.assertEqual(ach["description"], text)
        self.assertEqual(ach["earned_date"], "2026-04-24")
        self.assertTrue(ach["id"].startswith("session_session-100_"))

    def test_milestone_object_form(self):
        ms = {"milestone": "Wrote first paragraph", "date": "2026-04-24",
              "session_id": "session-101"}
        proc = self._run(self._payload_with("session-101", [ms]))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        log = self._load("session-log.json")
        m = log["milestones"][-1]
        self.assertEqual(m["milestone"], "Wrote first paragraph")  # flat string
        self.assertEqual(m["date"], "2026-04-24")
        self.assertEqual(m["session_id"], "session-101")

        profile = self._load("learner-profile.json")
        self.assertEqual(profile["achievements"][-1]["name"], "Wrote first paragraph")

    def test_milestone_object_preserves_own_date(self):
        ms = {"milestone": "Backdated win", "date": "2026-04-20"}
        proc = self._run(self._payload_with("session-102", [ms], date="2026-04-24"))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        log = self._load("session-log.json")
        self.assertEqual(log["milestones"][-1]["date"], "2026-04-20")
        profile = self._load("learner-profile.json")
        self.assertEqual(profile["achievements"][-1]["earned_date"], "2026-04-20")

    def test_milestone_bad_date_falls_back_to_session_date(self):
        ms = {"milestone": "Typo date", "date": "not-a-date"}
        proc = self._run(self._payload_with("session-103", [ms], date="2026-04-24"))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        log = self._load("session-log.json")
        self.assertEqual(log["milestones"][-1]["date"], "2026-04-24")

    def test_milestone_malformed_exits_1_no_mutation(self):
        bad_cases = [
            {"date": "2026-04-24"},          # missing milestone
            {"milestone": None},
            {"milestone": ""},
            {"milestone": "   "},
            {"milestone": 5},
            42,                              # neither str nor dict
            "",                              # empty string form
        ]
        for n, bad in enumerate(bad_cases):
            with self.subTest(case=bad):
                proc = self._run(self._payload_with(f"session-2{n:02d}", [bad]))
                self.assertEqual(proc.returncode, 1,
                                 msg=f"case={bad!r} stderr={proc.stderr!r}")
                self.assertTrue(proc.stderr, "expected an error message on stderr")
                # No DB mutation: session-log still has its single original session.
                log = self._load("session-log.json")
                self.assertEqual(len(log["sessions"]), 1)
                self.assertEqual(log["milestones"], [])

    def test_milestone_nested_session_id_overridden(self):
        ms = {"milestone": "X", "session_id": "WRONG-999"}
        proc = self._run(self._payload_with("session-104", [ms]))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        log = self._load("session-log.json")
        self.assertEqual(log["milestones"][-1]["session_id"], "session-104")

    def test_milestone_distinct_achievement_ids(self):
        # Two strings sharing the first 30 chars would slugify identically;
        # the index prefix must keep their IDs distinct.
        prefix = "Mastered the perfect tense fo"  # 29 chars
        ms = [prefix + "r regular verbs", prefix + "r irregular verbs"]
        proc = self._run(self._payload_with("session-105", ms))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        profile = self._load("learner-profile.json")
        ids = [a["id"] for a in profile["achievements"][-2:]]
        self.assertEqual(len(set(ids)), 2, msg=f"colliding ids: {ids}")

    def test_milestone_non_latin_distinct_nonempty_ids(self):
        # All-non-Latin text slugifies to empty; fallback + index keep IDs valid.
        ms = ["مرحلة أولى", "مرحلة ثانية"]
        proc = self._run(self._payload_with("session-106", ms))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        profile = self._load("learner-profile.json")
        ids = [a["id"] for a in profile["achievements"][-2:]]
        self.assertEqual(len(set(ids)), 2, msg=f"colliding ids: {ids}")
        for i in ids:
            self.assertFalse(i.endswith("_"), f"bare trailing underscore: {i}")

    def test_milestones_empty_and_omitted_are_noops(self):
        for n, payload in enumerate([
            self._payload_with("session-107", []),
            {k: v for k, v in self._payload_with("session-108", []).items()
             if k != "milestones"},
        ]):
            with self.subTest(n=n):
                before = len(self._load("learner-profile.json").get("achievements", []))
                proc = self._run(payload)
                self.assertEqual(proc.returncode, 0, msg=proc.stderr)
                after = len(self._load("learner-profile.json").get("achievements", []))
                self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
