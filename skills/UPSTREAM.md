# Upstream provenance

- Source repo: <https://github.com/acking-you/myclaude-skills> (later renamed to `acking-you/agent-kit`)
- Original path: `skills/github-wrapped/`
- Last complete commit: `76daff2` (2026-01-01, "update github-wrapped skill")
- Why vendored: upstream removed the skill in `1d1bb40` ("refactor: curate
  agent-installable skills"), so the original URL now returns 404. This copy is
  kept in-repo so yearly generation never depends on upstream again.

The original files from that commit are preserved, with a local editorial
extension:

- `SKILL.md` adds the yearly-edition, sourcing and motion non-negotiables.
- `references/editorial_editions.md` documents the annual edition system,
  anti-generic visual direction, animation grammar and acceptance checklist.
- `cookbook/`, `scripts/` and the original reference files remain unchanged.

Project-specific path adjustments live outside this folder:

- `scripts/collect.py` is the Windows-friendly equivalent of
  `scripts/collect_raw.sh` with manual cursor pagination and retry.
- `scripts/build_dataset.py` implements the full dataset contract used by
  `templates/report.html`.
