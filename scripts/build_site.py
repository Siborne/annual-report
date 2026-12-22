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
EDITIONS = ROOT / "editions"
TEMPLATE = ROOT / "templates" / "report.html"
INDEX_TEMPLATE = ROOT / "templates" / "index.html"
THEMES = ROOT / "templates" / "themes"

DATASET_PLACEHOLDER = "__DATASET__"
DATASET_ANCHOR = '<script id="dataset" type="application/json">'
EDITION_PLACEHOLDER = "__EDITION__"
EDITION_ANCHOR = '<script id="edition" type="application/json">'

DEFAULT_EDITION = {
    "themeKey": "default",
    "editionLabel": "ANNUAL EDITION",
    "title": "年度记录",
    "deck": "把这一年的贡献、收藏与开源投入整理成一份可核验的年度档案。",
    "statement": "数字会留下时间的形状。",
    "bridge": "这一版使用通用年度编排；补充 editions/<year>.json 后，页面会获得专属主题与年度背景。",
    "coverMarks": ["CREATE", "STAR", "SHIP"],
    "palette": {
        "bg": "#141513",
        "bgAlt": "#1b1d19",
        "ink": "#f0eee4",
        "muted": "#b7b4aa",
        "line": "#3d4039",
        "surface": "#1b1e1a",
        "surfaceAlt": "#242720",
        "accent": "#ec5636",
        "accent2": "#a0ca70",
        "ok": "#a0ca70",
    },
    "hotspots": [],
}


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_edition(year: int) -> dict:
    edition = load_json(EDITIONS / f"{year}.json", {})
    merged = {**DEFAULT_EDITION, **(edition or {})}
    merged["palette"] = {**DEFAULT_EDITION["palette"], **(merged.get("palette") or {})}
    hotspots = []
    for idx, item in enumerate(merged.get("hotspots") or [], start=1):
        missing = [key for key in ("date", "title", "sourceLabel", "url") if not item.get(key)]
        if missing:
            raise ValueError(f"edition {year} hotspot #{idx} is missing: {', '.join(missing)}")
        hotspots.append(item)
    merged["hotspots"] = hotspots
    merged["coverMarks"] = [str(mark) for mark in (merged.get("coverMarks") or [])][:4]
    merged["year"] = year
    return merged


def hex_to_rgb(value: str) -> str:
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in value):
        raise ValueError(f"invalid edition color: #{value}")
    return " ".join(str(int(value[i : i + 2], 16)) for i in (0, 2, 4))


def edition_tokens(edition: dict) -> str:
    palette = edition["palette"]
    tokens = []
    names = {
        "bg": "--edition-bg",
        "bgAlt": "--edition-bg-alt",
        "ink": "--edition-ink",
        "muted": "--edition-muted",
        "line": "--edition-line",
        "surface": "--edition-surface",
        "surfaceAlt": "--edition-surface-alt",
        "accent": "--edition-accent",
        "accent2": "--edition-accent2",
        "ok": "--edition-ok",
    }
    for key, css_name in names.items():
        tokens.append(f"{css_name}:{palette[key]};")
    tokens.append(f"--ink-rgb:{hex_to_rgb(palette['ink'])};")
    tokens.append(f"--accent-rgb:{hex_to_rgb(palette['accent'])};")
    tokens.append(f"--accent-2-rgb:{hex_to_rgb(palette['accent2'])};")
    return ":root{" + "".join(tokens) + "}"


def load_theme_css(theme_key: str) -> str:
    safe_theme = re.sub(r"[^a-z0-9_-]", "", theme_key.lower()) or "default"
    pieces = []
    names = ["editorial.css", f"{safe_theme}.css"]
    if safe_theme == "default":
        names = ["editorial.css", "default.css"]
    if safe_theme != "default" and not (THEMES / f"{safe_theme}.css").exists():
        names = ["editorial.css", "default.css"]
    for name in names:
        path = THEMES / name
        if path.exists():
            pieces.append(path.read_text(encoding="utf-8"))
    return "\n".join(pieces)


