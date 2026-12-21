# 开发指南

面向想改模板、加年份或本地复现的开发者。只读介绍请看根目录 [README](../README.md)。

## 本地预览

```bash
python -m http.server 8080
# 打开 http://localhost:8080/
```

不需要安装任何依赖；预览只依赖 Python 标准库。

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

## 生成 / 重建

前置条件：安装并登录 [`gh`](https://cli.github.com/)（`gh auth status` 正常），Python 3.11+。

```bash
python scripts/generate.py --year 2027                         # 完整的一年
python scripts/generate.py --year 2026 --as-of 2026-12-21      # 年度进行中
python scripts/generate.py --year 2026 --skip-collect          # 复用 data/2026/raw，只重建
```

也可以单步执行：

```bash
python scripts/collect.py --year 2027 --user Siborne
python scripts/build_dataset.py --year 2027
python scripts/build_site.py
```

`build_site.py` 同时生成 `.gz` / `.br` 预压缩副本；它们已被 `.gitignore` 忽略（GitHub Pages 会自行压缩），CI 只检查 `index.html`、`reports/` 与 `data/reports.json` 是否为最新构建产物。

## 改模板时注意

- `templates/report.html` 是年份无关的：`{{YEAR}}`、`{{ASOF}}` 和 `__DATASET__` 三个占位符由 `build_site.py` 替换。
- 模板读取的 dataset 字段是 `*InYear` 系列（`totalInYear`、`byMonthInYear`、`byHourLocalInYear`、`reposInYear`、`topStarredReposInYear`、`firstStarInYear`、`latestStarInYear`、`starCountsInYear`、`discoveries.*.countInYear`），改字段名时两边要一起改。
- 改完运行 `python scripts/build_site.py`，并至少验证桌面（1440×900）与移动（390×844）两种视口。

## 数据口径

见 [`docs/DATA.md`](DATA.md)。

## 部署

推送到 `main` 后，`.github/workflows/pages.yml` 会重建并部署到 GitHub Pages；当前线上地址是 <https://siborne.top/annual-report/>（自定义域名已在 Pages 中配置）。站内全部是相对链接，换域名或换子路径不需要重新构建。
