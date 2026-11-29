"""gitcat command line interface."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, List, Optional

from . import card, core, hooks, render
from . import __version__
from . import state as state_mod
from . import remote
from .git_utils import GitError, all_commits, latest_commit, repo_root

EPILOG = """常用命令：
  gitcat init        领养一只猫（安装 post-commit 钩子）
  gitcat sync        把仓库已有的提交补喂给它
  gitcat             看看猫现在怎么样
  gitcat card        生成 README 用的 SVG 猫卡

每次 git commit 都是投喂，猫会升级、进化、解锁成就。"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gitcat",
        description="把你的 git 仓库变成一只会升级的猫",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version="gitcat " + __version__)
    sub = parser.add_subparsers(dest="command")

    p_init = sub.add_parser("init", help="领养一只猫")
    p_init.add_argument("--name", help="猫的名字（默认：小喵）")
    p_init.add_argument("--no-hook", action="store_true", help="只创建状态，不安装钩子")
    p_init.add_argument("--force", action="store_true", help="覆盖已有的猫（会重新投喂）")

    p_sync = sub.add_parser("sync", help="把仓库已有提交补喂给猫")
    p_sync.add_argument("--github", metavar="LOGIN", help="顺带喂账号下所有仓库的提交")
    p_sync.add_argument("--since", type=int, default=90, metavar="DAYS", help="--github 回溯天数（默认 90）")
    sub.add_parser("status", help="查看猫的状态")
    sub.add_parser("achievements", help="列出全部成就")
    sub.add_parser("uninstall", help="卸载钩子（保留猫的数据）")

    p_log = sub.add_parser("log", help="最近的投喂记录")
    p_log.add_argument("-n", "--limit", type=int, default=10)

    p_name = sub.add_parser("name", help="给猫改名")
    p_name.add_argument("new_name")

    p_card = sub.add_parser("card", help="生成 SVG 猫卡")
    p_card.add_argument("-o", "--out", default="cat.svg", help="输出路径（默认 cat.svg）")

    p_status = sub.add_parser("json", help="以 JSON 输出状态，方便脚本调用")
    p_status.add_argument("--pretty", action="store_true")

    # hidden command used by the git hook
    hidden = sub.add_parser("hook")
    hidden.add_argument("--verbose", action="store_true")
    return parser


def _require_state(root: str) -> Optional[dict]:
    state = state_mod.load(root)
    if state is None:
        print("这个仓库还没有猫喵。先运行：gitcat init", file=sys.stderr)
    return state


def cmd_init(args) -> int:
    root = repo_root()
    existing = state_mod.load(root)
    if existing is not None and not args.force:
        lvl = core.level_info(int(existing["total_xp"]))
        print(
            "这里已经有一只猫了喵：%s Lv.%d %s"
            % (existing["name"], lvl.level, core.stage_for(lvl.level).name)
        )
        print("想重新领养的话加 --force（现有进度会被覆盖）")
        return 0

    state = state_mod.new_state(args.name or state_mod.DEFAULT_NAME)
    state_mod.save(root, state)
    hook = None if args.no_hook else hooks.install(root)

    print(render.Paint(render._supports_color(sys.stdout)).pink("\n".join(core.STAGES[0].art)))
    print()
    print("领养成功！这只猫叫「%s」喵 (=ↀωↀ=)" % state["name"])
    if hook:
        print("钩子已装好：%s" % hook)
    print()
    print("接下来：")
    print("  gitcat sync   把仓库里已有的提交补喂给它")
    print("  gitcat        看看它现在怎么样")
    print("  git add .gitcat && git commit -m 'chore: adopt a cat'")
    return 0


def cmd_hook(args) -> int:
    try:
        root = repo_root()
        state = state_mod.load(root)
        if state is None:
            return 0
        commit = latest_commit(root)
        if commit is None:
            return 0
        gain = core.record(state, commit)
        if gain is None:
            return 0
        state_mod.save(root, state)
        if not os.environ.get("GITCAT_QUIET"):
            print(render.gain_line(gain, state))
        return 0
    except Exception:
        # A hook must never break a commit.
        if args.verbose:
            raise
        return 0


