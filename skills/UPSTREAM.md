# Upstream provenance

- Source repo: <https://github.com/acking-you/myclaude-skills> (later renamed to `acking-you/agent-kit`)
- Original path: `skills/github-wrapped/`
- Last complete commit: `76daff2` (2026-01-01, "update github-wrapped skill")
- Why vendored: upstream removed the skill in `1d1bb40` ("refactor: curate
  agent-installable skills"), so the original URL now returns 404. This copy is
  kept in-repo so yearly generation never depends on upstream again.

Files are unmodified from that commit: `SKILL.md`, `cookbook/`, `references/`,
`scripts/` (including `scripts/queries/*.graphql`).

Project-specific path adjustments live outside this folder:

- `scripts/collect.py` is the Windows-friendly equivalent of
  `scripts/collect_raw.sh` with manual cursor pagination and retry.
- `scripts/build_dataset.py` implements the full dataset contract used by
  `templates/report.html`.
