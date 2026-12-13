#!/usr/bin/env python3
"""
Tests for multi-device sync (.claude/hooks/data_sync.py) and the guards
read-db.py / update-db.py build on it.

Each test builds a bare "GitHub" remote and two clones standing in for two
devices of the same learner, then replays the situation under test.

Usage:
    python3 tests/test_data_sync.py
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
HOOKS = REPO_ROOT / ".claude" / "hooks"
READ_DB = HOOKS / "read-db.py"
UPDATE_DB = HOOKS / "update-db.py"

sys.path.insert(0, str(HOOKS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_sync import sync_with_remote  # noqa: E402
from test_update_db import SESSION_PAYLOAD, make_fixtures  # noqa: E402


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


def clean_env(data_dir: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT", "FLUENT_NO_SYNC")}
    env["FLUENT_DATA_DIR"] = str(data_dir)
    return env


class TwoDeviceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fluent-sync-test-"))
        self.remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "--quiet", "--bare", "-b", "main", str(self.remote)], check=True)

        seed = self.tmp / "seed"
        subprocess.run(["git", "init", "--quiet", "-b", "main", str(seed)], check=True)
        self._identity(seed)
        (seed / "data").mkdir()
        make_fixtures(seed / "data")
        git(seed, "add", ".")
        git(seed, "commit", "--quiet", "-m", "seed")
        git(seed, "remote", "add", "origin", str(self.remote))
        git(seed, "push", "--quiet", "-u", "origin", "main")

        self.device_a = self._clone("device-a")
        self.device_b = self._clone("device-b")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    @staticmethod
    def _identity(repo: Path):
        git(repo, "config", "user.name", "Test")
        git(repo, "config", "user.email", "test@example.com")
        git(repo, "config", "commit.gpgsign", "false")

    def _clone(self, name: str) -> Path:
        path = self.tmp / name
        subprocess.run(["git", "clone", "--quiet", str(self.remote), str(path)], check=True)
        self._identity(path)
        return path

    def _record_session(self, device: Path, session_id: str) -> subprocess.CompletedProcess:
        payload = dict(SESSION_PAYLOAD, session_id=session_id)
        return subprocess.run(
            ["python3", str(UPDATE_DB)],
            input=json.dumps(payload), text=True, capture_output=True,
            cwd=str(device), env=clean_env(device / "data"),
        )

    def _commit_and_push(self, device: Path, message: str):
        git(device, "add", "data")
        git(device, "commit", "--quiet", "-m", message)
        git(device, "push", "--quiet")

    def _session_ids(self, device: Path) -> list:
        log = json.loads((device / "data" / "session-log.json").read_text())
        return [s["session_id"] for s in log["sessions"]]

    def _push_session_from_a(self, session_id: str = "session-002"):
        proc = self._record_session(self.device_a, session_id)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self._commit_and_push(self.device_a, f"Add {session_id}")


class SyncWithRemoteTest(TwoDeviceTest):
    def test_up_to_date(self):
        self.assertEqual(sync_with_remote(self.device_b / "data").status, "up_to_date")

    def test_behind_and_clean_fast_forwards(self):
        self._push_session_from_a()

        result = sync_with_remote(self.device_b / "data")

        self.assertEqual(result.status, "pulled")
        self.assertEqual(result.pulled_commits, 1)
        self.assertIn("session-002", self._session_ids(self.device_b))

    def test_behind_with_conflicting_local_changes_is_blocked(self):
        self._push_session_from_a()
        (self.device_b / "data" / "session-log.json").write_text("{}")
        head_before = git(self.device_b, "rev-parse", "HEAD")

        result = sync_with_remote(self.device_b / "data")

        self.assertEqual(result.status, "blocked")
        self.assertTrue(result.unsafe_to_write)
        self.assertEqual(git(self.device_b, "rev-parse", "HEAD"), head_before)
        self.assertEqual((self.device_b / "data" / "session-log.json").read_text(), "{}")

    def test_diverged_is_reported_not_merged(self):
        self._push_session_from_a()
        (self.device_b / "notes.txt").write_text("local work")
        git(self.device_b, "add", "notes.txt")
        git(self.device_b, "commit", "--quiet", "-m", "local")
        head_before = git(self.device_b, "rev-parse", "HEAD")

        result = sync_with_remote(self.device_b / "data")

        self.assertEqual(result.status, "diverged")
        self.assertTrue(result.unsafe_to_write)
        self.assertEqual(git(self.device_b, "rev-parse", "HEAD"), head_before)

    def test_ahead_is_safe(self):
        (self.device_b / "notes.txt").write_text("local work")
        git(self.device_b, "add", "notes.txt")
        git(self.device_b, "commit", "--quiet", "-m", "local")

        result = sync_with_remote(self.device_b / "data")

        self.assertEqual(result.status, "ahead")
        self.assertFalse(result.unsafe_to_write)

    def test_unreachable_remote_is_offline_not_fatal(self):
        git(self.device_b, "remote", "set-url", "origin", str(self.tmp / "missing.git"))

        result = sync_with_remote(self.device_b / "data")

        self.assertEqual(result.status, "offline")
        self.assertFalse(result.unsafe_to_write)

    def test_no_upstream_is_skipped(self):
        git(self.device_b, "checkout", "--quiet", "-b", "local-only")
        self.assertEqual(sync_with_remote(self.device_b / "data").status, "skipped")

    def test_not_a_git_repo_is_skipped(self):
        plain = self.tmp / "plain"
        plain.mkdir()
        self.assertEqual(sync_with_remote(plain).status, "skipped")

    def test_disabled_by_env(self):
        self._push_session_from_a()
        os.environ["FLUENT_NO_SYNC"] = "1"
        try:
            result = sync_with_remote(self.device_b / "data")
        finally:
            del os.environ["FLUENT_NO_SYNC"]
        self.assertEqual(result.status, "skipped")
        self.assertNotIn("session-002", self._session_ids(self.device_b))


class ScriptIntegrationTest(TwoDeviceTest):
    def test_read_db_pulls_and_reports_next_session_id(self):
        self._push_session_from_a()

        proc = subprocess.run(
            ["python3", str(READ_DB)], capture_output=True, text=True,
            cwd=str(self.device_b), env=clean_env(self.device_b / "data"),
        )

        self.assertEqual(proc.returncode, 0, proc.stderr)
        computed = json.loads(proc.stdout)["computed"]
        self.assertEqual(computed["sync"]["status"], "pulled")
        self.assertEqual(computed["next_session_id"], "session-003")

    def test_update_db_pulls_before_writing(self):
        self._push_session_from_a()

        proc = self._record_session(self.device_b, "session-003")

        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self._session_ids(self.device_b), ["session-001", "session-002", "session-003"])

    def test_update_db_rejects_session_id_taken_on_other_device(self):
        # Device B planned "session-002" before A's session-002 arrived.
        self._push_session_from_a()

        proc = self._record_session(self.device_b, "session-002")

        self.assertEqual(proc.returncode, 1)
        self.assertIn("session-003", proc.stderr)
        self.assertEqual(self._session_ids(self.device_b), ["session-001", "session-002"])

    def test_update_db_refuses_when_local_session_is_unpushed_and_remote_moved(self):
        # The incident this guards against: both devices record a session the
        # same day and B only finds out when its push is rejected.
        self._push_session_from_a()
        git(self.device_b, "remote", "set-url", "origin", str(self.tmp / "missing.git"))
        self.assertEqual(self._record_session(self.device_b, "session-002").returncode, 0)
        git(self.device_b, "remote", "set-url", "origin", str(self.remote))
        before = (self.device_b / "data" / "session-log.json").read_text()

        proc = self._record_session(self.device_b, "session-003")

        self.assertEqual(proc.returncode, 3)
        self.assertIn("No databases were modified", proc.stderr)
        self.assertEqual((self.device_b / "data" / "session-log.json").read_text(), before)


if __name__ == "__main__":
    unittest.main()
