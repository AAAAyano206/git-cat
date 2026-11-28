# Changelog

## v0.1.0 — 2026-11-28

第一个版本。

- `gitcat init` 给仓库装上 post-commit 钩子，每次提交自动加经验
- 经验来自改动文件数、行数、连续天数、提交时段和提交信息关键词，单次最多 75
- 等级与形态：幼猫 → 小猫 → 大猫 → 猫又 → 猫神，另有 12 个成就
- `gitcat status` 终端状态页，`gitcat card` 生成 SVG 猫卡
- GitHub Action 每日刷新 README 里的猫卡