def cmd_sync(args) -> int:
    root = repo_root()
    state = _require_state(root)
    if state is None:
        return 1
    try:
        commits = all_commits(root)
    except GitError:
        commits = []
    if args.github:
        try:
            commits = commits + remote.commits(
                args.github,
                since_days=args.since,
                token=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"),
            )
        except remote.RemoteError as exc:
            print("远端没喂成功：%s" % exc, file=sys.stderr)
            return 2
        seen = set()
        unique = []
        for commit in sorted(commits, key=lambda item: item.ts):
            if commit.hash in seen:
                continue
            seen.add(commit.hash)
            unique.append(commit)
        commits = unique
    before = int(state["total_xp"])
    fed = 0
    for commit in commits:
        if core.record(state, commit) is not None:
            fed += 1
    state_mod.save(root, state)
    print(
        "同步完成：补喂 %d 次，获得 %d XP（仓库里共 %d 个提交）"
        % (fed, int(state["total_xp"]) - before, len(commits))
    )
    print()
    print("\n".join(render.status_lines(state)))
    return 0


def cmd_status(args) -> int:
    root = repo_root()
    state = _require_state(root)
    if state is None:
        return 1
    print("\n".join(render.status_lines(state)))
    return 0


def cmd_json(args) -> int:
    root = repo_root()
    state = _require_state(root)
    if state is None:
        return 1
    payload = core.summary(state)
    print(json.dumps(payload, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0


def cmd_log(args) -> int:
    root = repo_root()
    state = _require_state(root)
    if state is None:
        return 1
    print("\n".join(render.log_lines(state, args.limit)))
    return 0


def cmd_name(args) -> int:
    root = repo_root()
    state = _require_state(root)
    if state is None:
        return 1
    new_name = args.new_name.strip()
    if not new_name:
        print("名字不能是空的喵", file=sys.stderr)
        return 1
    state["name"] = new_name
    state_mod.save(root, state)
    print("猫改名成功：%s" % new_name)
    return 0


def cmd_card(args) -> int:
    root = repo_root()
    state = _require_state(root)
    if state is None:
        return 1
    svg = card.render_card(state)
    out = args.out
    if not os.path.isabs(out):
        out = os.path.join(root, out)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print("猫卡已生成：%s" % out)
    return 0


def cmd_achievements(args) -> int:
    root = repo_root()
    state = _require_state(root)
    if state is None:
        return 1
    unlocked = set(state.get("achievements", []))
    for ach in core.ACHIEVEMENTS:
        mark = "✓" if ach.id in unlocked else "·"
        line = "  %s %s %s" % (mark, ach.icon, ach.name)
        if ach.id in unlocked:
            line += "   " + ach.desc
        else:
            line += "   （未解锁）"
        print(line)
    print()
    print("已解锁 %d / %d" % (len(unlocked), len(core.ACHIEVEMENTS)))
    return 0


def cmd_uninstall(args) -> int:
    root = repo_root()
    removed = hooks.uninstall(root)
    if removed:
        print("钩子已卸载，猫还在 .gitcat/state.json 里睡觉喵")
    else:
        print("没有找到 gitcat 安装的钩子")
    return 0


COMMANDS = {
    "init": cmd_init,
    "sync": cmd_sync,
    "status": cmd_status,
    "json": cmd_json,
    "log": cmd_log,
    "name": cmd_name,
    "card": cmd_card,
    "achievements": cmd_achievements,
    "uninstall": cmd_uninstall,
    "hook": cmd_hook,
}


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = COMMANDS.get(args.command or "status")
    try:
        return handler(args)
    except GitError as exc:
        print("gitcat: %s" % exc, file=sys.stderr)
        return 2
    except BrokenPipeError:  # pragma: no cover
        return 0
    except KeyboardInterrupt:  # pragma: no cover
        return 130


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
