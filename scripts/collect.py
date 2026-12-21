"""Collect verifiable raw GitHub data for one wrapped year.

Every number in a report must be traceable to a JSON file written by this
script. It only shells out to the authenticated `gh` CLI, so it works on
Windows, macOS and Linux without extra dependencies.

Usage:
    python scripts/collect.py --year 2026 --user acking-you
    python scripts/collect.py --year 2026 --user acking-you --skip-events
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY_DIR = ROOT / "skills" / "scripts" / "queries"


def run_gh(args: list[str], *, retries: int = 3) -> bytes:
    last_error = ""
    for attempt in range(1, retries + 1):
        proc = subprocess.run(
            ["gh", *args],
            capture_output=True,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout
        last_error = proc.stderr.decode("utf-8", "replace").strip()
        print(f"  ! gh failed (attempt {attempt}/{retries}): {last_error[:300]}", file=sys.stderr)
    raise SystemExit(f"gh command failed: {' '.join(args)}\n{last_error}")


def find_connection(node, key: str):
    """Depth-first search for the connection dict named `key`."""

    if isinstance(node, dict):
        if key in node and isinstance(node[key], dict):
            return node[key]
        for value in node.values():
            found = find_connection(value, key)
            if found is not None:
                return found
    elif isinstance(node, list):
        for item in node:
            found = find_connection(item, key)
            if found is not None:
                return found
    return None


def run_gh_pages(
    query: str,
    variables: dict[str, str],
    *,
    connection_key: str,
    label: str,
    spacing: float = 2.5,
) -> bytes:
    """Paginate a GraphQL connection manually, throttling between pages.

    `gh api graphql --paginate --slurp` fires pages back to back, which trips
    the Search rate limit (30 req/min) on large result sets. Doing it by hand
    also lets us retry a single page instead of the whole collection.
    """

    pages: list[dict] = []
    cursor: str | None = None
    while True:
        args = ["api", "graphql", "-f", f"query={query}"]
        for key, value in variables.items():
            args += ["-f", f"{key}={value}"]
        if cursor:
            args += ["-f", f"endCursor={cursor}"]

        payload = json.loads(run_gh(args, retries=5))
        pages.append(payload)

        if payload.get("errors"):
            raise SystemExit(f"{label}: GraphQL errors: {payload['errors']}")

        connection = find_connection(payload.get("data") or {}, connection_key) or {}
        page_info = connection.get("pageInfo") or {}
        items = connection.get("nodes") or connection.get("edges") or []
        print(f"  · {label}: page {len(pages)} ({len(items)} items)")
        if not page_info.get("hasNextPage"):
            break
        cursor = page_info.get("endCursor")
        if not cursor:
            break
        time.sleep(spacing)

    return json.dumps(pages, ensure_ascii=False).encode("utf-8")


def save_json(path: Path, payload: bytes, *, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    size_kb = len(payload) / 1024
    print(f"  + {label:<28} {size_kb:8.1f} KB  -> {path.relative_to(ROOT)}")


def graphql(query_file: str) -> str:
    return (QUERY_DIR / query_file).read_text(encoding="utf-8")


def collect(year: int, user: str | None, out_base: Path, skip_events: bool) -> None:
    raw = out_base / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    if not user:
        user = run_gh(["api", "user", "--jq", ".login"]).decode().strip()

    from_ts = f"{year}-01-01T00:00:00Z"
    to_ts = f"{year}-12-31T23:59:59Z"
    print(f"Collecting {year} for @{user} -> {raw.relative_to(ROOT)}")

    queries_out = raw / "queries"
    queries_out.mkdir(parents=True, exist_ok=True)
    for q in sorted(QUERY_DIR.glob("*.graphql")):
        shutil.copyfile(q, queries_out / q.name)

    save_json(raw / "user.json", run_gh(["api", f"users/{user}"]), label="profile")

    save_json(
        raw / "contributions.json",
        run_gh(
            [
                "api",
                "graphql",
                "-f",
                f"query={graphql('contributions.graphql')}",
                "-f",
                f"user={user}",
                "-f",
                f"from={from_ts}",
                "-f",
                f"to={to_ts}",
            ]
        ),
        label="contributions",
    )

    save_json(
        raw / "starred_repos_pages.json",
        run_gh_pages(
            graphql("starred_repos.graphql"),
            {"user": user},
            connection_key="starredRepositories",
            label="starred",
        ),
        label="starred repos (all time)",
    )

    search = f"author:{user} is:pr is:merged merged:{year}-01-01..{year}-12-31"
    save_json(
        raw / f"prs_{year}_pages.json",
        run_gh_pages(
            graphql("prs_merged.graphql"),
            {"queryString": search},
            connection_key="search",
            label="merged PRs",
            spacing=3.0,
        ),
        label=f"merged PRs {year}",
    )

    save_json(
        raw / "contributed_repos_pages.json",
        run_gh_pages(
            graphql("contributed_repos.graphql"),
            {"user": user},
            connection_key="repositoriesContributedTo",
            label="contributed repos",
        ),
        label="contributed repos",
    )

    save_json(
        raw / "user_repos.json",
        run_gh(["api", f"users/{user}/repos?per_page=100&sort=updated", "--paginate"]),
        label="owned repos",
    )

    if not skip_events:
        try:
            payload = run_gh(["api", f"users/{user}/events?per_page=100", "--paginate"], retries=2)
            save_json(raw / "events_90d.json", payload, label="events (90d, best effort)")
        except SystemExit:
            print("  ! events unavailable; deep-night facts will be marked best-effort", file=sys.stderr)

    meta = {
        "year": year,
        "user": user,
        "collectedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sources": sorted(p.name for p in raw.glob("*.json")),
    }
    save_json(raw / "collection_meta.json", json.dumps(meta, indent=2).encode(), label="collection meta")


def main() -> None:
    ap = argparse.ArgumentParser(description="Collect raw GitHub data for one wrapped year.")
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--user", default=None, help="defaults to the gh authenticated account")
    ap.add_argument("--out", default=None, help="defaults to data/<year>")
    ap.add_argument("--skip-events", action="store_true")
    args = ap.parse_args()

    out_base = Path(args.out) if args.out else ROOT / "data" / str(args.year)
    collect(args.year, args.user, out_base, args.skip_events)
    print("done")


if __name__ == "__main__":
    main()
