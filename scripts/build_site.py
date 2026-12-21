"""Render the yearly reports and the year index from datasets on disk.

The report template is a single-file HTML shell; this script fills the
placeholders, embeds the dataset, and writes the "annual screening room"
catalog that links every year together.
"""

from __future__ import annotations

import argparse
import gzip
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
TEMPLATE = ROOT / "templates" / "report.html"
INDEX_TEMPLATE = ROOT / "templates" / "index.html"

DATASET_PLACEHOLDER = "__DATASET__"
DATASET_ANCHOR = '<script id="dataset" type="application/json">'


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def discover_years() -> list[int]:
    years = []
    for child in REPORTS.iterdir():
        if child.is_dir() and child.name.isdigit() and (child / "dataset.json").exists():
            years.append(int(child.name))
    return sorted(years, reverse=True)


def catalog_entry(year: int, dataset: dict) -> dict:
    y = dataset["year"]
    activity = y["activity"]
    stars = y["stars"]
    oss = y["openSource"]
    cats = y["categories"]

    def star_total() -> int:
        # Archived reports predate the rename to `totalInYear`.
        return int(stars.get("totalInYear", stars.get(f"total{year}", 0)) or 0)

    weeks = []
    for week in y["contributions"].get("calendarWeeks") or []:
        days = [{"d": d["date"], "c": int(d.get("contributionCount") or 0)} for d in week.get("contributionDays") or []]
        if days:
            weeks.append(days)

    return {
        "year": year,
        "href": f"reports/{year}/",
        "login": dataset["user"]["login"],
        "name": dataset["user"].get("name"),
        "identity": dataset["user"].get("identity"),
        "isPartialYear": bool(dataset["meta"].get("isPartialYear")),
        "asOf": dataset["meta"].get("asOf"),
        "generatedAt": dataset["meta"]["generatedAt"],
        "totals": y["totals"],
        "activeDays": activity["activeDays"],
        "totalDays": activity["totalDays"],
        "activeRate": activity.get("activeRate"),
        "longestStreak": activity["longestStreak"],
        "busiestDay": activity["busiestDay"],
        "patternLabel": activity.get("patternLabel"),
        "reposCreated": y["repos"].get("createdInYear"),
        "reposOwn": y["repos"].get("ownTotal"),
        "starsGiven": star_total(),
        "starsAllTime": stars.get("totalAllTime"),
        "ossMergedPrs": oss["mergedPrs"]["total"],
        "ossLines": oss["mergedPrs"]["lines"],
        "ossAward": (oss.get("ossAward") or {}).get("repo"),
        "primaryTrack": cats.get("primaryTrack"),
        "categories": [
            {
                "key": c["key"],
                "label": c["label"],
                "emoji": c["emoji"],
                "count": c.get("count", (cats.get("starCountsInYear") or {}).get(c["key"], 0)),
            }
            for c in cats.get("definitions", [])
            if c.get("key") and c.get("label")
        ][:6],
        "topRepos": [
            {"name": r["name"], "stars": r["stars"], "language": r["language"]}
            for r in (y["repos"].get("topSnapshot") or [])[:3]
        ],
        "weeks": weeks,
        "notes": dataset["meta"]["dataProvenance"]["notes"],
    }


