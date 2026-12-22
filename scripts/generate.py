"""One command to regenerate one year's report.

    python scripts/generate.py --year 2027
    python scripts/generate.py --year 2026 --as-of 2026-12-21   # partial year

Steps: collect raw JSON with `gh` -> build dataset -> rebuild reports + index.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(step: str, args: list[str]) -> None:
    print(f"\n=== {step} ===")
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate one year's GitHub Wrapped report.")
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--user", default="Siborne", help="GitHub login to report on")
    ap.add_argument("--as-of", default=None, help="mark a partial year, e.g. 2026-12-21")
    ap.add_argument("--tz", default="Asia/Shanghai")
    ap.add_argument("--skip-collect", action="store_true", help="reuse data/<year>/raw")
    ap.add_argument("--skip-events", action="store_true")
    args = ap.parse_args()

    if not args.skip_collect:
        collect = ["scripts/collect.py", "--year", str(args.year), "--user", args.user]
        if args.skip_events:
            collect.append("--skip-events")
        run("collect raw data", collect)

    dataset = ["scripts/build_dataset.py", "--year", str(args.year), "--tz", args.tz]
    if args.as_of:
        dataset += ["--as-of", args.as_of]
    run("build dataset", dataset)

    edition = ROOT / "editions" / f"{args.year}.json"
    if not edition.exists():
        print(
            f"\n[edition] editions/{args.year}.json is missing; the build will use the neutral fallback. "
            "Add a yearly theme and sourced hotspots before publishing."
        )

    run("build reports + index", ["scripts/build_site.py"])
    print(f"\nDone. Open http://localhost:8080/ after: python -m http.server 8080")


if __name__ == "__main__":
    main()
