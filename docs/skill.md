# github-wrapped 技能使用指南

年度报告不是手写的，而是由 `github-wrapped` 技能生成。本文说明这个技能是什么、放在哪、以及每年怎么用它生成新的一部。

## 它是什么

`github-wrapped` 把一个人一年的 GitHub 数据做成「B 站风格」的年度回顾：**单文件 HTML**、滚动 / 翻页两种浏览模式、电影感转场、移动端适配、可保存的分享卡片。

它的核心原则是**可核验**：

1. **不编造数据**：任何数字都必须能追溯到 `data/<year>/raw/` 里保存的原始 JSON；拿不到的数据展示 `—` 或省略。
2. **原始响应入库**：每年采集的 `gh api` 原始 JSON 与 GraphQL 查询文件一起提交，报告离开它们就不成立。
3. **只发布一个 HTML**：运行时不调用 GitHub API，数据集直接内嵌在 HTML 里。
4. **外部资源可选**：字体、音乐、截图库等 CDN 挂了也不能影响核心导航与渲染。

## 在哪里

| 位置 | 内容 |
| --- | --- |
| [`skills/SKILL.md`](../skills/SKILL.md) | 技能主文档（采集、建模、单文件工程、叙事与 UI 标准） |
| `skills/scripts/` | 上游附带的采集脚本模板与 GraphQL 查询（`queries/*.graphql`） |
| `skills/references/` | 数据集 schema、数据源说明、调试清单、响应式与单文件工程经验 |
| `skills/cookbook/` | 分类、Star 时间线等分析配方 |
| [`skills/UPSTREAM.md`](../skills/UPSTREAM.md) | 该技能的来源与归档说明 |

技能原链接（`acking-you/myclaude-skills`）已随上游清理失效，这里保存的是 git 历史里最后一个完整版本，之后不再依赖上游。

## 每年怎么用

在本仓库里，技能已经和脚本串成了一条流水线，一条命令即可：

```bash
# 完整的一年（跨年后执行）
python scripts/generate.py --year 2027

# 年内先出「进行中」版本
python scripts/generate.py --year 2026 --as-of 2026-12-21
```

它会依次完成：

1. **采集**（`scripts/collect.py`）——用 `gh api` 拉取画像、贡献日历、Star 列表、合并 PR、贡献仓库、自有仓库、近 90 天事件，写入 `data/<year>/raw/`；同时保存用到的 `.graphql` 查询，便于审计与重放。
2. **建模**（`scripts/build_dataset.py`）——只读 `raw/*.json`，确定性地生成 `reports/<year>/dataset.json`（同输入必得同输出）。
3. **渲染**（`scripts/build_site.py`）——把数据集嵌入 `templates/report.html`，输出单文件 `reports/<year>/index.html`，并重建目录页 `index.html` 与 `data/reports.json`。

需要 `gh auth login` 且已登录；Python 3.11+；无第三方依赖。

## 用之前要准备什么

- **年份**：要生成哪一年。
- **账号**：`--user` 默认是 `Siborne`，可以换。
- **是否年内版本**：年内用 `--as-of YYYY-MM-DD`，报告会出现「年度进行中 · 截至 …」徽标，页面只统计到该日期。
- **时区**：默认 `Asia/Shanghai`（`--tz` 可改）。

## 已知限制（技能里也写明了）

- 贡献日历只有**日级计数**，没有当天完整的 commit 列表。
- Events API 只保留约 **90 天**，且公开事件不再带 commit 列表，所以「深夜彩蛋」是 best-effort，不属于目标年份的事件会被过滤。
- 仓库的 Stars / Forks 与自有仓库数量是**采集时的快照**，不代表当年新增。
- 未公开的**私有贡献**不会出现在公开 API 结果里。
- 节假日表目前覆盖 2024–2026，新一年需要补充对应公历日期。

更多字段与口径见 [`docs/DATA.md`](DATA.md)。

## 如果要从头手动跑技能

技能的原始工作流写在 [`skills/SKILL.md`](../skills/SKILL.md)，分 0→5 六个迭代阶段（契约 → 骨架 → 导航 → 图表 → 移动端 → 打磨）。在本仓库中，`templates/report.html` 就是迭代完成后的年份无关模板，通常不需要重写，只需要按上面的命令换成新一年的数据。
