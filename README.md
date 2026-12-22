# 年度放映厅 · GitHub Wrapped Archive

<p>
  <a href="https://siborne.top/annual-report/"><img alt="年度放映厅" src="https://img.shields.io/badge/在线观看-年度放映厅-58a6ff?style=for-the-badge" /></a>
  <a href="https://github.com/Siborne"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-@Siborne-181717?style=for-the-badge&logo=github" /></a>
  <img alt="License" src="https://img.shields.io/badge/License-MIT-3fb950?style=for-the-badge" />
</p>

> 把每一年的 GitHub 足迹，拍成一部可以翻页的电影。

**👉 在线观看：<https://siborne.top/annual-report/>**

---

## 这是什么

「年度放映厅」是 [Siborne](https://github.com/Siborne) 的个人 GitHub 年度报告归档站。

每年年底，同一套可核验的数据流水线会把这一年在 GitHub 上的**贡献日历、Star 轨迹、开源 PR、兴趣星图**装订成一部交互式年度特辑。每一年还会配置独立的主题、配色、年度热点和标志性动画，按年份收藏在目录页里。

## 正在放映

| 年份 | 状态 | 这一年 | 观看 |
| --- | --- | --- | --- |
| **2026** | 年度进行中 · 截至 2026-12-21 | 1879 次贡献 · 200 个活跃天 · 112 次 Star · 23 个合并 PR | [进入放映 →](https://siborne.top/annual-report/reports/2026/) |
| **2025** | 已完结 | 1413 次贡献 · 268 个活跃天 · 25 次 Star · 最高单日 16 次 | [进入放映 →](https://siborne.top/annual-report/reports/2025/) |

> 2024 年账户只有 1 次贡献，暂未单独成片。

## 每一部里有什么

一部年度报告是一本可以翻阅和点播的「私人年鉴」，保留统一的数据章节，同时拥有当年的编辑主题：

- **序章** — 初遇 GitHub：注册天数、第一座仓库、第一次 Star
- **年度总览** — 贡献、commit、PR、issue 的总量与构成
- **贡献热力图** — 一整年的每日贡献与最长连续
- **时间塔** — 12 个月叠成 12 层，逐月看贡献与当月 Star
- **主战场** — 今年最投入的项目与合并 PR 明细
- **兴趣星图** — 按 Star 仓库的主题聚合成星座，点开能看到完整清单
- **解锁新兴趣** — 今年新出现 / 同比增幅显著的 topic 与语言
- **超新星** — 全年最疯狂的一天
- **开奖** — 年度开源贡献奖
- **深夜彩蛋** — Star 时段分布与深夜提交（best-effort）
- **分享卡片** — 一键导出 1200×630 的年度总结 PNG
- **年度坐标** — 有日期和来源的当年技术热点，与个人数据分开呈现

## 数据是可核验的

页面上的每一个数字都能追溯到仓库里保存的 GitHub API 原始 JSON（`data/<year>/raw/`），不是手填的，也不是估算的。数据口径与已知限制（Events API 只留 90 天、仓库快照、私有贡献不可见等）见 [`docs/DATA.md`](docs/DATA.md)。

## 技术一览

- **纯静态**：一个目录页 `index.html` + 每年一个自包含的单文件 `reports/<year>/index.html`，不需要任何运行时依赖
- **构建**：Python 标准库脚本，`采集 → 数据集 → 渲染 → 打包` 四步可重放
- **自动化**：GitHub Actions 在每次推送后重建并部署到 GitHub Pages
- **接入**：博客直接超链接到放映厅或某一年的 URL 即可

## 每年一部 · 生成技能

年度报告由内置的 `github-wrapped` 技能生成——它来自上游仓库的 git 历史（原链接已失效），现已加入本项目的编辑视觉、年度特辑、热点溯源和动画规范，以后每年直接复用。

👉 [技能使用指南](docs/skill.md) · [上游来源说明](skills/UPSTREAM.md)

年度特辑配置位于 `editions/<year>.json`，预定义主题位于 `templates/themes/`。详细规则见 [`skills/references/editorial_editions.md`](skills/references/editorial_editions.md)。

## 开发与维护

想本地预览、重新生成某一年、或者改模板？看 [开发指南](docs/development.md)。

## 许可

代码与站点骨架采用 [MIT](LICENSE)；报告中的个人数据与文案版权归 Siborne 所有。

## 致谢

- 技能：[acking-you/agent-kit](https://github.com/acking-you/agent-kit) 的 `github-wrapped`（已归档至本仓库）
- 数据：[GitHub GraphQL / REST API](https://docs.github.com/en/graphql)
