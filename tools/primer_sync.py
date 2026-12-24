#!/usr/bin/env python3
"""Commit and push the learner's private instance repo.

The instance holds the only copy of a lesson artifact and of the learner model. Leaving it
uncommitted at the end of a lesson puts an unrecoverable loss one crash away, and the
safety of the learner's own data should not depend on anyone remembering to ask. So this
runs automatically at Recap (`SKILL.md` lesson flow, final step) — not on request.

Three properties matter more than the convenience:

**It stages only what the engine owns** — `learner/` and `lessons/`. A blanket `add -A` in
someone's data repo would sweep up whatever else they happen to be editing and commit it
under a lesson's message.

**It never rewrites pushed history and never forces.** The other machine's commits are the
learner's own work, so they are brought in first. A lesson that was carried on in both places
is kept twice for the learner to choose from; any other clash stops and says so. A data repo is
exactly where a clobbering fix is unacceptable.

**It fails loudly and separately from the lesson.** A failed sync must not look like a
successful one, because the whole point is knowing the data is stored. But it also must not
take the lesson down with it, so an unpushed commit is still a *committed* commit.

Python 3.11+, stdlib only, consistent with D-0018.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from datetime import date
from pathlib import Path

# The directories the engine writes. Anything else in the learner's repo is theirs.
OWNED = ("learner", "lessons", "figures")

# A browser lesson's record, inside its folder (primer_lesson.py).
RECORD = "/notes/lesson.jsonl"

# Files that only ever grow. Lines added on two machines both belong, in either order.
UNION = "learner/log.md merge=union\nlearner/calibration-log.md merge=union\n"

# Long enough for a slow connection, short enough that a lesson never hangs on a password prompt.
NETWORK_SECONDS = 60


class SyncError(Exception):
    """A sync problem worth telling the learner about."""


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=NETWORK_SECONDS,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        raise SyncError(f"your lessons are safe locally, but `git {args[0]}` did not finish "
                        f"within {NETWORK_SECONDS} seconds") from None
    if check and proc.returncode != 0:
        raise SyncError(f"git {' '.join(args)} failed: "
                        f"{(proc.stderr or proc.stdout).strip()}")
    return proc


def is_repo(repo: Path) -> bool:
    return git(repo, "rev-parse", "--git-dir", check=False).returncode == 0


def has_remote(repo: Path) -> bool:
    return bool(git(repo, "remote", check=False).stdout.strip())


def pending(repo: Path) -> list[str]:
    """Paths with changes under the directories the engine owns."""
    out = git(repo, "status", "--porcelain", "--untracked-files=all", "--", *OWNED).stdout
    return [line[3:].strip() for line in out.splitlines() if line.strip()]


def default_message(repo: Path, changed: list[str]) -> str:
    """A message that says what moved, since this commit is written by a machine.

    Lesson artifacts are the headline; state files are the routine part. Naming the lesson
    makes `git log` in the instance readable as a learning history rather than a wall of
    identical "sync" commits.
    """
    lessons = sorted({Path(p).stem for p in changed
                      if p.startswith("lessons/") and p.endswith(".md")
                      and not p.endswith(".STATE.md") and "README" not in p and "/notes/" not in p}
                     | {m[1] for p in changed if (m := re.match(r"lessons/[^/]+/([^/]+)/", p))})
    stamp = date.today().isoformat()
    if not lessons:
        return f"state: update learner model ({stamp})"
    if len(lessons) == 1:
        return f"lesson: {lessons[0]} + state"
    return f"lessons: {', '.join(lessons)} + state"


def lesson_folder(path: str) -> str | None:
    """The browser-lesson folder a repo path belongs to, if it is that lesson's record."""
    return path.removesuffix(RECORD) if path.startswith("lessons/") and path.endswith(RECORD) else None


def _blob(repo: Path, rev: str, path: str) -> bytes:
    """A file's exact bytes at a revision (pictures live beside the text)."""
    proc = subprocess.run(["git", "-C", str(repo), "cat-file", "blob", f"{rev}:{path}"], capture_output=True)
    if proc.returncode:
        raise SyncError(f"could not read {path} at {rev}")
    return proc.stdout


def _names(repo: Path, command: str, *args: str) -> list[str]:
    return [n for n in git(repo, command, "-z", *args).stdout.split("\0") if n]


def _machine(record: bytes) -> str:
    """Which machine last had a lesson open, from its record."""
    for line in reversed(record.splitlines()):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "session" and event.get("machine"):
            return re.sub(r"[^A-Za-z0-9-]+", "-", event["machine"]).strip("-").lower() or "other"
    return "other"


def _replace_folder(repo: Path, folder: str, rev: str, into: str) -> None:
    """Make `into` hold exactly what `folder` held at `rev`, in the work tree and the index."""
    git(repo, "rm", "-rqf", "--ignore-unmatch", "--", into)
    shutil.rmtree(repo / into, ignore_errors=True)
    for name in _names(repo, "ls-tree", "-r", "--name-only", rev, "--", folder + "/"):
        out = repo / into / name.removeprefix(folder + "/")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(_blob(repo, rev, name))
    git(repo, "add", "--", into)


