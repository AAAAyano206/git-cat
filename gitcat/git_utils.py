"""Thin wrappers around the git commands gitcat needs."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import List, Optional

RECORD_SEP = "\x1e"
FIELD_SEP = "\x1f"


class GitError(RuntimeError):
    """Raised when a git command fails."""


@dataclass(frozen=True)
class Commit:
    hash: str
    ts: int
    msg: str
    insertions: int
    deletions: int
    files: int


def run(args: List[str], cwd: Optional[str] = None) -> str:
    try:
        proc = subprocess.run(
            ["git"] + args,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except FileNotFoundError as exc:  # pragma: no cover - exotic environments
        raise GitError("找不到 git，请先安装 git") from exc
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace").strip()
        raise GitError(detail or "git %s 执行失败" % " ".join(args))
    return proc.stdout.decode("utf-8", "replace")


def repo_root(cwd: Optional[str] = None) -> str:
    try:
        return run(["rev-parse", "--show-toplevel"], cwd=cwd).strip()
    except GitError as exc:
        raise GitError("当前目录不在 git 仓库里喵：%s" % exc) from exc


def git_dir(cwd: Optional[str] = None) -> str:
    return run(["rev-parse", "--git-dir"], cwd=cwd).strip()


def _parse_log(output: str) -> List[Commit]:
    commits: List[Commit] = []
    for record in output.split(RECORD_SEP):
        record = record.strip("\n")
        if not record:
            continue
        lines = record.split("\n")
        try:
            hash_, ts, msg = lines[0].split(FIELD_SEP, 2)
        except ValueError:
            continue
        insertions = deletions = files = 0
        for line in lines[1:]:
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            adds, dels, _path = parts
            files += 1
            if adds.isdigit() and dels.isdigit():
                insertions += int(adds)
                deletions += int(dels)
        commits.append(
            Commit(
                hash=hash_,
                ts=int(ts),
                msg=msg,
                insertions=insertions,
                deletions=deletions,
                files=files,
            )
        )
    return commits


LOG_FORMAT = "--format=" + RECORD_SEP + "%H" + FIELD_SEP + "%ct" + FIELD_SEP + "%s"


def all_commits(cwd: Optional[str] = None, limit: int = 5000) -> List[Commit]:
    """Return commits oldest-first (git log is newest-first)."""
    out = run(
        ["log", "--numstat", "--no-merges", "-n", str(limit), LOG_FORMAT],
        cwd=cwd,
    )
    return list(reversed(_parse_log(out)))


def latest_commit(cwd: Optional[str] = None) -> Optional[Commit]:
    out = run(["log", "-1", "--numstat", "--no-merges", LOG_FORMAT], cwd=cwd)
    commits = _parse_log(out)
    return commits[0] if commits else None
