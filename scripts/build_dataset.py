"""Turn saved raw GitHub JSON into the dataset the report template renders.

Only reads files written by `scripts/collect.py`; every derived number can be
traced back to one of them. Missing inputs degrade to empty values, never to
invented ones.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from collections import Counter, defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]

CATEGORY_DEFINITIONS = [
    {"key": "mcp", "label": "MCP / 协议栈", "emoji": "🧩", "color": "#7aa7ff", "description": "工具调用协议、clients/servers、上下文连接器"},
    {"key": "rag", "label": "RAG / 向量检索", "emoji": "🧲", "color": "#45f7c7", "description": "embeddings、semantic search、vector DB"},
    {"key": "agents", "label": "Agent / 工具调用", "emoji": "🦾", "color": "#bc8cff", "description": "agent frameworks、tool calling、workflow"},
    {"key": "llm", "label": "LLM / 模型与推理", "emoji": "🧬", "color": "#ff4fd8", "description": "LLM、transformers、推理与应用"},
    {"key": "speech", "label": "语音 / 多媒体", "emoji": "🎙️", "color": "#58a6ff", "description": "ASR/TTS、screen capture、媒体处理"},
    {"key": "db", "label": "数据库 / 查询引擎", "emoji": "🗄️", "color": "#ffcc66", "description": "SQL/OLAP/存储/索引/查询优化"},
    {"key": "selfhosted", "label": "Self-hosted / 个人云", "emoji": "🏠", "color": "#3fb950", "description": "自托管应用、NAS、个人服务"},
    {"key": "windows", "label": "Windows / 系统工具", "emoji": "🪟", "color": "#7aa7ff", "description": "Windows/Office、PowerShell、系统小工具"},
    {"key": "terminal", "label": "终端 / 编辑器", "emoji": "⌨️", "color": "#c48bff", "description": "CLI、terminal、neovim、效率工具"},
    {"key": "desktop", "label": "桌面 / 跨端客户端", "emoji": "🖥️", "color": "#7cf7ff", "description": "Tauri、跨平台、应用层体验"},
    {"key": "web", "label": "Web / 前端", "emoji": "🕸️", "color": "#d29922", "description": "TypeScript、UI、Web frameworks"},
    {"key": "devops", "label": "DevOps / 可观测性", "emoji": "🛰️", "color": "#22c55e", "description": "CI/CD、容器、监控、基础设施"},
    {"key": "security", "label": "安全 / 逆向", "emoji": "🛡️", "color": "#ff5b5b", "description": "security、CTF、reverse engineering"},
    {"key": "systems", "label": "系统 / Runtime / 性能", "emoji": "🧠", "color": "#45f7c7", "description": "Rust/C/C++/Zig、异步、WASM、编译与性能"},
    {"key": "learning", "label": "学习资料 / Awesome", "emoji": "📚", "color": "#58a6ff", "description": "教程、手册、awesome lists、from-scratch"},
    {"key": "misc", "label": "长尾收藏", "emoji": "🧷", "color": "#8b949e", "description": "难以归类，但值得收藏的项目"},
]

# Mirrors CAT_RULES in the report template: (topic weight, word weight).
CATEGORY_RULES = {
    "mcp": (["mcp", "claude-code", "codex", "model-context-protocol"], ["model context protocol", "mcp"], 9, 4),
    "rag": (["rag", "embeddings", "vector-search", "semantic-search", "vector-database", "similarity-search", "nearest-neighbor-search", "pgvector"], ["retrieval", "embedding", "vector search", "semantic search", "similarity search", "pgvector"], 7, 3),
    "agents": (["agent", "agents", "agentic-ai", "tool-calling", "function-calling", "vibe-coding", "workflow"], ["agent", "tool calling", "function calling", "assistant", "autonomous"], 6, 2),
    "llm": (["llm", "llms", "chatgpt", "gpt", "llama", "qwen", "deepseek", "generative-ai", "artificial-intelligence", "machine-learning", "transformers", "pytorch", "openai", "claude", "anthropic", "gemini", "grok"], ["llm", "large language model", "transformer", "openai", "anthropic", "claude", "deepseek", "qwen", "llama", "chatgpt"], 5, 2),
    "speech": (["tts", "asr", "whisper", "screen-capture", "audio", "video"], ["speech", "audio", "tts", "asr", "whisper", "screen capture", "video"], 7, 3),
    "db": (["database", "sql", "olap", "analytics", "storage", "index", "indexing", "postgres", "postgresql", "mysql", "sqlite", "clickhouse", "duckdb", "datafusion", "arrow", "parquet"], ["database", "sql", "olap", "query", "postgres", "mysql", "sqlite", "clickhouse", "duckdb", "datafusion", "arrow", "parquet"], 6, 2),
    "selfhosted": (["self-hosted", "homelab", "gallery", "backup-tool"], ["self-hosted", "self hosted", "homelab", "photo", "photos", "gallery", "backup", "server"], 6, 2),
    "windows": (["windows", "office", "kms", "hwid", "powershell"], ["windows", "office", "activation", "kms", "hwid", "powershell"], 7, 2),
    "terminal": (["cli", "terminal", "tmux", "neovim", "vim", "vscode", "zed", "git", "productivity", "automation", "devtools", "workflow", "shell"], ["cli", "terminal", "tmux", "neovim", "vim", "shell", "command line"], 5, 2),
    "desktop": (["tauri", "cross-platform", "desktop", "mobile-app", "macos", "browser"], ["tauri", "desktop", "cross-platform", "app"], 5, 2),
    "web": (["frontend", "web", "browser", "nextjs", "react", "vue", "svelte", "sveltekit", "ui", "ux", "typescript", "nodejs"], ["frontend", "browser", "next.js", "svelte", "react", "vue", "ui", "ux"], 4, 2),
    "devops": (["kubernetes", "docker", "devops", "ci", "cd", "github-actions", "observability", "monitoring", "metrics"], ["kubernetes", "docker", "devops", "github actions", "observability", "monitoring", "metrics"], 6, 2),
    "security": (["security", "ctf", "reverse-engineering", "malware", "cryptography", "vulnerability"], ["security", "ctf", "exploit", "reverse", "malware", "vulnerability", "cryptography"], 7, 2),
    "systems": (["async", "wasm", "webassembly", "linux", "runtime", "compiler", "networking", "benchmark", "simd", "avx512", "high-performance", "cuda"], ["runtime", "compiler", "kernel", "async", "wasm", "webassembly", "benchmark", "simd", "avx", "cuda", "proxy"], 3, 1),
    "learning": (["tutorial", "from-scratch", "awesome", "book", "roadmap", "open-source"], ["from scratch", "tutorial", "awesome", "handbook", "cookbook", "guide", "paper"], 4, 2),
}
LANGUAGE_WEIGHTS = {"systems": {"Rust": 3, "C++": 2, "C": 2, "Zig": 2, "Go": 1}}

# Chinese public holidays (lunar dates resolved per year). Only days that
# actually carry a Star are reported, so a missing year is harmless.
HOLIDAYS = {
    2024: [("new_year", "元旦", "2024-01-01"), ("spring_festival", "春节", "2024-02-10"), ("labor_day", "劳动节", "2024-05-01"), ("dragon_boat", "端午节", "2024-06-10"), ("qixi", "七夕", "2024-08-10"), ("mid_autumn", "中秋节", "2024-09-17"), ("national_day", "国庆节", "2024-10-01")],
    2025: [("new_year", "元旦", "2025-01-01"), ("spring_festival", "春节", "2025-01-29"), ("labor_day", "劳动节", "2025-05-01"), ("dragon_boat", "端午节", "2025-05-31"), ("qixi", "七夕", "2025-08-29"), ("mid_autumn", "中秋节", "2025-10-06"), ("national_day", "国庆节", "2025-10-01")],
    2026: [("new_year", "元旦", "2026-01-01"), ("spring_festival", "春节", "2026-02-17"), ("labor_day", "劳动节", "2026-05-01"), ("dragon_boat", "端午节", "2026-06-19"), ("qixi", "七夕", "2026-08-19"), ("mid_autumn", "中秋节", "2026-09-25"), ("national_day", "国庆节", "2026-10-01")],
}


def load(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def parse_ts(value: str) -> dt.datetime | None:
    if not value:
        return None
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def flatten_starred(pages: list) -> list[dict]:
    edges = []
    for page in pages:
        chunk = (((page.get("data") or {}).get("user") or {}).get("starredRepositories") or {}).get("edges") or []
        edges.extend(e for e in chunk if e and e.get("node"))
    return edges


def flatten_prs(pages: list) -> list[dict]:
    nodes = []
    for page in pages:
        chunk = ((page.get("data") or {}).get("search") or {}).get("nodes") or []
        nodes.extend(n for n in chunk if n)
    return nodes


def classify(name: str, description: str, language: str, topics: list[str]) -> str:
    text = " ".join([name or "", description or "", language or "", " ".join(topics or [])]).lower()
    topic_set = {str(t).lower() for t in (topics or [])}
    best_key, best_score = "misc", 0
    for key, (rule_topics, rule_words, topic_weight, word_weight) in CATEGORY_RULES.items():
        score = sum(topic_weight for t in rule_topics if t in topic_set)
        score += sum(word_weight for w in rule_words if w and w in text)
        score += LANGUAGE_WEIGHTS.get(key, {}).get(language or "", 0)
        if score > best_score:
            best_key, best_score = key, score
    return best_key


def streaks(days: list[dict]) -> list[dict]:
    runs, current = [], []
    for day in days:
        if day["count"] > 0:
            current.append(day)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    return runs


def build(year: int, raw_dir: Path, tz: ZoneInfo, as_of: str | None) -> dict:
    user_raw = load(raw_dir / "user.json", {}) or {}
    contrib = ((load(raw_dir / "contributions.json", {}) or {}).get("data") or {}).get("user", {}).get("contributionsCollection", {})
    calendar = contrib.get("contributionCalendar") or {}
    weeks = calendar.get("weeks") or []

    days = []
    for week in weeks:
        for day in week.get("contributionDays") or []:
            days.append({"date": day["date"], "count": int(day.get("contributionCount") or 0), "weekday": int(day.get("weekday") or 0)})
    days.sort(key=lambda d: d["date"])
    days = [d for d in days if d["date"].startswith(str(year))]
    if as_of:
        days = [d for d in days if d["date"] <= as_of]

    login = user_raw.get("login") or ""
    login_lower = login.lower()
    year_end = as_of or f"{year}-12-31"

    by_month = defaultdict(lambda: {"contributions": 0, "activeDays": 0})
    for day in days:
        bucket = by_month[day["date"][:7]]
        bucket["contributions"] += day["count"]
        bucket["activeDays"] += 1 if day["count"] > 0 else 0

    active_days = sum(1 for d in days if d["count"] > 0)
    total_days = len(days)
    weekday_sums = [0] * 7
    for day in days:
        weekday_sums[day["weekday"]] += day["count"]
    weekend = weekday_sums[5] + weekday_sums[6]
    total_contrib = sum(d["count"] for d in days)
    weekend_ratio = round(weekend / total_contrib, 3) if total_contrib else 0.0
    runs = streaks(days)
    longest = max(runs, key=len) if runs else []
    busiest = max(days, key=lambda d: d["count"]) if days else {"date": None, "count": 0, "weekday": 0}
    top_days = sorted(days, key=lambda d: -d["count"])[:8]
    most_active_month = max(by_month.items(), key=lambda kv: kv[1]["contributions"])[0] if by_month else None

    if weekend_ratio >= 0.4:
        pattern = "周末战士"
    elif weekend_ratio <= 0.15:
        pattern = "工作日选手"
    else:
        pattern = "均衡输出"

    star_edges = flatten_starred(load(raw_dir / "starred_repos_pages.json", []) or [])
    star_repos = []
    for edge in star_edges:
        node = edge.get("node") or {}
        star_repos.append({
            "starredAt": edge.get("starredAt"),
            "nameWithOwner": node.get("nameWithOwner"),
            "url": node.get("url"),
            "description": node.get("description") or "",
            "stars": int(node.get("stargazerCount") or 0),
            "forks": int(node.get("forkCount") or 0),
            "language": (node.get("primaryLanguage") or {}).get("name"),
            "topics": [((t.get("topic") or {}).get("name")) for t in ((node.get("repositoryTopics") or {}).get("nodes") or []) if (t.get("topic") or {}).get("name")],
            "owner": (node.get("owner") or {}).get("login"),
        })
    star_repos = [s for s in star_repos if s["starredAt"] and s["nameWithOwner"]]
    star_repos.sort(key=lambda s: s["starredAt"], reverse=True)
    stars_year = [s for s in star_repos if s["starredAt"].startswith(f"{year}-")]
    stars_before = [s for s in star_repos if not s["starredAt"].startswith(f"{year}-")]

    stars_by_year = Counter(s["starredAt"][:4] for s in star_repos)
    by_month_stars = []
    for month in [f"{year}-{m:02d}" for m in range(1, 13)]:
        events = sorted([s for s in stars_year if s["starredAt"].startswith(month)], key=lambda s: s["starredAt"])
        top = max(events, key=lambda s: s["stars"]) if events else None
        by_month_stars.append({
            "month": month,
            "count": len(events),
            "topRepo": {"nameWithOwner": top["nameWithOwner"], "stars": top["stars"], "url": top["url"]} if top else None,
            "repos": [{"nameWithOwner": e["nameWithOwner"], "stars": e["stars"], "url": e["url"]} for e in sorted(events, key=lambda s: -s["stars"])[:6]],
            "events": [{"starredAt": e["starredAt"], "nameWithOwner": e["nameWithOwner"], "stars": e["stars"], "url": e["url"]} for e in events],
        })

    hour_counts = [0] * 24
    for star in stars_year:
        moment = parse_ts(star["starredAt"])
        if moment:
            hour_counts[moment.astimezone(tz).hour] += 1

    topic_counts_year = Counter(t for s in stars_year for t in s["topics"])
    topic_counts_before = Counter(t for s in stars_before for t in s["topics"])
    new_topics = [
        {"topic": t, "countInYear": c, "countBefore": 0}
        for t, c in topic_counts_year.most_common()
        if topic_counts_before.get(t, 0) == 0 and c >= 2
    ][:10]
    rising = []
    for t, c in topic_counts_year.most_common():
        before = topic_counts_before.get(t, 0)
        if before and c >= 2 and c / before >= 1.5:
            rising.append({"topic": t, "countInYear": c, "countBefore": before, "ratio": round(c / before, 2)})
    rising = sorted(rising, key=lambda x: -x["ratio"])[:8]

    lang_year = Counter(s["language"] for s in stars_year if s["language"])
    lang_before = Counter(s["language"] for s in stars_before if s["language"])
    new_languages = [
        {"language": lang, "countInYear": c, "countBefore": 0}
        for lang, c in lang_year.most_common()
        if lang_before.get(lang, 0) == 0 and c >= 2
    ][:6]

    repos = [r for r in (load(raw_dir / "user_repos.json", []) or []) if isinstance(r, dict)]
    own = [r for r in repos if not r.get("fork")]
    created_by_year = Counter(r["created_at"][:4] for r in own if r.get("created_at"))
    created_in_year = sum(1 for r in own if (r.get("created_at") or "").startswith(str(year)))
    top_snapshot = sorted(own, key=lambda r: -int(r.get("stargazers_count") or 0))[:10]

    pr_nodes = flatten_prs(load(raw_dir / f"prs_{year}_pages.json", []) or [])
    external_prs = [
        pr for pr in pr_nodes
        if ((pr.get("repository") or {}).get("owner") or {}).get("login", "").lower() != login_lower
    ]
    pr_by_repo = defaultdict(lambda: {"count": 0, "additions": 0, "deletions": 0, "repo": None})
    for pr in external_prs:
        repo = pr.get("repository") or {}
        name = repo.get("nameWithOwner")
        if not name:
            continue
        rec = pr_by_repo[name]
        rec["repo"] = repo
        rec["count"] += 1
        rec["additions"] += int(pr.get("additions") or 0)
        rec["deletions"] += int(pr.get("deletions") or 0)

    oss_award = None
    if pr_by_repo:
        name, rec = max(pr_by_repo.items(), key=lambda kv: (kv[1]["count"], kv[1]["additions"] + kv[1]["deletions"]))
        oss_award = {
            "repo": name,
            "count": rec["count"],
            "lines": rec["additions"] + rec["deletions"],
            "add": rec["additions"],
            "del": rec["deletions"],
        }

    def pr_view(pr: dict) -> dict:
        repo = pr.get("repository") or {}
        return {
            "title": pr.get("title") or "",
            "url": pr.get("url") or "",
            "createdAt": pr.get("createdAt"),
            "mergedAt": pr.get("mergedAt"),
            "additions": int(pr.get("additions") or 0),
            "deletions": int(pr.get("deletions") or 0),
            "repo": repo.get("nameWithOwner"),
            "repoStars": int(repo.get("stargazerCount") or 0),
            "repoLanguage": (repo.get("primaryLanguage") or {}).get("name"),
            "repoTopics": [((t.get("topic") or {}).get("name")) for t in ((repo.get("repositoryTopics") or {}).get("nodes") or []) if (t.get("topic") or {}).get("name")],
        }

    sorted_prs = sorted(pr_nodes, key=lambda p: p.get("mergedAt") or "", reverse=True)
    merged_total = len(pr_nodes)
    additions = sum(int(p.get("additions") or 0) for p in pr_nodes)
    deletions = sum(int(p.get("deletions") or 0) for p in pr_nodes)

    external_repos = []
    seen_repos = set()
    for pr in sorted_prs:
        repo = pr.get("repository") or {}
        name = repo.get("nameWithOwner")
        if name and name not in seen_repos and ((repo.get("owner") or {}).get("login", "").lower() != login_lower):
            seen_repos.add(name)
            external_repos.append({
                "nameWithOwner": name,
                "stars": int(repo.get("stargazerCount") or 0),
                "language": (repo.get("primaryLanguage") or {}).get("name"),
                "topics": [((t.get("topic") or {}).get("name")) for t in ((repo.get("repositoryTopics") or {}).get("nodes") or []) if (t.get("topic") or {}).get("name")],
                "owner": (repo.get("owner") or {}).get("login"),
            })

    commit_repos = [
        {"nameWithOwner": (r.get("repository") or {}).get("nameWithOwner"), "count": int((r.get("contributions") or {}).get("totalCount") or 0)}
        for r in (contrib.get("commitContributionsByRepository") or [])
        if (r.get("repository") or {}).get("nameWithOwner")
    ]
    pr_repos = [
        {"nameWithOwner": (r.get("repository") or {}).get("nameWithOwner"), "count": int((r.get("contributions") or {}).get("totalCount") or 0)}
        for r in (contrib.get("pullRequestContributionsByRepository") or [])
        if (r.get("repository") or {}).get("nameWithOwner")
    ]
    issue_repos = [
        {"nameWithOwner": (r.get("repository") or {}).get("nameWithOwner"), "count": int((r.get("contributions") or {}).get("totalCount") or 0)}
        for r in (contrib.get("issueContributionsByRepository") or [])
        if (r.get("repository") or {}).get("nameWithOwner")
    ]
    commit_repos.sort(key=lambda r: -r["count"])
    pr_repos.sort(key=lambda r: -r["count"])
    issue_repos.sort(key=lambda r: -r["count"])

    starred_by_month = defaultdict(list)
    for star in stars_year:
        starred_by_month[star["starredAt"][:10]].append(star)
    holiday_stars = []
    for key, label, date in HOLIDAYS.get(year, []):
        hits = starred_by_month.get(date, [])
        if hits:
            holiday_stars.append({
                "key": key,
                "label": label,
                "date": date,
                "count": len(hits),
                "repos": [{"nameWithOwner": h["nameWithOwner"], "stars": h["stars"], "language": h["language"], "url": h["url"]} for h in sorted(hits, key=lambda s: -s["stars"])[:6]],
            })

    deep_night = None
    events = load(raw_dir / "events_90d.json", []) or []
    for event in events:
        if event.get("type") != "PushEvent":
            continue
        moment = parse_ts(event.get("created_at") or "")
        if not moment:
            continue
        local = moment.astimezone(tz)
        if local.year != year or (as_of and local.date().isoformat() > as_of):
            continue
        if local.hour < 4:
            commits = (event.get("payload") or {}).get("commits") or []
            deep_night = {
                "localTime": local.isoformat(),
                "repo": (event.get("repo") or {}).get("name"),
                "commitCount": len(commits) or int((event.get("payload") or {}).get("size") or 0),
                "sampleMessages": [c.get("message") for c in commits[:3] if c.get("message")],
            }
            break

    categories = []
    for definition in CATEGORY_DEFINITIONS:
        if definition["key"] == "misc":
            continue
        members = [s for s in stars_year if classify(s["nameWithOwner"], s["description"], s["language"], s["topics"]) == definition["key"]]
        if members:
            categories.append({
                **definition,
                "count": len(members),
                "totalStars": sum(s["stars"] for s in members),
                "repos": [
                    {"nameWithOwner": s["nameWithOwner"], "stars": s["stars"], "language": s["language"], "url": s["url"]}
                    for s in sorted(members, key=lambda s: -s["stars"])[:12]
                ],
            })
    categories.sort(key=lambda c: (-c["count"], -c["totalStars"]))
    star_counts = {c["key"]: c["count"] for c in categories}
    radar = {c["key"]: min(100, round(c["count"] / max(1, max(star_counts.values())) * 100)) for c in categories}

    pr_categories = Counter()
    pr_lines_categories = Counter()
    for pr in external_prs:
        repo = pr.get("repository") or {}
        key = classify(repo.get("nameWithOwner") or "", "", (repo.get("primaryLanguage") or {}).get("name") or "", [((t.get("topic") or {}).get("name")) for t in ((repo.get("repositoryTopics") or {}).get("nodes") or [])])
        pr_categories[key] += 1
        pr_lines_categories[key] += int(pr.get("additions") or 0) + int(pr.get("deletions") or 0)

    created = parse_ts(user_raw.get("created_at") or "")
    as_of_date = dt.date.fromisoformat(year_end)
    meet_days = (as_of_date - created.date()).days if created else None

    first_star = min(star_repos, key=lambda s: s["starredAt"]) if star_repos else None
    first_repo = min(own, key=lambda r: r.get("created_at") or "9999") if own else None

    notes = [
        "所有数值来自 gh api 的原始 JSON（仓库内已保存），页面仅做统计与可视化。",
        f"GitHub Events API 仅保留近 90 天；深夜提交彩蛋为 best-effort（截至 {year_end}）。",
        "仓库收到的 Stars/Forks 为当前快照，不代表当年新增。",
    ]
    if as_of:
        notes.insert(0, f"这是 {year} 年的进行中版本，数据截止 {as_of}（非完整自然年）。")

    return {
        "meta": {
            "year": year,
            "timezone": str(tz),
            "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
            "asOf": as_of,
            "isPartialYear": bool(as_of),
            "dataProvenance": {"rawDir": f"data/{year}/raw", "notes": notes},
        },
        "user": {
            "login": login,
            "name": user_raw.get("name"),
            "avatarUrl": "../static/avatar.jpg",
            "createdAt": user_raw.get("created_at"),
            "followers": int(user_raw.get("followers") or 0),
            "following": int(user_raw.get("following") or 0),
            "meetGitHub": {"asOf": year_end, "days": meet_days, "yearsApprox": round(meet_days / 365.25, 1) if meet_days is not None else None},
            "firstRepo": {"name": (first_repo or {}).get("name"), "createdAt": (first_repo or {}).get("created_at")},
            "firstStarEver": {"starredAt": (first_star or {}).get("starredAt"), "repo": (first_star or {}).get("nameWithOwner"), "url": (first_star or {}).get("url")},
            "identity": user_raw.get("bio") or "",
        },
        "year": {
            "totals": {
                "contributions": int(calendar.get("totalContributions") or 0),
                "commits": int(contrib.get("totalCommitContributions") or 0),
                "prs": int(contrib.get("totalPullRequestContributions") or 0),
                "issues": int(contrib.get("totalIssueContributions") or 0),
                "reposContributedTo": len({r["nameWithOwner"] for r in commit_repos} | {r["nameWithOwner"] for r in pr_repos} | {r["nameWithOwner"] for r in issue_repos}),
            },
            "activity": {
                "totalDays": total_days,
                "activeDays": active_days,
                "inactiveDays": total_days - active_days,
                "activeRate": round(active_days / total_days, 3) if total_days else 0,
                "busiestDay": busiest,
                "topDays": top_days,
                "longestStreak": {
                    "count": len(longest),
                    "start": longest[0]["date"] if longest else None,
                    "end": longest[-1]["date"] if longest else None,
                },
                "weekdaySums": weekday_sums,
                "weekendRatio": weekend_ratio,
                "patternLabel": pattern,
                "mostActiveMonth": most_active_month,
                "byMonth": [
                    {"month": month, "contributions": data["contributions"], "activeDays": data["activeDays"]}
                    for month, data in sorted(by_month.items())
                ],
            },
            "repos": {
                "total": len(repos),
                "ownTotal": len(own),
                "createdByYear": dict(sorted(created_by_year.items())),
                "createdInYear": created_in_year,
                "ownStarsTotalSnapshot": sum(int(r.get("stargazers_count") or 0) for r in own),
                "ownForksTotalSnapshot": sum(int(r.get("forks_count") or 0) for r in own),
                "topSnapshot": [
                    {"name": r.get("name"), "stars": int(r.get("stargazers_count") or 0), "forks": int(r.get("forks_count") or 0), "language": r.get("language"), "createdAt": r.get("created_at"), "url": r.get("html_url")}
                    for r in top_snapshot
                ],
            },
            "contributions": {
                "calendarWeeks": weeks,
                "topCommitRepos": commit_repos,
                "topPrRepos": pr_repos,
                "topIssueRepos": issue_repos,
                "focusProject": commit_repos[0] if commit_repos else None,
            },
            "stars": {
                "totalInYear": len(stars_year),
                "totalAllTime": len(star_repos),
                "reposInYear": [{"nameWithOwner": s["nameWithOwner"], "description": s["description"], "language": s["language"], "topics": s["topics"], "stars": s["stars"], "forks": s["forks"], "starredAt": s["starredAt"], "url": s["url"]} for s in stars_year],
                "byYear": dict(sorted(stars_by_year.items())),
                "byMonthInYear": by_month_stars,
                "byHourLocalInYear": hour_counts,
                "topLanguagesInYear": [{"name": k, "count": v} for k, v in lang_year.most_common(12)],
                "topTopicsInYear": [{"name": k, "count": v} for k, v in topic_counts_year.most_common(24)],
                "topStarredReposInYear": [
                    {"nameWithOwner": s["nameWithOwner"], "stars": s["stars"], "language": s["language"], "starredAt": s["starredAt"], "url": s["url"]}
                    for s in sorted(stars_year, key=lambda s: -s["stars"])[:20]
                ],
                "firstStarInYear": {"starredAt": min((s["starredAt"] for s in stars_year), default=None), "repo": min(stars_year, key=lambda s: s["starredAt"])["nameWithOwner"] if stars_year else None, "url": min(stars_year, key=lambda s: s["starredAt"])["url"] if stars_year else None},
                "latestStarInYear": {"starredAt": max((s["starredAt"] for s in stars_year), default=None), "repo": max(stars_year, key=lambda s: s["starredAt"])["nameWithOwner"] if stars_year else None, "url": max(stars_year, key=lambda s: s["starredAt"])["url"] if stars_year else None},
            },
            "discoveries": {"newTopics": new_topics, "risingTopics": rising, "newLanguages": new_languages},
            "categories": {
                "definitions": categories,
                "starCountsInYear": star_counts,
                "radar": radar,
                "primaryTrack": categories[0]["key"] if categories else "misc",
                "prCountsByCategory": dict(pr_categories),
                "prLinesByCategory": dict(pr_lines_categories),
            },
            "openSource": {
                "mergedPrs": {"total": merged_total, "additions": additions, "deletions": deletions, "lines": additions + deletions},
                "ossAward": oss_award,
                "biggestPr": pr_view(max(pr_nodes, key=lambda p: int(p.get("additions") or 0) + int(p.get("deletions") or 0))) if pr_nodes else None,
                "latestPrCreated": pr_view(sorted_prs[0]) if sorted_prs else None,
                "highlights": [pr_view(p) for p in sorted(pr_nodes, key=lambda p: int(p.get("additions") or 0) + int(p.get("deletions") or 0), reverse=True)[:8]],
                "externalContributedRepos": external_repos[:12],
            },
            "specialDates": {"holidayStars": holiday_stars, "deepNightPush90d": deep_night},
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Build dataset.json from saved raw GitHub data.")
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--raw", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--tz", default="Asia/Shanghai")
    ap.add_argument("--as-of", default=None, help="mark a partial year, e.g. 2026-12-21")
    args = ap.parse_args()

    raw_dir = Path(args.raw) if args.raw else ROOT / "data" / str(args.year) / "raw"
    out_path = Path(args.out) if args.out else ROOT / "reports" / str(args.year) / "dataset.json"
    dataset = build(args.year, raw_dir, ZoneInfo(args.tz), args.as_of)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    try:
        shown = out_path.resolve().relative_to(ROOT)
    except ValueError:
        shown = out_path
    print(f"wrote {shown}")


if __name__ == "__main__":
    main()
