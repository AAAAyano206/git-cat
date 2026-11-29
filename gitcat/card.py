"""Generate a standalone SVG card so the cat can live in your README."""

from __future__ import annotations

from typing import Any, Dict
from xml.sax.saxutils import escape

from . import core
from .render import human_int

WIDTH = 760
HEIGHT = 300

FONT = (
    "ui-monospace, SFMono-Regular, Menlo, Consolas, "
    "'Liberation Mono', monospace"
)


def _text(
    x: float,
    y: float,
    content: str,
    size: float = 14,
    fill: str = "#c9d1d9",
    weight: str = "normal",
    anchor: str = "start",
    spacing: float = 0,
) -> str:
    extra = ' letter-spacing="%s"' % spacing if spacing else ""
    return (
        '<text x="%s" y="%s" font-family="%s" font-size="%s" fill="%s" '
        'font-weight="%s" text-anchor="%s"%s xml:space="preserve">%s</text>'
        % (x, y, FONT, size, fill, weight, anchor, extra, escape(content))
    )


def render_card(state: Dict[str, Any]) -> str:
    lvl = core.level_info(int(state["total_xp"]))
    stage = core.stage_for(lvl.level)
    commits = int(state["commits"])
    streak = int(state["current_streak"])
    best = int(state["best_streak"])
    churn = int(state["insertions"]) + int(state["deletions"])
    unlocked = [
        core.ACHIEVEMENT_BY_ID[i]
        for i in state.get("achievements", [])
        if i in core.ACHIEVEMENT_BY_ID
    ]

    bar_x, bar_y, bar_w, bar_h = 268, 118, 360, 12
    filled = max(0.0, min(1.0, lvl.progress)) * bar_w

    cat_lines = []
    line_h = 28
    total_h = line_h * (len(stage.art) - 1)
    start_y = 158 - total_h / 2
    for index, art in enumerate(stage.art):
        cat_lines.append(
            '<text x="48" y="%s" font-family="%s" font-size="22" '
            'fill="#f0a6ca" xml:space="preserve">%s</text>'
            % (start_y + index * line_h, FONT, escape(art))
        )

    chips = []
    used = 0
    for achievement in unlocked:
        piece = "%s %s" % (achievement.icon, achievement.name)
        width = sum(16 if ord(ch) > 0x2E80 else 8 for ch in piece) + 20
        if chips and used + width > 330:
            break
        chips.append(piece)
        used += width
    if len(chips) < len(unlocked):
        chips.append("+%d" % (len(unlocked) - len(chips)))
    chip = " · ".join(chips)
    if not chip:
        chip = "还没有成就，快去投喂吧"

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d" role="img" aria-label="git-cat card">'
        % (WIDTH, HEIGHT, WIDTH, HEIGHT),
        "<title>git-cat · %s Lv.%d %s</title>"
        % (escape(state.get("name", "小喵")), lvl.level, stage.name),
        "<defs>",
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">',
        '<stop offset="0" stop-color="#12151c"/>',
        '<stop offset="1" stop-color="#1c1420"/>',
        "</linearGradient>",
        '<linearGradient id="xp" x1="0" y1="0" x2="1" y2="0">',
        '<stop offset="0" stop-color="#ff8fc7"/>',
        '<stop offset="1" stop-color="#ffd166"/>',
        "</linearGradient>",
        "</defs>",
        '<rect x="0.5" y="0.5" width="%d" height="%d" rx="16" fill="url(#bg)" '
        'stroke="#2d333b"/>' % (WIDTH - 1, HEIGHT - 1),
        '<circle cx="138" cy="150" r="90" fill="#ff8fc7" opacity="0.05"/>',
        "".join(cat_lines),
        '<line x1="238" y1="40" x2="238" y2="262" stroke="#262c36"/>',
        _text(268, 70, state.get("name", "小喵"), 26, "#e6edf3", "bold"),
        _text(268, 102, "Lv.%d" % lvl.level, 20, "#ffd166", "bold")
        + _text(268 + 62, 102, stage.name, 16, "#f0a6ca"),
        '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="#21262d"/>'
        % (bar_x, bar_y, bar_w, bar_h, bar_h // 2),
        '<rect x="%d" y="%d" width="%.1f" height="%d" rx="%d" fill="url(#xp)"/>'
        % (bar_x, bar_y, filled, bar_h, bar_h // 2),
        _text(268, 154, "%d / %d XP" % (lvl.into, lvl.need), 12, "#8b949e"),
        _text(628, 154, "%d%%" % int(lvl.progress * 100), 12, "#8b949e", anchor="end"),
        _text(
            268,
            192,
            "🍚 %d 次投喂    🔥 连续 %d 天    🏆 最长 %d 天" % (commits, streak, best),
            13,
            "#c9d1d9",
        ),
        _text(
            268,
            216,
            "✍️  %s 行改动    🐾 %d 个成就" % (human_int(churn), len(unlocked)),
            13,
            "#c9d1d9",
        ),
        _text(268, 250, chip, 13, "#f0a6ca"),
        _text(46, 284, "git-cat", 12, "#6e7681", "bold", spacing=1),
        _text(714, 284, "每次提交都是一次投喂", 12, "#6e7681", anchor="end"),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"
