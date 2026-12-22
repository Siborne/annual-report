# Editorial annual editions

Use this reference when turning a GitHub Wrapped dataset into a yearly
edition. The goal is a designed personal annual, not a generic dark AI
dashboard.

## Core rule

Each year should be an **authored edition**, not the same page with a new
accent color. Treat the publication as three separate layers:

1. **Dataset** — measured GitHub facts. Never rewritten by editorial copy.
2. **Edition** — title, theme, palette, chapter emphasis and visual motif.
3. **Theme implementation** — a small set of predefined CSS/JS capabilities
   selected by `themeKey`. Do not execute arbitrary code from edition JSON.

An edition file should live outside the dataset, for example
`editions/<year>.json`.

## Edition contract

Recommended fields:

- `themeKey`: selects a predefined visual/motion preset.
- `editionLabel`, `title`, `deck`, `statement`: short editorial identity.
- `bridge`: explains how external context relates to the personal data.
- `coverMarks`: two to four short visual marks, not emoji decoration.
- `palette`: background, ink, muted, line, surface, accent, accent2.
- `hotspots[]`: dated external context with `title`, `note`, `sourceLabel`,
  `date` and `url`.
- Optional `chapterOrder`, `featuredChapters` and `signatureMotion`.

Rules:

- Personal metrics come only from the dataset. Do not repeat hard-coded
  personal numbers in edition prose.
- External claims need a date and source URL. If a claim cannot be verified,
  leave it out instead of filling it with a generic trend.
- Do not force an unrelated trend. The strongest story is often the
  intersection **or contrast** between the year's public conversation and the
  user's actual interests.
- Keep a neutral fallback edition so missing yearly configuration never breaks
  generation.

## Visual direction

Avoid the common generated-dashboard cluster:

- blue/purple/green radial glows;
- glassmorphism, blurred floating cards and glowing borders;
- gradient-filled headline numbers;
- starfields, matrix rain, grid horizons and fireworks by default;
- emoji used as the primary icon system;
- every year sharing the same cosmic/heroic metaphors.

Prefer:

- one coherent visual metaphor for the publication;
- typographic hierarchy, rules, whitespace and asymmetric editorial layout;
- one dominant color per year plus neutral and signal colors;
- a display face for years/headings and a highly legible body face;
- predefined motifs that can vary strongly between editions while charts,
  navigation and data disclosure remain consistent.

The output remains a single HTML file. If fonts or artwork are embedded, check
their license and keep the fallback readable. Core navigation must work when
optional external assets fail.

## Motion grammar

Motion should create rhythm, not constant ambient noise. Define shared tokens
for micro feedback, scene enters and longer narrative beats. Prefer
`transform`, `opacity` and `clip-path`.

Use a mix of:

- chapter transitions with a recognizable edit language;
- meaningful data entrances (numbers, bar growth, heatmap sweeps, line draw);
- one main motion idea per scene rather than every element fading upward;
- interaction feedback on select, drag, hover and chapter jumps;
- one signature animated motif per annual edition.

Do not rely on particle canvases for the main effect. Pause or avoid
continuous animations when hidden, cap canvas DPR, and provide a visible
motion preference. Respect `prefers-reduced-motion` by default and keep a
reduced mode that reaches every state immediately.

## Reading UX

- One scene should communicate one main conclusion.
- Keep exact numbers and caveats accessible, but move methodological detail
  into notes, end matter or a data-archive mode.
- Mobile should default to natural vertical reading. A paged experience can
  remain available as an option, but critical content must not require nested
  bottom sheets or inner scrolling.
- Chapter navigation should expose names, support keyboard navigation and use
  stable hash links such as `#chapter-interest`.
- Motion controls, mode controls and back navigation should remain reachable
  without covering data.

## Acceptance checklist

- Desktop 1440×900 and mobile 390×844 have no unintended horizontal overflow.
- The final/share scene is reachable and PNG export still works.
- No uncaught JavaScript errors; deep links start in the requested chapter.
- `prefers-reduced-motion` and the visible reduced-motion option work.
- All personal numbers remain traceable to saved raw API responses.
- Annual hotspots have sources; missing fields render as `—`.
- Two adjacent years are visibly distinct before reading their numbers.
- Legacy free/paged modes do not double-scroll, trap focus or block links.
