# 安全策略

## 支持的版本

本项目是一个静态站点，没有服务端。安全修复只针对最新提交（`main` 分支）以及由它构建出的线上页面。

## 报告漏洞

请**不要**在公开 issue 里披露安全问题。请通过 GitHub 的私密漏洞报告提交：

<https://github.com/Siborne/annual-report/security/advisories/new>

报告时请尽量附上：

- 受影响的页面或文件（例如 `reports/2026/index.html`、`scripts/collect.py`）
- 复现步骤或 PoC
- 影响范围判断（例如 XSS、敏感信息泄露、链接注入、供应链）

一般会在 72 小时内确认收到，并在修复发布后致谢（如你愿意）。

## 范围

在范围内：

- 仓库内的脚本（`scripts/`）与模板（`templates/`）
- 页面可能被注入的路径：嵌入到 HTML 的数据、外部链接的 `href`、事件处理
- 构建/部署流程（`.github/workflows/`）的权限与密钥处理

不在范围内：

- GitHub 本身或 GitHub API 的漏洞
- 第三方资源（SoundCloud 播放器、头像 CDN）的可用性或隐私策略
- 对公开 GitHub 数据准确性的争议（请走普通 issue）

## 本项目的数据与密钥约定

- 仓库中**不会**提交任何 token、cookie 或 `.env`。`gh` 的登录态只存在本机。
- GitHub Action 只使用仓库自带的 `GITHUB_TOKEN` 构建静态文件，不需要额外密钥。
- `data/<year>/raw/` 里保存的是公开 API 的响应，不包含私有贡献或私有仓库信息。
- 页面不加载任何必须成功的外部脚本；核心导航与渲染在离线状态下可用。
- 页面通过 `innerHTML` 渲染部分数据（仓库名、PR 标题、topic 等）。这些内容来自 GitHub 公共 API，正常视为可信；如果你把采集对象改成不可信来源，请先在 `scripts/build_dataset.py` 里做转义。