def render_report(year: int, dataset: dict) -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    as_of = dataset["meta"].get("asOf") or f"{year}-12-31"
    page = template.replace("{{YEAR}}", str(year)).replace("{{ASOF}}", as_of)

    payload = json.dumps(dataset, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    block = f'{DATASET_ANCHOR}\n{payload}\n  </script>'
    if DATASET_PLACEHOLDER not in page:
        raise SystemExit(f"report template for {year} lost its {DATASET_PLACEHOLDER} placeholder")
    page = page.replace(DATASET_PLACEHOLDER, block, 1)
    return page


def compress(path: Path) -> None:
    data = path.read_bytes()
    # mtime=0 keeps the output byte-stable so CI diffs stay quiet.
    with path.with_suffix(path.suffix + ".gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as fh:
            fh.write(data)
    try:
        import brotli  # type: ignore

        path.with_suffix(path.suffix + ".br").write_bytes(brotli.compress(data, quality=11))
    except Exception:
        # Brotli is optional; gzip alone is enough for GitHub Pages.
        stale = path.with_suffix(path.suffix + ".br")
        if stale.exists():
            stale.unlink()


def build_reports(years: list[int]) -> list[dict]:
    entries = []
    for year in years:
        dataset = load_json(REPORTS / str(year) / "dataset.json")
        if not dataset:
            continue
        page = render_report(year, dataset)
        out = REPORTS / str(year) / "index.html"
        out.write_text(page, encoding="utf-8", newline="\n")
        compress(out)
        entries.append(catalog_entry(year, dataset))
        print(f"  report {year}: {len(page) / 1024:8.1f} KB")
    return entries


def mini_heatmap(weeks: list[list[dict]]) -> str:
    counts = [day["c"] for week in weeks for day in week]
    peak = max(counts) if counts else 0
    cells = []
    for week in weeks:
        column = []
        for day in week:
            ratio = day["c"] / peak if peak else 0
            level = 0 if day["c"] == 0 else 1 if ratio <= 0.25 else 2 if ratio <= 0.5 else 3 if ratio <= 0.75 else 4
            column.append(f'<i class="hm-cell" data-l="{level}" title="{day["d"]} · {day["c"]}"></i>')
        cells.append(f'<span class="hm-week">{"".join(column)}</span>')
    return f'<div class="hm" aria-hidden="true">{"".join(cells)}</div>'


def render_index(entries: list[dict]) -> str:
    template = INDEX_TEMPLATE.read_text(encoding="utf-8")

    totals = {
        "years": len(entries),
        "contributions": sum(e["totals"]["contributions"] for e in entries),
        "stars": sum(e["starsGiven"] or 0 for e in entries),
        "prs": sum(e["ossMergedPrs"] for e in entries),
        "activeDays": sum(e["activeDays"] for e in entries),
    }
    first_year = min((e["year"] for e in entries), default=None)
    last_year = max((e["year"] for e in entries), default=None)

    cards = []
    for idx, entry in enumerate(entries):
        year = entry["year"]
        partial = (
            f'<span class="tag tag-live"><span class="dot"></span>进行中 · 截至 {html.escape(entry["asOf"] or "")}</span>'
            if entry["isPartialYear"]
            else '<span class="tag tag-final">已完结</span>'
        )
        cats = "".join(
            f'<span class="cat" title="{html.escape(c["label"])}">{c["emoji"]} {html.escape(c["label"])} · {c["count"]}</span>'
            for c in entry["categories"][:4]
        )
        repos = "".join(
            f'<span class="repo">{html.escape(r["name"])}<b>★{r["stars"]}</b></span>'
            for r in entry["topRepos"][:3]
        )
        award = (
            f'<div class="award"><span class="k">年度开源奖</span><span class="v">{html.escape(entry["ossAward"])}</span></div>'
            if entry["ossAward"]
            else '<div class="award is-empty"><span class="k">年度开源奖</span><span class="v">—</span></div>'
        )
        streak = entry["longestStreak"]
        busiest = entry["busiestDay"]
        cards.append(
            f"""
        <a class="year-card" href="{entry["href"]}" style="--i:{idx}" aria-label="{year} 年度报告">
          <div class="card-glow" aria-hidden="true"></div>
          <div class="year-badge">
            <span class="year-num">{year}</span>
            <span class="year-idx">{idx + 1:02d}</span>
          </div>
          <div class="card-main">
            <div class="card-head">
              <h2 class="year-title">{year} <span>年度报告</span></h2>
              {partial}
            </div>
            <p class="year-sub">{html.escape(entry["identity"] or "开发者")}</p>
            <div class="stats">
              <div class="stat"><b>{entry["totals"]["contributions"]}</b><span>贡献</span></div>
              <div class="stat"><b>{entry["activeDays"]}</b><span>活跃天</span></div>
              <div class="stat"><b>{streak["count"]}</b><span>最长连续</span></div>
              <div class="stat"><b>{busiest["count"]}</b><span>最高单日</span></div>
              <div class="stat"><b>{entry["starsGiven"]}</b><span>Star</span></div>
              <div class="stat"><b>{entry["ossMergedPrs"]}</b><span>合并 PR</span></div>
            </div>
            <div class="meta-row">
              {award}
              <div class="repos">{repos}</div>
            </div>
            <div class="cats">{cats}</div>
          </div>
          <div class="card-side">
            {mini_heatmap(entry["weeks"])}
            <div class="heat-legend"><span>少</span><i data-l="0"></i><i data-l="1"></i><i data-l="2"></i><i data-l="3"></i><i data-l="4"></i><span>多</span></div>
            <span class="enter">进入放映 <svg viewBox="0 0 24 24" fill="none"><path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
          </div>
        </a>"""
        )

    next_year = (last_year + 1) if last_year else None
    upcoming = (
        f"""
        <div class="year-card is-upcoming" style="--i:{len(entries)}" aria-label="{next_year} 待上映">
          <div class="year-badge">
            <span class="year-num">{next_year}</span>
            <span class="year-idx">NEXT</span>
          </div>
          <div class="card-main">
            <div class="card-head">
              <h2 class="year-title">{next_year} <span>待上映</span></h2>
              <span class="tag tag-soon">筹备中</span>
            </div>
            <p class="year-sub">新的一年在路上。这一年结束后，用同一个技能重新采集、生成，就会出现在这里。</p>
            <div class="stats is-ghost">
              <div class="stat"><b>—</b><span>贡献</span></div>
              <div class="stat"><b>—</b><span>活跃天</span></div>
              <div class="stat"><b>—</b><span>最长连续</span></div>
              <div class="stat"><b>—</b><span>最高单日</span></div>
              <div class="stat"><b>—</b><span>Star</span></div>
              <div class="stat"><b>—</b><span>合并 PR</span></div>
            </div>
          </div>
          <div class="card-side">
            <div class="hm is-ghost">{'<span class="hm-week">' + '<i class="hm-cell" data-l="0"></i>' * 7 + '</span>' * 53}</div>
            <span class="enter is-muted">敬请期待</span>
          </div>
        </div>"""
        if next_year
        else ""
    )

    rail = "".join(
        f'<a class="rail-dot" href="#y{entry["year"]}" data-year="{entry["year"]}"><span>{entry["year"]}</span></a>'
        for entry in entries
    )

    latest = entries[0] if entries else None
    if latest and latest["isPartialYear"]:
        now_status = (
            '<span class="now-live"><span class="dot" aria-hidden="true"></span>'
            f'年度进行中 · 截至 {html.escape(latest["asOf"] or "")}</span>'
        )
    elif latest:
        now_status = '<span class="now-live is-done"><span class="dot" aria-hidden="true"></span>已完结</span>'
    else:
        now_status = ""
    now_showing = (
        f"""
          <a class="hero-now" href="{latest["href"]}" aria-label="正在热映：{latest["year"]} 年度报告">
            <div class="now-label"><span>Now Showing</span>{now_status}</div>
            <div class="now-year">{latest["year"]}</div>
            <div class="now-sub">{html.escape(latest["identity"] or "开发者")}</div>
            <div class="now-stats">
              <div class="now-stat"><b>{latest["totals"]["contributions"]}</b><span>贡献</span></div>
              <div class="now-stat"><b>{latest["activeDays"]}</b><span>活跃天</span></div>
              <div class="now-stat"><b>{latest["ossMergedPrs"]}</b><span>合并 PR</span></div>
            </div>
            <div class="now-cta"><span>进入放映</span><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" /></svg></div>
          </a>"""
        if latest
        else ""
    )

    page = (
        template.replace("{{CARDS}}", "".join(cards) + upcoming)
        .replace("{{RAIL}}", rail)
        .replace("{{NOW_SHOWING}}", now_showing)
        .replace("{{YEARS}}", str(totals["years"]))
        .replace("{{TOTAL_CONTRIB}}", f"{totals['contributions']:,}")
        .replace("{{TOTAL_STARS}}", f"{totals['stars']:,}")
        .replace("{{TOTAL_PRS}}", f"{totals['prs']:,}")
        .replace("{{TOTAL_DAYS}}", f"{totals['activeDays']:,}")
        .replace("{{SPAN}}", f"{first_year} — {last_year}" if first_year else "—")
        .replace("{{LATEST}}", str(last_year or ""))
    )
    return page


def main() -> None:
    ap = argparse.ArgumentParser(description="Build reports and the year index.")
    ap.add_argument("--no-compress", action="store_true")
    args = ap.parse_args()

    years = discover_years()
    if not years:
        raise SystemExit("no reports/*/dataset.json found")

    print(f"building {len(years)} report(s): {', '.join(map(str, years))}")
    entries = build_reports(years)

    # Derive the catalog timestamp from the datasets so rebuilding is
    # byte-for-byte reproducible (CI checks for a clean diff).
    catalog = {"generatedAt": max(e["generatedAt"] for e in entries), "reports": entries}
    (ROOT / "data" / "reports.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    index = render_index(entries)
    (ROOT / "index.html").write_text(index, encoding="utf-8", newline="\n")
    if not args.no_compress:
        compress(ROOT / "index.html")
    print(f"  index: {len(index) / 1024:8.1f} KB")

    # Keep the report pages' asset path valid when served from reports/<year>/.
    static = REPORTS / "static"
    static.mkdir(parents=True, exist_ok=True)
    print("done")


if __name__ == "__main__":
    main()
