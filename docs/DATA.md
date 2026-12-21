# 数据结构与口径

## 文件流

```
data/<year>/raw/*.json        （gh api 原始响应，可核验）
        │  scripts/build_dataset.py
        ▼
reports/<year>/dataset.json   （页面唯一数据源）
        │  scripts/build_site.py
        ▼
reports/<year>/index.html     （单文件报告）
data/reports.json             （目录页汇总）
index.html                    （年度放映厅）
```

## 原始数据清单

| 文件 | 来源 | 说明 |
| --- | --- | --- |
| `user.json` | `GET /users/{user}` | 画像、注册时间、粉丝数 |
| `contributions.json` | GraphQL `contributionsCollection` | 贡献日历（按天）、各类贡献总数、Top 仓库 |
| `starred_repos_pages.json` | GraphQL `starredRepositories` | 全部 Star（分页），按 Star 时间倒序 |
| `prs_<year>_pages.json` | GraphQL `search is:pr is:merged` | 当年合并的 PR，含增删行数 |
| `contributed_repos_pages.json` | GraphQL `repositoriesContributedTo` | 贡献过的仓库 |
| `user_repos.json` | `GET /users/{user}/repos` | 自有仓库快照（分页） |
| `events_90d.json` | `GET /users/{user}/events` | 近 90 天公开事件，仅用于 best-effort 彩蛋 |

每一年的 `raw/queries/` 下还保留着采集时使用的 `.graphql` 文件，方便审计与重放。

## dataset.json 关键字段

- `meta.year` / `meta.timezone` / `meta.generatedAt`
- `meta.isPartialYear`：是否为“年度进行中”版本
- `meta.asOf`：数据截止日期（完整年份为 `<year>-12-31`）
- `meta.dataProvenance.rawDir`：原始数据目录
- `user.meetGitHub.{asOf,days,yearsApprox}`
- `year.totals.{contributions,commits,prs,issues,reposContributedTo}`
- `year.activity.{activeDays,totalDays,busiestDay,longestStreak,byMonth,patternLabel}`
- `year.stars.{totalInYear,byYear,byMonthInYear,byHourLocalInYear,reposInYear,topStarredReposInYear,firstStarInYear,latestStarInYear}`
- `year.categories.{definitions,starCountsInYear,primaryTrack}`：按 Star 仓库的 topics/description/language 启发式分类
- `year.openSource.{mergedPrs,ossAward,highlights,externalContributedRepos}`
- `year.specialDates.{holidayStars,deepNightPush90d}`

## 已知限制

1. **贡献日历**是日级计数，没有当天完整 commit 列表。
2. **Events API** 只保留最近约 90 天，且公开事件里的 `PushEvent` 不再带 commit 列表，所以深夜彩蛋的 commit 数可能为 0；不属于目标年份的事件会被过滤掉。
3. **Stars/Forks 快照**：`user_repos.json` 是采集时刻的快照，`ownTotal`、`ownStarsTotalSnapshot` 等同理，因此 2025 与 2026 报告的仓库快照可能相同。
4. **私有贡献**：公开 API 看不到未公开的私有贡献。
5. **节假日**：`HOLIDAYS` 表目前覆盖 2024–2026，新一年需要在 `scripts/build_dataset.py` 里补充对应公历日期。
6. **分类**是启发式规则（`CATEGORY_RULES`），不是官方标签；“长尾收藏”为兜底分类，页面上不单独展示。
