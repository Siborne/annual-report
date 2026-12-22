# Repository guide for coding agents

This repo publishes `Siborne`'s yearly GitHub Wrapped reports behind a
"annual screening room" index. Everything is static; Python standard library
only.

## When asked to generate a year

1. Read `skills/SKILL.md` (vendored `github-wrapped` skill) for the report's
   non-negotiables: no fabricated numbers, raw API JSON saved, single-file
   HTML.
2. Run:

   ```bash
   python scripts/generate.py --year <YYYY>
   # partial year (in progress):
   python scripts/generate.py --year <YYYY> --as-of <YYYY-MM-DD>
   ```

   This collects `data/<year>/raw/*.json` via `gh api`, writes
   `reports/<year>/dataset.json`, rebuilds `reports/<year>/index.html` and the
   root `index.html` catalog.
3. Verify: `python -m http.server 8080`, then open `/` and
   `/reports/<year>/`; the report must reach scene `s14` with no JS errors.
4. Add or update `editions/<year>.json` with the year's title, palette,
   `themeKey` and sourced hotspots, then rerun `python scripts/build_site.py`.
   Missing files fall back to the neutral theme, not a finished annual edition.

## Do not

- Do not hand-edit `index.html`, `reports/*/index.html` or `data/reports.json`.
  Edit `templates/` or scripts and rebuild with `python scripts/build_site.py`.
- Do not invent or "smooth" numbers. Missing API data stays `null` / `—`.
- Do not let external yearly "hot topics" masquerade as personal data: each
  curated hotspot needs a date and source URL.
- Do not rename dataset fields ad hoc. The report template reads:
  `stars.{totalInYear,byMonthInYear,byHourLocalInYear,reposInYear,topStarredReposInYear,firstStarInYear,latestStarInYear}`,
  `categories.starCountsInYear`, `discoveries.*.countInYear`.

## Layout

- `templates/report.html` — stable report shell (`{{YEAR}}`, `{{ASOF}}`, `__EDITION__`, `__DATASET__`, theme placeholders)
- `templates/index.html` — catalog shell (`{{CARDS}}`, `{{RAIL}}`, `{{...}}`)
- `editions/<year>.json` — yearly editorial identity, palette and sourced hotspots
- `templates/themes/` — shared editorial shell and predefined yearly themes
- `scripts/collect.py`, `scripts/build_dataset.py`, `scripts/build_site.py`,
  `scripts/generate.py`
- `skills/` — vendored skill from `acking-you/agent-kit@76daff2`
- `docs/DATA.md` — data contract, sources and known limits

## Gotchas

- GitHub's Events API only keeps ~90 days and public `PushEvent` payloads no
  longer include commit lists; `deepNightPush90d` is best-effort and must be
  filtered to the target year.
- `user_repos.json` is a snapshot taken at collection time.
- `HOLIDAYS` in `scripts/build_dataset.py` only covers 2024–2026; add dates
  for a new year.
- Year 2026 is a partial-year report (`meta.isPartialYear = true`,
  `meta.asOf = 2026-12-21`).
