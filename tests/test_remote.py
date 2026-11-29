import datetime as dt

import pytest

from gitcat import remote
from gitcat.git_utils import Commit


def test_commits_collects_across_repos(monkeypatch):
    def fake_get(url, token):
        if url.endswith("/repos?per_page=100&sort=pushed"):
            return [{"name": "alpha"}, {"name": "beta"}]
        if "/repos/AAAAyano206/alpha/commits" in url:
            return [
                {
                    "sha": "a" * 40,
                    "commit": {
                        "author": {"date": "2026-11-28T10:00:00Z"},
                        "message": "feat: 第一个功能\n\n正文",
                    },
                }
            ]
        if "/repos/AAAAyano206/beta/commits" in url:
            return [
                {
                    "sha": "b" * 40,
                    "commit": {
                        "author": {"date": "2026-11-29T10:00:00Z"},
                        "message": "fix: 修一下",
                    },
                },
                {  # 与 alpha 重复的 sha 只算一次
                    "sha": "a" * 40,
                    "commit": {
                        "author": {"date": "2026-11-28T10:00:00Z"},
                        "message": "feat: 第一个功能",
                    },
                },
            ]
        raise AssertionError("unexpected url: " + url)

    monkeypatch.setattr(remote, "_get", fake_get)
    items = remote.commits("AAAAyano206", since_days=7)
    assert [item.hash for item in items] == ["a" * 40, "b" * 40]
    assert items[0].msg == "feat: 第一个功能"
    assert items[1].msg == "fix: 修一下"
    assert all(isinstance(item, Commit) for item in items)


def test_commits_skips_unreachable_repo(monkeypatch):
    def fake_get(url, token):
        if url.endswith("/repos?per_page=100&sort=pushed"):
            return [{"name": "alpha"}, {"name": "broken"}]
        if "/repos/AAAAyano206/broken/commits" in url:
            raise remote.RemoteError("boom")
        return [
            {
                "sha": "c" * 40,
                "commit": {
                    "author": {"date": "2026-11-28T10:00:00Z"},
                    "message": "docs: 说明",
                },
            }
        ]

    monkeypatch.setattr(remote, "_get", fake_get)
    assert [item.hash for item in remote.commits("AAAAyano206")] == ["c" * 40]


def test_sync_with_github_feeds_remote(monkeypatch, tmp_path, capsys):
    import subprocess

    from gitcat import cli

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    monkeypatch.chdir(repo)
    assert cli.main(["init", "--no-hook"]) == 0

    now = int(dt.datetime(2026, 11, 29, 12, 0, tzinfo=dt.timezone.utc).timestamp())
    monkeypatch.setattr(
        "gitcat.remote.commits",
        lambda login, since_days=90, token=None, max_repos=100: [
            Commit(hash="d" * 40, ts=now, msg="feat: 来自别的仓库", insertions=0, deletions=0, files=0)
        ],
    )
    assert cli.main(["sync", "--github", "AAAAyano206"]) == 0
    state = __import__("json").loads((repo / ".gitcat" / "state.json").read_text(encoding="utf-8"))
    assert state["commits"] == 1
    assert "d" * 40 in state["seen"]
