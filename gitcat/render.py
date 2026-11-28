"""Terminal rendering. Plain text when piped, ANSI when on a tty."""

from __future__ import annotations

import datetime as dt
import os
import sys
from typing import Any, List, Optional

from . import core

RESET = "\033[0m"


def _supports_color(stream) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return bool(getattr(stream, "isatty", lambda: False)())


class Paint:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        if not self.enabled:
            return text
        return "\033[%sm%s%s" % (code, text, RESET)

    def bold(self, text: str) -> str:
        return self._wrap("1", text)

    def dim(self, text: str) -> str:
        return self._wrap("38;5;245", text)

    def pink(self, text: str) -> str:
        return self._wrap("38;5;218", text)

    def cyan(self, text: str) -> str:
        return self._wrap("36", text)

    def yellow(self, text: str) -> str:
        return self._wrap("33", text)

    def green(self, text: str) -> str:
        return self._wrap("32", text)


def human_int(value: int) -> str:
    if value >= 1_000_000:
        return "%.1fm" % (value / 1_000_000)
    if value >= 1000:
        return "%.1fk" % (value / 1000)
    return str(value)


def bar(progress: float, width: int = 20) -> str:
    filled = max(0, min(width, int(round(progress * width))))
    return "█" * filled + "░" * (width - filled)


def relative_time(ts: int, now: Optional[dt.datetime] = None) -> str:
    now = now or dt.datetime.now()
    delta = now - dt.datetime.fromtimestamp(ts)
    seconds = int(delta.total_seconds())
    if seconds < 60:
        return "刚刚"
    if seconds < 3600:
        return "%d 分钟前" % (seconds // 60)
    if seconds < 86400:
        return "%d 小时前" % (seconds // 3600)
    return "%d 天前" % (seconds // 86400)


def status_lines(state: dict, paint: Optional[Paint] = None) -> List[str]:
    p = paint or Paint(_supports_color(sys.stdout))
    lvl = core.level_info(int(state["total_xp"]))
    stage = core.stage_for(lvl.level)
    days = core.days_since_feed(state)

    lines: List[str] = []
    width = max(len(line) for line in stage.art)
    for art_line in stage.art:
        lines.append(p.pink("  " + art_line.center(width)))
    lines.append("")

    header = "%s  %s  %s" % (
        p.bold(p.pink(state.get("name", "小喵"))),
        p.yellow("Lv.%d" % lvl.level),
        p.pink(stage.name),
    )
    lines.append(header)

    filled = bar(lvl.progress)
    lines.append(
        "  %s  %s" % (p.cyan(filled), p.dim("%d / %d XP" % (lvl.into, lvl.need)))
    )
    lines.append(
        "  %s  %s  %s"
        % (
            p.dim("喂过 %d 次" % state["commits"]),
            p.yellow("连续 %d 天" % state["current_streak"]),
            p.dim("最长 %d 天" % state["best_streak"]),
        )
    )
    lines.append(
        "  %s  %s"
        % (
            p.dim("累计 %s 行" % human_int(int(state["insertions"]) + int(state["deletions"]))),
            p.dim("心情：%s" % core.mood_for(days)),
        )
    )

    nxt = core.next_stage(lvl.level)
    if nxt:
        lines.append(p.dim("  下一次进化：Lv.%d %s" % (nxt.min_level, nxt.name)))
    else:
        lines.append(p.dim("  已经是猫神了，无可取代"))

    achieved = state.get("achievements", [])
    if achieved:
        names = [core.ACHIEVEMENT_BY_ID[i].icon + " " + core.ACHIEVEMENT_BY_ID[i].name for i in achieved if i in core.ACHIEVEMENT_BY_ID]
        lines.append("")
        lines.append("  " + p.dim(" · ".join(names)))
    return lines


def gain_line(gain: core.Gain, state: dict, paint: Optional[Paint] = None) -> str:
    p = paint or Paint(_supports_color(sys.stdout))
    lvl = core.level_info(int(state["total_xp"]))
    text = "%s +%d XP" % (p.pink("(=ↀωↀ=)"), gain.xp)
    text += "  " + p.dim("→ Lv.%d %s" % (lvl.level, core.stage_for(lvl.level).name))
    if gain.new_stage:
        text += "  " + p.yellow("进化成 %s！" % gain.new_stage.name)
    for ach in gain.achievements:
        text += "  " + p.green("+" + ach.icon + ach.name)
    return text


def log_lines(state: dict, limit: int, paint: Optional[Paint] = None) -> List[str]:
    p = paint or Paint(_supports_color(sys.stdout))
    history = state.get("history", [])[:limit]
    if not history:
        return [p.dim("还没有投喂记录，先提交一次吧喵")]
    out: List[str] = []
    for item in history:
        msg = item["msg"]
        if len(msg) > 42:
            msg = msg[:41] + "…"
        out.append(
            "  %s %s %s  %s"
            % (
                p.dim(item["hash"][:7]),
                p.dim(item["day"]),
                p.yellow("+%d" % item["xp"]),
                msg,
            )
        )
    return out
