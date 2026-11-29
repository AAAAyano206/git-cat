"""Feed the cat with commits from the whole GitHub account.

本地 `gitcat sync` 只看得见当前仓库；很多人把每日小工具分散在几十个仓库里，
猫就会一直饿着。这个模块把账号下所有仓库的提交读回来，当作投喂。
"""

from __future__ import annotations

import datetime as dt
import json
import urllib.error
import urllib.request
from typing import List, Optional

from .git_utils import Commit

API = "https://api.github.com"
TIMEOUT = 20


class RemoteError(RuntimeError):
    """Raised when the GitHub API cannot be reached or rejects the request."""


def _get(url: str, token: Optional[str]):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "git-cat",
    }
    if token:
        headers["Authorization"] = "token " + token
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RemoteError("GitHub API 返回 %s（%s）" % (exc.code, url)) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RemoteError("连不上 GitHub：%s" % exc) from exc
    except json.JSONDecodeError as exc:
        raise RemoteError("GitHub 返回的不是 JSON：%s" % url) from exc


def list_repos(login: str, token: Optional[str] = None) -> List[str]:
    data = _get("%s/users/%s/repos?per_page=100&sort=pushed" % (API, login), token)
    if not isinstance(data, list):
        raise RemoteError("读仓库列表失败：%s" % login)
    return [item["name"] for item in data if isinstance(item, dict) and item.get("name")]


def _parse_ts(value: str) -> Optional[int]:
    try:
        moment = dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return None
    return int(moment.replace(tzinfo=dt.timezone.utc).timestamp())


def commits(
    login: str,
    since_days: int = 90,
    token: Optional[str] = None,
    max_repos: int = 100,
) -> List[Commit]:
    """Every commit authored by ``login`` in the last ``since_days`` days."""
    since = (
        dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=max(1, since_days))
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen = set()
    found: List[Commit] = []
    for name in list_repos(login, token)[:max_repos]:
        url = "%s/repos/%s/%s/commits?author=%s&since=%s&per_page=100" % (
            API,
            login,
            name,
            login,
            since,
        )
        try:
            data = _get(url, token)
        except RemoteError:
            continue
        if not isinstance(data, list):
            continue
        for item in data:
            sha = (item or {}).get("sha")
            if not sha or sha in seen:
                continue
            commit = item.get("commit") or {}
            author = commit.get("author") or {}
            ts = _parse_ts(author.get("date"))
            if ts is None:
                continue
            message = (commit.get("message") or "").strip().splitlines()
            seen.add(sha)
            found.append(
                Commit(
                    hash=sha,
                    ts=ts,
                    msg=message[0] if message else "",
                    insertions=0,
                    deletions=0,
                    files=0,
                )
            )
    found.sort(key=lambda commit: commit.ts)
    return found
