"""Install / remove the post-commit hook that feeds the cat."""

from __future__ import annotations

import os
import shlex
import shutil
import sys

from .git_utils import git_dir

MARKER = "gitcat post-commit hook"


def hook_path(root: str) -> str:
    directory = git_dir(root)
    if not os.path.isabs(directory):
        directory = os.path.join(root, directory)
    return os.path.join(directory, "hooks", "post-commit")


def _command() -> str:
    exe = shutil.which("gitcat")
    if exe:
        return shlex.quote(exe)
    parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return "PYTHONPATH=%s %s -m gitcat" % (
        shlex.quote(parent),
        shlex.quote(sys.executable),
    )


def install(root: str) -> str:
    path = hook_path(root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            old = fh.read()
        if MARKER not in old:
            backup = path + ".bak"
            os.replace(path, backup)
            print("发现已有的 post-commit 钩子，已备份到 %s" % backup, file=sys.stderr)
    script = (
        "#!/bin/sh\n"
        "# %s - 删除此文件即可停止投喂\n"
        '[ -n "$GITCAT_DISABLE" ] && exit 0\n'
        "%s hook 2>/dev/null || true\n" % (MARKER, _command())
    )
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(script)
    os.chmod(path, 0o755)
    return path


def uninstall(root: str) -> bool:
    path = hook_path(root)
    if not os.path.exists(path):
        return False
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        content = fh.read()
    if MARKER not in content:
        return False
    os.remove(path)
    return True
