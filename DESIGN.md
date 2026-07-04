# DESIGN.md — LillAI

Design system for the frontend. Register: **product** (tool UI; design serves the task).
Source of truth for tokens is [frontend/src/styles.css](frontend/src/styles.css).

## Direction

LillAI is a calm, personal career copilot used in unhurried evening review sessions. It handles
a CV and personal data, so it should read as **trustworthy and document-like**, not a flashy
SaaS dashboard. Earned familiarity over novelty: the tool disappears into the task.

- **Theme:** light, committed (not a default). Warm-neutral, paper-adjacent.
- **Avoided category reflexes:** recruiting-blue (LinkedIn/Indeed) and the cream+terracotta
  editorial house style. Both are the first things a job tool reaches for; both are out.

## Tokens

- **Color strategy:** Restrained (product floor). Tinted neutrals + one accent.
  - Accent: **pine/evergreen** `oklch(0.52 0.082 155)` — signals opportunity/match, calm.
    Used only for primary actions, current selection, focus rings, tags.
  - Neutrals tinted toward the accent hue (`--hue: 152`) at very low chroma. No pure #000/#fff.
  - Semantic: danger = clay-red `oklch(0.55 0.14 27)`, warn = amber `oklch(0.66 0.11 72)`.
- **Typography:** system stack (`-apple-system, Segoe UI, system-ui`). One family. Fixed rem
  scale, ~1.2 ratio (`--t-xs`…`--t-xl`). Hierarchy via scale + weight (550–650).
- **Radius:** 6 / 10 / 14px. **Shadows:** minimal, tinted.
- **Motion:** 150–250ms, ease-out (`cubic-bezier(0.22,1,0.36,1)`). State only, no decoration.
  Honors `prefers-reduced-motion`.

## Components

Full state vocabulary on interactive elements: default / hover / focus / active / disabled /
loading. Buttons: primary (accent), secondary (outline), ghost, danger-ghost. Inputs, textarea,
select, and a chip **tag input** share one focus-ring vocabulary. Loading uses **skeletons**
(shimmer), not center spinners. Empty states **teach** (upload CV to begin), not "nothing here".
Toasts bottom-center for save/error feedback.

## Conventions

- i18n: `it`/`en` via [frontend/src/i18n.ts](frontend/src/i18n.ts); default `it` (target market).
  Language toggle rebuilds from persisted in-memory model, so unsaved edits survive a toggle.
- No framework: tiny hand-rolled DOM helpers ([frontend/src/dom.ts](frontend/src/dom.ts)) and a
  per-view module with persistent state. Escalate only if a view demands it.

## Bans honored

No side-stripe borders, no gradient text, no glassmorphism, no hero-metric template, no identical
card grids, no modals-as-first-thought, no em dashes in copy, no display fonts in UI labels.
