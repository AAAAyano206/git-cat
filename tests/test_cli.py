import json
import shutil
import subprocess

import pytest

from gitcat import cli

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="需要 git")


def git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=test", "-c", "user.email=test@example.com"] + list(args),
        cwd=repo,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def test_end_to_end(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    monkeypatch.chdir(repo)

    assert cli.main(["init", "--name", "团子", "--no-hook"]) == 0
    assert (repo / ".gitcat" / "state.json").exists()

    (repo / "hello.txt").write_text("hi\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "feat: first commit")

    assert cli.main(["hook"]) == 0
    state = json.loads((repo / ".gitcat" / "state.json").read_text(encoding="utf-8"))
    assert state["commits"] == 1
    assert state["total_xp"] > 0

    # running the hook again must not double-feed the same commit
    assert cli.main(["hook"]) == 0
    state = json.loads((repo / ".gitcat" / "state.json").read_text(encoding="utf-8"))
    assert state["commits"] == 1

    assert cli.main(["card", "-o", "cat.svg"]) == 0
    assert (repo / "cat.svg").read_text(encoding="utf-8").startswith("<svg")

    assert cli.main(["json"]) == 0
    payload = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert payload["name"] == "团子"
    assert payload["commits"] == 1


def test_sync_imports_history(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo2"
    repo.mkdir()
    git(repo, "init", "-q")
    monkeypatch.chdir(repo)

    for index in range(3):
        (repo / ("f%d.txt" % index)).write_text("x\n" * 10, encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "feat: %d" % index)

    assert cli.main(["init", "--no-hook"]) == 0
    assert cli.main(["sync"]) == 0
    state = json.loads((repo / ".gitcat" / "state.json").read_text(encoding="utf-8"))
    assert state["commits"] == 3
    assert state["current_streak"] == 1
    # seen dedupe keeps sync idempotent
    assert cli.main(["sync"]) == 0
    state = json.loads((repo / ".gitcat" / "state.json").read_text(encoding="utf-8"))
    assert state["commits"] == 3


def test_hook_install_and_uninstall(tmp_path, monkeypatch):
    repo = tmp_path / "repo3"
    repo.mkdir()
    git(repo, "init", "-q")
    monkeypatch.chdir(repo)

    assert cli.main(["init", "--name", "钩子猫"]) == 0
    hook = repo / ".git" / "hooks" / "post-commit"
    assert hook.exists()
    assert "gitcat" in hook.read_text(encoding="utf-8")

    assert cli.main(["uninstall"]) == 0
    assert not hook.exists()


def test_existing_hook_is_backed_up(tmp_path, monkeypatch):
    repo = tmp_path / "repo4"
    repo.mkdir()
    git(repo, "init", "-q")
    hooks_dir = repo / ".git" / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    (hooks_dir / "post-commit").write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
    monkeypatch.chdir(repo)

    assert cli.main(["init", "--name", "备份猫"]) == 0
    assert (hooks_dir / "post-commit.bak").exists()
    assert "gitcat" in (hooks_dir / "post-commit").read_text(encoding="utf-8")
