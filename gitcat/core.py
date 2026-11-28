"""Game rules: XP, levels, evolution stages and achievements."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .git_utils import Commit

LEVEL_BASE = 50
LEVEL_STEP = 40
MAX_LEVEL = 99
MAX_XP_PER_COMMIT = 75
HISTORY_LIMIT = 300
SEEN_LIMIT = 5000


@dataclass
class Level:
    level: int
    into: int
    need: int
    start: int

    @property
    def progress(self) -> float:
        return 0.0 if self.need <= 0 else min(1.0, self.into / self.need)


def level_info(total_xp: int) -> Level:
    level = 1
    start = 0
    need = LEVEL_BASE
    while total_xp >= start + need and level < MAX_LEVEL:
        start += need
        level += 1
        need += LEVEL_STEP
    return Level(level=level, into=total_xp - start, need=need, start=start)


@dataclass(frozen=True)
class Stage:
    name: str
    min_level: int
    art: Tuple[str, ...]


STAGES: Tuple[Stage, ...] = (
    Stage(
        "幼猫",
        1,
        (
            "   /\\_/\\",
            "  ( o.o )",
            "   > ^ <",
        ),
    ),
    Stage(
        "小猫",
        3,
        (
            "   /\\_/\\",
            "  ( ^.^ )~",
            "   > ω <",
        ),
    ),
    Stage(
        "大猫",
        6,
        (
            "   /\\_/\\",
            "  ( o.o )",
            "  ﾉ(  ω  )",
            "   >    <",
        ),
    ),
    Stage(
        "猫又",
        10,
        (
            "   /\\_/\\  ✧",
            "  ( o.o )～",
            "  ﾉ(  ω  )～～",
            "   >    <",
        ),
    ),
    Stage(
        "猫神",
        15,
        (
            " ✧  /\\_/\\  ✧",
            "   ( ✧ω✧ )",
            "   ﾉ(     )\\",
            "    >     <",
        ),
    ),
)


def stage_for(level: int) -> Stage:
    current = STAGES[0]
    for stage in STAGES:
        if level >= stage.min_level:
            current = stage
    return current


def next_stage(level: int) -> Optional[Stage]:
    for stage in STAGES:
        if stage.min_level > level:
            return stage
    return None


MOODS: Tuple[Tuple[int, str], ...] = (
    (1, "刚吃饱，正在舔爪子"),
    (2, "心情不错，尾巴一摇一摇"),
    (4, "有点饿了，蹭蹭键盘"),
    (7, "饿得喵喵叫…"),
    (999, "饿成猫干了，快提交点什么吧"),
)


def mood_for(days_since_feed: int) -> str:
    for limit, text in MOODS:
        if days_since_feed <= limit:
            return text
    return MOODS[-1][1]


def xp_for(commit: Commit, streak: int) -> Tuple[int, List[str]]:
    """Return (xp, reasons) for one commit. Deterministic on purpose."""
    reasons: List[str] = []
    xp = 10
    reasons.append("提交 +10")

    if commit.files:
        bonus = min(commit.files, 10) * 3
        xp += bonus
        reasons.append("%d 个文件 +%d" % (commit.files, bonus))

    churn = commit.insertions + commit.deletions
    if churn:
        bonus = min(churn // 25, 20)
        if bonus:
            xp += bonus
            reasons.append("%d 行改动 +%d" % (churn, bonus))

    if streak > 1:
        bonus = min(streak, 10) * 2
        xp += bonus
        reasons.append("连续 %d 天 +%d" % (streak, bonus))

    hour = dt.datetime.fromtimestamp(commit.ts).hour
    if hour < 5:
        xp += 5
        reasons.append("夜猫子 +5")
    elif hour < 8:
        xp += 3
        reasons.append("早起猫 +3")

    msg = commit.msg.lower()
    if "fix" in msg or "bug" in msg or "修" in msg:
        xp += 4
        reasons.append("除虫 +4")
    elif "feat" in msg or "add" in msg or "新增" in msg:
        xp += 2
        reasons.append("新功能 +2")
    elif "revert" in msg or "回滚" in msg:
        xp += 3
        reasons.append("回滚也是勇气 +3")
    elif "doc" in msg or "文档" in msg:
        xp += 1
        reasons.append("写文档 +1")

    if xp > MAX_XP_PER_COMMIT:
        xp = MAX_XP_PER_COMMIT
        reasons.append("单次上限 %d" % MAX_XP_PER_COMMIT)
    return xp, reasons


@dataclass(frozen=True)
class Achievement:
    id: str
    name: str
    desc: str
    icon: str


ACHIEVEMENTS: Tuple[Achievement, ...] = (
    Achievement("first_commit", "初次见面", "第一次投喂", "🐾"),
    Achievement("commits_10", "十次投喂", "累计 10 次提交", "🍚"),
    Achievement("commits_100", "百次投喂", "累计 100 次提交", "🎏"),
    Achievement("streak_3", "三日不断", "连续 3 天提交", "🔥"),
    Achievement("streak_7", "七日之约", "连续 7 天提交", "🌟"),
    Achievement("streak_30", "月更猫神", "连续 30 天提交", "👑"),
    Achievement("night_owl", "夜猫子", "在凌晨 0–5 点提交", "🌙"),
    Achievement("early_bird", "早起猫", "在早上 5–8 点提交", "🌅"),
    Achievement("bug_hunter", "除虫专家", "提交信息里带 fix/bug/修", "🐛"),
    Achievement("big_commit", "大工程", "单次改动 500 行以上", "🏗️"),
    Achievement("level_5", "五级达成", "升到 5 级", "⭐"),
    Achievement("level_10", "十级猫又", "升到 10 级", "🌀"),
)

ACHIEVEMENT_BY_ID: Dict[str, Achievement] = {a.id: a for a in ACHIEVEMENTS}


def check_achievements(
    state: Dict[str, Any], commit: Commit, level: int
) -> List[Achievement]:
    have = set(state.get("achievements", []))
    churn = commit.insertions + commit.deletions
    hour = dt.datetime.fromtimestamp(commit.ts).hour
    msg = commit.msg.lower()

    earned: List[str] = []
    if state["commits"] >= 1:
        earned.append("first_commit")
    if state["commits"] >= 10:
        earned.append("commits_10")
    if state["commits"] >= 100:
        earned.append("commits_100")
    if state["current_streak"] >= 3:
        earned.append("streak_3")
    if state["current_streak"] >= 7:
        earned.append("streak_7")
    if state["current_streak"] >= 30:
        earned.append("streak_30")
    if hour < 5:
        earned.append("night_owl")
    elif hour < 8:
        earned.append("early_bird")
    if "fix" in msg or "bug" in msg or "修" in msg:
        earned.append("bug_hunter")
    if churn >= 500:
        earned.append("big_commit")
    if level >= 5:
        earned.append("level_5")
    if level >= 10:
        earned.append("level_10")

    new = [ACHIEVEMENT_BY_ID[i] for i in earned if i not in have]
    if new:
        state["achievements"] = state.get("achievements", []) + [a.id for a in new]
    return new


@dataclass
class Gain:
    xp: int
    reasons: List[str] = field(default_factory=list)
    leveled_up: bool = False
    level: int = 1
    new_stage: Optional[Stage] = None
    achievements: List[Achievement] = field(default_factory=list)
    streak: int = 0


def record(state: Dict[str, Any], commit: Commit) -> Optional[Gain]:
    """Feed one commit to the cat. Returns None when it was already recorded."""
    seen = state.setdefault("seen", [])
    if commit.hash in seen:
        return None

    day = dt.date.fromtimestamp(commit.ts)
    last_day = state.get("last_day")
    streak = int(state.get("current_streak", 0))

    if last_day is None:
        streak = 1
    elif day.isoformat() == last_day:
        streak = max(1, streak)
    elif day.isoformat() > last_day:
        gap = (day - dt.date.fromisoformat(last_day)).days
        streak = streak + 1 if gap == 1 else 1
    # older commits (out-of-order history) keep the streak untouched

    before = level_info(int(state["total_xp"]))
    xp, reasons = xp_for(commit, streak)
    state["total_xp"] = int(state["total_xp"]) + xp
    state["commits"] = int(state["commits"]) + 1
    state["current_streak"] = streak
    state["best_streak"] = max(int(state.get("best_streak", 0)), streak)
    state["last_day"] = day.isoformat()
    state["insertions"] = int(state.get("insertions", 0)) + commit.insertions
    state["deletions"] = int(state.get("deletions", 0)) + commit.deletions
    entry = {
        "hash": commit.hash,
        "day": day.isoformat(),
        "ts": commit.ts,
        "msg": commit.msg,
        "xp": xp,
        "insertions": commit.insertions,
        "deletions": commit.deletions,
        "files": commit.files,
    }
    state["history"] = ([entry] + list(state.get("history", [])))[:HISTORY_LIMIT]
    state["seen"] = (list(seen) + [commit.hash])[-SEEN_LIMIT:]

    after = level_info(int(state["total_xp"]))
    gained = Gain(
        xp=xp,
        reasons=reasons,
        leveled_up=after.level > before.level,
        level=after.level,
        streak=streak,
    )
    if gained.leveled_up:
        old_stage = stage_for(before.level)
        new_stage = stage_for(after.level)
        if new_stage.name != old_stage.name:
            gained.new_stage = new_stage
    gained.achievements = check_achievements(state, commit, after.level)
    return gained


def days_since_feed(state: Dict[str, Any], now: Optional[dt.date] = None) -> int:
    last = state.get("last_day")
    if not last:
        return 999
    today = now or dt.date.today()
    return max(0, (today - dt.date.fromisoformat(last)).days)


def summary(state: Dict[str, Any]) -> Dict[str, Any]:
    lvl = level_info(int(state["total_xp"]))
    stage = stage_for(lvl.level)
    return {
        "name": state.get("name", ""),
        "level": lvl.level,
        "xp": int(state["total_xp"]),
        "into": lvl.into,
        "need": lvl.need,
        "stage": stage.name,
        "commits": int(state["commits"]),
        "streak": int(state["current_streak"]),
        "best_streak": int(state["best_streak"]),
        "achievements": list(state.get("achievements", [])),
        "days_since_feed": days_since_feed(state),
    }
