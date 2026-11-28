import datetime as dt

from gitcat import card, core
from gitcat import state as state_mod
from gitcat.git_utils import Commit


def make_commit(hash_="a" * 40, ts=None, msg="feat: something", ins=10, dels=2, files=2):
    if ts is None:
        ts = int(dt.datetime(2026, 1, 1, 12, 0).timestamp())
    return Commit(hash=hash_, ts=ts, msg=msg, insertions=ins, deletions=dels, files=files)


def at(day, hour=12):
    return int(dt.datetime(2026, 1, day, hour, 0).timestamp())


def test_level_curve():
    assert core.level_info(0).level == 1
    assert core.level_info(0).need == 50
    assert core.level_info(49).level == 1
    assert core.level_info(50).level == 2
    assert core.level_info(50).into == 0
    assert core.level_info(139).level == 2
    assert core.level_info(140).level == 3


def test_stage_evolution():
    assert core.stage_for(1).name == "幼猫"
    assert core.stage_for(3).name == "小猫"
    assert core.stage_for(6).name == "大猫"
    assert core.stage_for(10).name == "猫又"
    assert core.stage_for(15).name == "猫神"
    assert core.stage_for(99).name == "猫神"


def test_xp_is_capped():
    xp, _ = core.xp_for(make_commit(ins=100000, dels=100000, files=999), streak=30)
    assert xp == core.MAX_XP_PER_COMMIT


def test_xp_rewards_night_owl():
    night_xp, _ = core.xp_for(make_commit(ts=at(1, 2)), streak=1)
    day_xp, _ = core.xp_for(make_commit(ts=at(1, 12)), streak=1)
    assert night_xp > day_xp


def test_record_is_idempotent():
    state = state_mod.new_state()
    commit = make_commit()
    first = core.record(state, commit)
    second = core.record(state, commit)
    assert first is not None
    assert second is None
    assert state["commits"] == 1


def test_streak_counts_consecutive_days():
    state = state_mod.new_state()
    for day in range(1, 4):
        core.record(state, make_commit(hash_=("%02d" % day) * 20, ts=at(day)))
    assert state["current_streak"] == 3
    assert state["best_streak"] == 3

    core.record(state, make_commit(hash_="e" * 40, ts=at(9)))
    assert state["current_streak"] == 1
    assert state["best_streak"] == 3


def test_same_day_keeps_streak():
    state = state_mod.new_state()
    core.record(state, make_commit(hash_="1" * 40, ts=at(1, 12)))
    core.record(state, make_commit(hash_="2" * 40, ts=at(1, 18)))
    assert state["current_streak"] == 1
    assert state["commits"] == 2


def test_first_commit_achievement():
    state = state_mod.new_state()
    gain = core.record(state, make_commit())
    assert gain is not None
    ids = [a.id for a in gain.achievements]
    assert "first_commit" in ids
    assert "first_commit" in state["achievements"]


def test_many_commits_level_up():
    state = state_mod.new_state()
    for index in range(12):
        core.record(state, make_commit(hash_=("%02d" % index) * 20, ts=at(1 + index)))
    assert core.level_info(state["total_xp"]).level >= 3
    assert state["current_streak"] == 12
    assert "streak_7" in state["achievements"]


def test_card_contains_state():
    state = state_mod.new_state("团子")
    state["total_xp"] = 123
    state["commits"] = 7
    svg = card.render_card(state)
    assert svg.startswith("<svg")
    assert svg.rstrip().endswith("</svg>")
    assert "团子" in svg
    assert "Lv.2" in svg
    assert "7 次投喂" in svg