def edition_summary(edition: dict) -> dict:
    return {
        "themeKey": edition["themeKey"],
        "label": edition.get("editionLabel") or "ANNUAL EDITION",
        "title": edition.get("title") or "年度记录",
        "deck": edition.get("deck") or "",
        "statement": edition.get("statement") or "",
        "coverMarks": edition.get("coverMarks") or [],
        "palette": edition["palette"],
        "hotspots": edition.get("hotspots") or [],
    }


def discover_years() -> list[int]:
    years = []
    for child in REPORTS.iterdir():
        if child.is_dir() and child.name.isdigit() and (child / "dataset.json").exists():
            years.append(int(child.name))
    return sorted(years, reverse=True)


def catalog_entry(year: int, dataset: dict, edition: dict) -> dict:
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
        "edition": edition_summary(edition),
    }


def render_report(year: int, dataset: dict, edition: dict) -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    as_of = dataset["meta"].get("asOf") or f"{year}-12-31"
    page = (
        template.replace("{{YEAR}}", str(year))
        .replace("{{ASOF}}", as_of)
        .replace("{{THEME_KEY}}", html.escape(str(edition["themeKey"]), quote=True))
        .replace("{{THEME_TOKENS}}", edition_tokens(edition))
        .replace("{{THEME_STYLE}}", load_theme_css(edition["themeKey"]))
        .replace("{{THEME_COLOR}}", html.escape(edition["palette"]["bg"], quote=True))
    )
    edition_payload = json.dumps(edition, ensure_ascii=False).replace("<", "\\u003c")
    edition_block = f"{EDITION_ANCHOR}\n{edition_payload}\n  </script>"
    if EDITION_PLACEHOLDER not in page:
        raise SystemExit(f"report template for {year} lost its {EDITION_PLACEHOLDER} placeholder")
    page = page.replace(EDITION_PLACEHOLDER, edition_block, 1)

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
        edition = load_edition(year)
        page = render_report(year, dataset, edition)
        out = REPORTS / str(year) / "index.html"
        out.write_text(page, encoding="utf-8", newline="\n")
        compress(out)
        entries.append(catalog_entry(year, dataset, edition))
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
        ed = entry["edition"]
        pal = ed["palette"]
        marks = "".join(f"<span>{html.escape(mark)}</span>" for mark in ed["coverMarks"])
        partial = (
            f'<span class="tag tag-live"><span class="dot"></span>进行中 · 截至 {html.escape(entry["asOf"] or "")}</span>'
            if entry["isPartialYear"]
            else '<span class="tag tag-final">已完结</span>'
        )
        cats = "".join(
            f'<span class="cat" title="{html.escape(c["label"])}">{html.escape(c["label"])}<b>{c["count"]}</b></span>'
            for c in entry["categories"][:3]
        )
        award = (
            f'<div class="award"><span class="k">年度开源奖</span><span class="v">{html.escape(entry["ossAward"])}</span></div>'
            if entry["ossAward"]
            else '<div class="award is-empty"><span class="k">年度开源奖</span><span class="v">—</span></div>'
        )
        cards.append(
            f"""
        <a id="y{year}" class="year-card edition-card theme-{html.escape(ed["themeKey"])}" data-theme="{html.escape(ed["themeKey"])}" href="{entry["href"]}"
          style="--i:{idx};--card-bg:{pal["bg"]};--card-bg-alt:{pal["bgAlt"]};--card-ink:{pal["ink"]};--card-muted:{pal["muted"]};--card-line:{pal["line"]};--card-accent:{pal["accent"]};--card-accent2:{pal["accent2"]};--edition-accent:{pal["accent"]};--edition-accent2:{pal["accent2"]};--ink-rgb:{hex_to_rgb(pal["ink"])}"
          aria-label="{year} 年度特辑：{html.escape(ed["title"])}">
          <div class="edition-poster" aria-hidden="true">
            <div class="poster-kicker">{html.escape(ed["label"])}</div>
            <div class="poster-year">{year}</div>
            <div class="poster-title">{html.escape(ed["title"])}</div>
            <div class="poster-signature">{marks}</div>
          </div>
          <div class="card-main edition-main">
            <div class="card-head">
              <div>
                <span class="edition-year-label">{year} · ANNUAL EDITION</span>
                <h2 class="year-title">{html.escape(ed["title"])}</h2>
              </div>
              {partial}
            </div>
            <p class="year-sub">{html.escape(ed["deck"])}</p>
            <div class="stats">
              <div class="stat"><b>{entry["totals"]["contributions"]}</b><span>贡献</span></div>
              <div class="stat"><b>{entry["activeDays"]}</b><span>活跃天</span></div>
              <div class="stat"><b>{entry["starsGiven"]}</b><span>Star</span></div>
              <div class="stat"><b>{entry["ossMergedPrs"]}</b><span>合并 PR</span></div>
            </div>
            <div class="meta-row">
              {award}
              <div class="cats">{cats}</div>
            </div>
            <div class="edition-card-foot">
              <div class="poster-heat">{mini_heatmap(entry["weeks"])}</div>
              <span class="enter">打开年度特辑 <svg viewBox="0 0 24 24" fill="none"><path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
            </div>
          </div>
        </a>"""
        )

    next_year = (last_year + 1) if last_year else None
    upcoming = (
        f"""
        <div class="year-card edition-card is-upcoming" style="--i:{len(entries)}" aria-label="{next_year} 待上映">
          <div class="edition-poster is-ghost" aria-hidden="true">
            <div class="poster-kicker">NEXT EDITION</div>
            <div class="poster-year">{next_year}</div>
            <div class="poster-title">待启封</div>
          </div>
          <div class="card-main edition-main">
            <div class="card-head">
              <div>
                <span class="edition-year-label">{next_year} · ANNUAL EDITION</span>
                <h2 class="year-title">下一年度特辑</h2>
              </div>
              <span class="tag tag-soon">筹备中</span>
            </div>
            <p class="year-sub">这一年结束后，新的数据会生成新的主题、封面和动画语法，出现在片库里。</p>
            <div class="stats is-ghost">
              <div class="stat"><b>—</b><span>贡献</span></div>
              <div class="stat"><b>—</b><span>活跃天</span></div>
              <div class="stat"><b>—</b><span>Star</span></div>
              <div class="stat"><b>—</b><span>合并 PR</span></div>
            </div>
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
          <a class="hero-now theme-{html.escape(latest["edition"]["themeKey"])}" data-theme="{html.escape(latest["edition"]["themeKey"])}" href="{latest["href"]}" aria-label="正在放映：{latest["year"]} 年度特辑"
            style="--edition-accent:{latest["edition"]["palette"]["accent"]};--edition-accent2:{latest["edition"]["palette"]["accent2"]};--ink-rgb:{hex_to_rgb(latest["edition"]["palette"]["ink"])}">
            <div class="now-label"><span>Now Screening</span>{now_status}</div>
            <div class="now-edition">{html.escape(latest["edition"]["label"])}</div>
            <div class="now-year">{latest["year"]}</div>
            <div class="now-title">{html.escape(latest["edition"]["title"])}</div>
            <p class="now-deck">{html.escape(latest["edition"]["deck"])}</p>
            <div class="now-stats">
              <div class="now-stat"><b>{latest["totals"]["contributions"]}</b><span>贡献</span></div>
              <div class="now-stat"><b>{latest["activeDays"]}</b><span>活跃天</span></div>
              <div class="now-stat"><b>{latest["ossMergedPrs"]}</b><span>合并 PR</span></div>
            </div>
            <div class="now-cta"><span>打开本期特辑</span><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" /></svg></div>
          </a>"""
        if latest
        else ""
    )

    page = (
        template.replace("{{CARDS}}", "".join(cards) + upcoming)
        .replace("{{RAIL}}", rail)
        .replace("{{NOW_SHOWING}}", now_showing)
        .replace("{{INDEX_STYLE}}", (THEMES / "index.css").read_text(encoding="utf-8") if (THEMES / "index.css").exists() else "")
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
