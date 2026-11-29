# Changelog

## v0.1.1 — 2026-11-29

喂整个账号。

- 新增 `gitcat sync --github <login> [--since DAYS]`：把账号下所有仓库里你写的提交都读回来投喂，不再只看得见当前仓库
- GitHub Actions 的猫卡工作流改用 `sync --github`，并改成 `fetch-depth: 0`（浅克隆只有 1 个提交，连续天数会永远算成 1）
- 空仓库（还没有任何提交）跑 `sync` 不再报错
- 17 个测试（原 14）

## v0.1.0 — 2026-11-28

第一个版本。

- `gitcat init` 给仓库装上 post-commit 钩子，每次提交自动加经验
- 经验来自改动文件数、行数、连续天数、提交时段和提交信息关键词，单次最多 75
- 等级与形态：幼猫 → 小猫 → 大猫 → 猫又 → 猫神，另有 12 个成就
- `gitcat status` 终端状态页，`gitcat card` 生成 SVG 猫卡
- GitHub Action 每日刷新 README 里的猫卡
