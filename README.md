# 年度放映厅 · Annual Report

把 `Siborne` 每一年的 GitHub 足迹拍成一部可以翻页的“电影”，再按年份归档成一个可以点播的放映厅。

<p>
  <a href="https://siborne.github.io/annual-report/"><img alt="年度放映厅" src="https://img.shields.io/badge/年度放映厅-打开-58a6ff?style=for-the-badge" /></a>
  <a href="https://github.com/Siborne"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-Siborne-181717?style=for-the-badge&logo=github" /></a>
</p>

## 这是什么

- **目录页**（根目录 `index.html`）：年度放映厅。按年份列出每一部报告的关键数字、迷你贡献热力图、兴趣分类与年度开源奖，点击任意一年进入该年报告。
- **年度报告**（`reports/<year>/index.html`）：单文件、可离线打开的 14 幕叙事页面——贡献日历、时间塔、兴趣星图、开源奖、分享卡等。
- **数据流水线**（`scripts/`）：每年用同一套流程从 GitHub API 采集原始 JSON → 生成 `dataset.json` → 嵌入模板 → 生成目录。
- **GitHub Action**：推送到 `main` 后自动重新构建并部署到 GitHub Pages（`.github/workflows/pages.yml`）。

目前收录：

| 年份 | 状态 | 贡献 | 活跃天 | Star |
| --- | --- | ---: | ---: | ---: |
| 2026 | 年度进行中（截至 2026-12-21） | 1879 | 200 | 112 |
| 2025 | 已完结 | 1413 | 268 | 25 |

> 2024 年账户只有 1 次贡献，暂不单独成片。

## 目录结构

```
.
├─ index.html                  # 年度放映厅（构建产物，勿手改）
├─ reports/
│  └─ <year>/
│     ├─ dataset.json          # 该年结构化数据（唯一数据源）
│     └─ index.html            # 单文件报告（构建产物）
├─ data/
│  ├─ reports.json             # 目录页使用的汇总数据（构建产物）
│  └─ <year>/raw/*.json        # gh api 原始响应（可核验）
├─ templates/
│  ├─ report.html              # 报告模板（年份无关）
│  └─ index.html               # 放映厅模板
├─ scripts/
│  ├─ collect.py               # 采集原始 JSON
│  ├─ build_dataset.py         # raw → dataset.json
│  ├─ build_site.py            # dataset → 报告 + 目录 + 压缩
│  └─ generate.py              # 一条命令跑完上面三步
├─ skills/                     # 内置的 github-wrapped 技能
└─ .github/workflows/pages.yml # 构建并部署 GitHub Pages
```

## 本地预览

```bash
python -m http.server 8080
# 打开 http://localhost:8080/
```

不需要安装任何依赖；预览只依赖 Python 标准库。

## 每年生成新报告

前置条件：安装并登录 [`gh`](https://cli.github.com/)（`gh auth status` 正常），Python 3.11+。

```bash
# 生成完整的一年（跨年后使用）
python scripts/generate.py --year 2027

# 生成“年度进行中”版本（数据截止指定日期）
python scripts/generate.py --year 2026 --as-of 2026-12-21

# 复用已采集的 data/<year>/raw，只重建 dataset 和页面
python scripts/generate.py --year 2026 --as-of 2026-12-21 --skip-collect
```

`generate.py` 依次执行：

1. `scripts/collect.py` — 用 `gh api` 拉取画像、贡献日历、Star 列表、合并 PR、贡献仓库、自有仓库、近 90 天事件，全部存到 `data/<year>/raw/`。
2. `scripts/build_dataset.py` — 只读 `raw/*.json`，生成 `reports/<year>/dataset.json`。同输入必得同输出。
3. `scripts/build_site.py` — 把 dataset 嵌入 `templates/report.html` 生成 `reports/<year>/index.html`（同时生成 `.gz`/`.br`），再重建 `data/reports.json` 与根目录 `index.html`。

也可以单步执行：

```bash
python scripts/collect.py --year 2027 --user Siborne
python scripts/build_dataset.py --year 2027
python scripts/build_site.py
```

## 数据口径与可核验性

- **不编造数字**：每个数字都能追溯到 `data/<year>/raw/` 里的原始 JSON。缺失的数据在页面上显示 `—` 或直接省略该卡片。
- **贡献日历**只提供按天计数，不含当天完整 commit 列表。
- **Events API** 只保留约 90 天，深夜提交彩蛋为 best-effort；不属于该年的事件会被丢弃。
- **仓库 Stars/Forks** 与 **自有仓库数量** 是采集当时的快照，不代表当年新增。
- **未公开的私有贡献**不会出现在公开 API 结果里。
- 2026 是**进行中**版本（`meta.isPartialYear = true`、`meta.asOf = 2026-12-21`），不是完整自然年。

更细的字段说明见 [`docs/DATA.md`](docs/DATA.md)。

## 接入博客

部署完成后，博客里直接超链接即可：

- 年度放映厅：`https://siborne.github.io/annual-report/`
- 某一年：`https://siborne.github.io/annual-report/reports/2026/`

站内全部使用相对路径，换域名或挂在子路径下都不需要改代码。需要嵌入时也可以直接 `<iframe src="https://siborne.github.io/annual-report/reports/2026/">`。

如果要绑定自定义域名：在仓库 `Settings → Pages → Custom domain` 填入域名，并让 DNS 的 `CNAME` 指向 `siborne.github.io`。构建产物里的链接都是相对的，加域名不需要重新构建。

## 关于技能

`skills/` 是 [`acking-you/myclaude-skills`](https://github.com/acking-you/myclaude-skills)（现改名 `agent-kit`）里的 `github-wrapped` 技能。上游在 *curate agent-installable skills* 提交中删掉了这个技能，原链接已 404，这里保留的是 git 历史中最后一个完整版本（`agent-kit@76daff2`），之后每年都直接用它，不再依赖上游。

页面模板衍生于该技能生成的 2025 报告，已做年份无关化：`{{YEAR}}` / `{{ASOF}}` 占位、字段统一为 `*InYear`、补了“返回年度目录”和“年度进行中”徽标，并修复了星图在场景激活时不重排的问题。

## 许可证

代码与站点骨架采用 [MIT](LICENSE)。报告中的个人数据与文案版权归 Siborne 所有。
