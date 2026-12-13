"""
Fluent data sync - keep the learner data in step with the git remote.

When the data directory lives in a git clone that tracks an upstream branch
(the usual setup when one learner practices on several devices), a session
started on device B must build on the sessions device A already pushed.
Otherwise both devices hand out the same session id and write diverging
copies of all six databases, which git cannot merge meaningfully.

sync_with_remote() fetches the upstream and fast-forwards when that is safe.
It never merges, rebases, stashes or discards anything: when the histories
diverged, or local uncommitted changes collide with incoming ones, it only
reports the state so the caller can stop before making things worse.

Every git call is best-effort with a timeout, so an offline device or a
missing remote degrades to a warning instead of breaking a session.

Set FLUENT_NO_SYNC=1 to skip syncing entirely.
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

# Statuses after which writing new session data is unsafe: the local copy is
# missing sessions that exist on the remote.
UNSAFE_STATUSES = frozenset({"blocked", "diverged"})

FETCH_TIMEOUT_SECONDS = 8
LOCAL_TIMEOUT_SECONDS = 5


@dataclass(frozen=True)
class SyncResult:
    status: str  # skipped | offline | up_to_date | ahead | pulled | blocked | diverged
    message: str
    pulled_commits: int = 0

    @property
    def unsafe_to_write(self) -> bool:
        return self.status in UNSAFE_STATUSES

    def as_dict(self) -> dict:
        return {
            "status": self.status,
            "message": self.message,
            "pulled_commits": self.pulled_commits,
        }


def _git_env() -> dict:
    env = dict(os.environ)
    # Never hang waiting for a password or a host-key prompt inside a hook.
    env["GIT_TERMINAL_PROMPT"] = "0"
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes -o ConnectTimeout=5")
    return env


def _git(repo: Path, *args: str, timeout: float = LOCAL_TIMEOUT_SECONDS) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        env=_git_env(),
    )


def _repo_root(path: Path) -> Path | None:
    try:
        proc = _git(path, "rev-parse", "--show-toplevel")
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return Path(proc.stdout.strip())


def sync_with_remote(path: Path) -> SyncResult:
    """Fetch the upstream of the repo containing `path` and fast-forward if safe."""
    if os.environ.get("FLUENT_NO_SYNC"):
        return SyncResult("skipped", "sync disabled by FLUENT_NO_SYNC")

    if not path.exists():
        return SyncResult("skipped", f"{path} does not exist")

    repo = _repo_root(path)
    if repo is None:
        return SyncResult("skipped", "data directory is not in a git repository")

    try:
        upstream = _git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
    except (OSError, subprocess.TimeoutExpired):
        return SyncResult("skipped", "could not inspect the git branch")
    if upstream.returncode != 0:
        return SyncResult("skipped", "current branch has no upstream to sync with")
    upstream_name = upstream.stdout.strip()

    try:
        fetch = _git(repo, "fetch", "--quiet", timeout=FETCH_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return SyncResult("offline", f"fetching {upstream_name} timed out; using local data")
    except OSError as e:
        return SyncResult("offline", f"could not run git fetch ({e}); using local data")
    if fetch.returncode != 0:
        detail = (fetch.stderr.strip().splitlines() or ["unknown error"])[-1]
        return SyncResult("offline", f"could not fetch {upstream_name} ({detail}); using local data")

    try:
        counts = _git(repo, "rev-list", "--left-right", "--count", "HEAD...@{upstream}")
    except (OSError, subprocess.TimeoutExpired):
        return SyncResult("offline", "could not compare with the remote; using local data")
    if counts.returncode != 0:
        return SyncResult("offline", "could not compare with the remote; using local data")
    ahead, behind = (int(n) for n in counts.stdout.split())

    if behind == 0 and ahead == 0:
        return SyncResult("up_to_date", f"up to date with {upstream_name}")
    if behind == 0:
        return SyncResult(
            "ahead",
            f"{ahead} local commit(s) not pushed to {upstream_name} yet; push them so other devices see them",
        )
    if ahead > 0:
        return SyncResult(
            "diverged",
            f"local branch and {upstream_name} have diverged ({ahead} local, {behind} remote commit(s)); "
            "another device recorded sessions this one does not have. Reconcile before recording a new session.",
        )

    try:
        merge = _git(repo, "merge", "--ff-only", "--quiet", "@{upstream}")
    except (OSError, subprocess.TimeoutExpired):
        return SyncResult("blocked", f"could not fast-forward to {upstream_name}; using local data")
    if merge.returncode != 0:
        return SyncResult(
            "blocked",
            f"{behind} new commit(s) on {upstream_name} could not be pulled because uncommitted local changes "
            "touch the same files; another device recorded sessions this one does not have. "
            "Commit or reconcile the local session first.",
        )
    return SyncResult("pulled", f"pulled {behind} new commit(s) from {upstream_name}", pulled_commits=behind)
