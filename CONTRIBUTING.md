# 贡献指南

这是一个个人年度报告站点，但欢迎提 issue 或 PR 来改进流水线、模板与可访问性。

## 开发环境

- Python 3.11+
- [`gh`](https://cli.github.com/) 并已 `gh auth login`（只在需要重新采集数据时用到）
- 无需安装第三方依赖

```bash
python -m http.server 8080   # 本地预览
python scripts/build_site.py # 重新生成报告与目录
```

## 提交 PR 之前

1. 改了 `templates/`、`scripts/` 或 `reports/<year>/dataset.json` 之后，请运行 `python scripts/build_site.py` 并提交生成的产物。
2. 不要手改 `index.html`、`reports/*/index.html`、`data/reports.json`——它们是构建产物。
3. 不要编造数据：任何数字必须能从 `data/<year>/raw/*.json` 推出来。新增指标时请同时更新 `docs/DATA.md`。
4. 改了页面行为，请至少在桌面宽度（1440×900）与移动宽度（390×844）各验证一次。

## 提交信息

使用 Conventional Commits 风格，例如：

```
feat(report): add 2027 wrapped
fix(template): keep back link visible on mobile
docs: document dataset contract
```

## 新增一年

见 [README](README.md#每年生成新报告)。核心命令：

```bash
python scripts/generate.py --year 2027
```

如果是年中生成“进行中”版本，加 `--as-of YYYY-MM-DD`。

## 问题反馈

- 数据有误：请指出年份、指标与原始文件，方便核对。
- 页面问题：请附浏览器、视口大小与截图。
