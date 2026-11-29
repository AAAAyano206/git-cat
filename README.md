<div align="center">

# 🐾 git-cat

**每次 `git commit` 都是一次投喂。**

你的仓库里住着一只猫。提交得越多，它长得越大：幼猫 → 小猫 → 大猫 → 猫又 → 猫神。

[![test](https://github.com/AAAAyano206/git-cat/actions/workflows/test.yml/badge.svg)](https://github.com/AAAAyano206/git-cat/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/AAAAyano206/git-cat?label=release&color=ff69b4)](https://github.com/AAAAyano206/git-cat/releases)
[![cat card](https://github.com/AAAAyano206/git-cat/actions/workflows/cat-card.yml/badge.svg)](https://github.com/AAAAyano206/git-cat/actions/workflows/cat-card.yml)

![cat card](cat.svg)

</div>

## 它长什么样

在仓库里敲 `gitcat`：

```text
   /\_/\
  ( o.o )
   > ^ <

团子  Lv.1  幼猫
  ███████████████░░░░░  37 / 50 XP
  喂过 2 次  连续 1 天  最长 1 天
  累计 49 行  心情：刚吃饱，正在舔爪子
  下一次进化：Lv.3 小猫

  🐾 初次见面 · 🌙 夜猫子
```

每次提交之后，钩子会悄悄冒一行：

```text
(=ↀωↀ=) +24 XP  → Lv.2 小猫  +🌙夜猫子
```

## 快速开始

需要 Python 3.9+ 和 git。

```bash
# 安装（任选其一）
pipx install git-cat
uv tool install git-cat

# 在任意 git 仓库里
cd your-repo
gitcat init --name 团子   # 领养一只猫，装好 post-commit 钩子
gitcat sync               # 把仓库已有的提交补喂给它
gitcat                    # 看看它现在怎么样
```

`gitcat init` 会创建 `.gitcat/state.json`、安装 `.git/hooks/post-commit`，然后打印一只幼猫。

猫默认只看得见**当前仓库**的提交。如果每天的成果散在几十个仓库里，让猫挨饿就太可怜了：

```bash
gitcat sync --github <你的 GitHub 用户名>   # 读回所有仓库里你写的提交
```

仓库自带的猫卡工作流就是这么跑的：每次推送或每天定时，用 `GITHUB_TOKEN` 把所有仓库的提交投喂给猫，所以猫的等级和连续天数跟着**你的整个账号**走，而不是某一个仓库。（远端提交拿不到行数统计，经验只按「基础 + 提交信息关键词」算。）

想让猫跟着仓库走，把 `.gitcat/state.json` 一起提交就好：

```bash
git add .gitcat && git commit -m "chore: adopt a cat"
```

## 命令

| 命令 | 作用 |
| --- | --- |
| `gitcat` / `gitcat status` | 看猫 |
| `gitcat init [--name 名字] [--no-hook]` | 领养一只猫 |
| `gitcat sync` | 把仓库已有的提交补喂给它 |
| `gitcat sync --github AAAAyano206` | 把整个账号下所有仓库的提交都喂给它（`--since 90` 控制回溯天数） |
| `gitcat log -n 10` | 最近的投喂记录 |
| `gitcat name 新名字` | 改名 |
| `gitcat card -o cat.svg` | 生成 README 用的 SVG 猫卡 |
| `gitcat achievements` | 全部成就 |
| `gitcat json` | 以 JSON 输出状态，方便脚本调用 |
| `gitcat uninstall` | 卸载钩子（猫的数据保留） |

## 经验值怎么算

每次提交的经验是**确定的**：同一批提交，在哪台机器上喂出来的猫都一样。

| 来源 | 经验 |
| --- | --- |
| 每次提交 | +10 |
| 每个改动文件 | +3（最多 +30） |
| 每 25 行改动 | +1（最多 +20） |
| 连续提交天数 | 每天 +2（最多 +20） |
| 凌晨 0–5 点提交 | +5 |
| 早上 5–8 点提交 | +3 |
| 提交信息带 `fix` / `bug` / `修` | +4 |
| 提交信息带 `feat` / `add` / `新增` | +2 |
| 提交信息带 `docs` / `文档` | +1 |
| 单次上限 | 75 |

等级曲线：升到 2 级需要 50 XP，之后每级多要 40 XP（Lv.3 累计 140，Lv.4 270，Lv.5 440 …）。

| 形态 | 等级 |
| --- | --- |
| 幼猫 | Lv.1 – 2 |
| 小猫 | Lv.3 – 5 |
| 大猫 | Lv.6 – 9 |
| 猫又 | Lv.10 – 14 |
| 猫神 | Lv.15+ |

## 成就

| | 成就 | 条件 |
| --- | --- | --- |
| 🐾 | 初次见面 | 第一次投喂 |
| 🍚 | 十次投喂 | 累计 10 次提交 |
| 🎏 | 百次投喂 | 累计 100 次提交 |
| 🔥 | 三日不断 | 连续 3 天提交 |
| 🌟 | 七日之约 | 连续 7 天提交 |
| 👑 | 月更猫神 | 连续 30 天提交 |
| 🌙 | 夜猫子 | 凌晨 0–5 点提交 |
| 🌅 | 早起猫 | 早上 5–8 点提交 |
| 🐛 | 除虫专家 | 提交信息里带 fix / bug / 修 |
| 🧱 | 大工程 | 单次改动 500 行以上 |
| ⭐ | 五级达成 | 升到 5 级 |
| 🌀 | 十级猫又 | 升到 10 级 |

## 把猫卡放进 README

仓库里已经带了一份 [`.github/workflows/cat-card.yml`](.github/workflows/cat-card.yml)：每次 push 和每天零点，它都会补喂漏掉的提交、重新生成 `cat.svg` 并提交回去。

1. 先把猫领养好，并把 `.gitcat/state.json` 推到 main；
2. 在 README 里放 `![cat card](cat.svg)`；
3. 打开 Settings → Actions → General，把 **Workflow permissions** 设成 *Read and write permissions*。

工作流会跳过 bot 自己触发的运行，不会无限循环。

## 数据放在哪

- 猫的状态在 `.gitcat/state.json`：提交 hash、时间、改动行数、提交信息、经验、成就。
- 钩子只读 `git log`，不联网、不上传任何东西。
- 不想让某次提交被发现？`GITCAT_DISABLE=1 git commit ...`。
- 已有的 `post-commit` 钩子不会被覆盖，`gitcat init` 会先备份成 `post-commit.bak`。

## 发版

1. 改 `pyproject.toml` 和包里 `__init__.py` 的版本号，在 `CHANGELOG.md` 顶部补一段 `## v0.2.0`
2. `git tag -a v0.2.0 -m "v0.2.0" && git push origin v0.2.0`
3. `release` 工作流会自动跑测试、构建 wheel/sdist，并按 CHANGELOG 生成中文 Release

要重发已有版本，就在 Actions 里手动跑 `release`、填上 tag——会更新那次 Release 的说明和附件。

## 开发

```bash
git clone https://github.com/AAAAyano206/git-cat
cd git-cat
python -m venv .venv && . .venv/bin/activate
pip install -e . pytest
pytest -q
```

结构很小，只有几个文件：

```text
gitcat/
├── cli.py       命令行入口
├── core.py      经验、等级、进化、成就
├── state.py     .gitcat/state.json 读写
├── git_utils.py git log / numstat 解析
├── hooks.py     post-commit 钩子安装
├── render.py    终端渲染
└── card.py      SVG 猫卡
```

## License

[MIT](LICENSE)