def integrate(repo: Path, upstream: str) -> list[str]:
    """Bring the other machine's commits in.

    A lesson carried on in two places is the one thing git must not settle by itself: joining
    the two records line by line would produce a conversation nobody had. When one is simply
    further along, it wins. When they went separate ways both are kept, ours where it was and
    theirs beside it, and the learner chooses.
    """
    base = git(repo, "merge-base", "HEAD", upstream).stdout.strip()
    ours = set(_names(repo, "diff", "--name-only", base, "HEAD"))
    theirs = set(_names(repo, "diff", "--name-only", base, upstream))
    settled: dict[str, str] = {}
    for path in sorted(ours & theirs):
        folder = lesson_folder(path)
        if folder and (a := _blob(repo, "HEAD", path)) != (b := _blob(repo, upstream, path)):
            settled[folder] = "theirs" if b.startswith(a) else "ours" if a.startswith(b) else "both"

    with tempfile.NamedTemporaryFile("w", suffix=".gitattributes") as rules:
        rules.write(UNION)
        rules.flush()
        config = ("-c", f"core.attributesFile={rules.name}")
        if not settled:
            if git(repo, *config, "rebase", "--autostash", "-q", upstream, check=False).returncode:
                git(repo, "rebase", "--abort", check=False)
                raise SyncError("the other machine changed the same learner file. Everything here is safe "
                                "locally. Resolve by hand: nothing will force-push over the other "
                                "machine's work")
            return ["rebased onto the other machine's work"]

        git(repo, *config, "merge", "--autostash", "--no-ff", "--no-commit", "-q", upstream, check=False)
        lines = ["merged the other machine's work"]
        try:
            for folder, keep in settled.items():
                _replace_folder(repo, folder, upstream if keep == "theirs" else "HEAD", folder)
                if keep == "both":
                    name = f"{folder}--from-{_machine(_blob(repo, upstream, folder + RECORD))}"
                    aside, n = name, 2
                    while (repo / aside).exists():
                        aside, n = f"{name}-{n}", n + 1
                    _replace_folder(repo, folder, upstream, aside)
                    lines.append(f"BOTH KEPT: {Path(folder).name} was carried on in two places. "
                                 f"The other one is {Path(aside).name}")
            left = _names(repo, "diff", "--name-only", "--diff-filter=U")
            if left:
                raise SyncError(f"the other machine changed {', '.join(left)} too. Everything here is "
                                f"safe locally. Resolve by hand")
            git(repo, "commit", "-q", "--no-edit", "-m", "Bring in the other machine's lessons")
        except SyncError:
            git(repo, "merge", "--abort", check=False)
            raise
    return lines


@contextlib.contextmanager
def one_at_a_time(repo: Path) -> Iterator[None]:
    """The lesson page syncs in the background while the session syncs at Recap."""
    folder = Path(git(repo, "rev-parse", "--absolute-git-dir").stdout.strip())
    with open(folder / "primer-sync.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _count(repo: Path, span: str) -> int:
    return int(git(repo, "rev-list", "--count", span).stdout)


def sync(repo: Path, message: str | None = None, push: bool = True,
         hold: contextlib.AbstractContextManager | None = None) -> list[str]:
    """Commit what the engine owns, bring in the other machine's work, and push.

    `hold` is taken around the parts that read or replace files, never around the network, so
    an open lesson can keep its record still without freezing while GitHub answers.
    """
    if not is_repo(repo):
        return [f"not a git repo: {repo} — lessons are on disk but not version-controlled"]
    hold = hold or contextlib.nullcontext()
    with one_at_a_time(repo):
        lines = []
        with hold:
            changed = pending(repo)
            if changed:
                git(repo, "add", "--", *[d for d in OWNED if (repo / d).exists()])
                # Re-check: `add` may have staged nothing if everything was already ignored.
                staged = [d for d in OWNED if _names(repo, "diff", "--cached", "--name-only", "--", d)]
                if staged:   # by name, so whatever else the learner has staged stays theirs
                    git(repo, "commit", "-q", "-m", message or default_message(repo, changed), "--", *staged)
                    head = git(repo, "rev-parse", "--short", "HEAD").stdout.strip()
                    lines.append(f"committed {head}: {len(changed)} path(s)")
        nothing = ["nothing to sync — instance is already committed"]
        if not push:
            return lines + ["push skipped (--no-push)"] if lines else nothing
        if not has_remote(repo):
            return lines + ["no remote configured — commit is local only"] if lines else nothing

        branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        upstream = f"origin/{branch}"
        for _ in range(3):   # someone may push between our fetch and our push
            fetched = git(repo, "fetch", "-q", "origin", check=False)
            if fetched.returncode:
                raise SyncError(f"your lessons are safe locally, but GitHub could not be reached: "
                                f"{(fetched.stderr or fetched.stdout).strip()}")
            known = git(repo, "rev-parse", "-q", "--verify", upstream, check=False).returncode == 0
            if known and _count(repo, f"HEAD..{upstream}"):
                with hold:
                    lines += integrate(repo, upstream)
            if known and not _count(repo, f"{upstream}..HEAD"):
                return lines or nothing
            pushed = git(repo, "push", "-q", "origin", branch, check=False)
            if pushed.returncode == 0:
                return lines + [f"pushed to {upstream}"]
        raise SyncError(f"your lessons are safe locally, but the push was refused: "
                        f"{(pushed.stderr or pushed.stdout).strip()}")


def resolve_data_dir(arg: str | None) -> Path:
    if arg:
        return Path(arg).expanduser()
    cfg = Path.home() / ".config" / "primer" / "config"
    if cfg.exists():
        for line in cfg.read_text().splitlines():
            if line.startswith("DATA_DIR="):
                return Path(line.split("=", 1)[1].strip()).expanduser()
    raise SyncError("no --data-dir given and no DATA_DIR in ~/.config/primer/config")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Commit and push the private primer instance (runs at Recap).")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--message", default=None, help="override the generated commit message")
    p.add_argument("--no-push", action="store_true", help="commit only")
    args = p.parse_args(argv)
    try:
        for line in sync(resolve_data_dir(args.data_dir), args.message, not args.no_push):
            print(line)
    except SyncError as exc:
        # Non-zero so a caller notices, and phrased so the learner knows what is and is not
        # stored — a silent failure here is the one outcome the command exists to prevent.
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
