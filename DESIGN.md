# DESIGN.md — LillA

Design system for the frontend. Register: **product** (tool UI; design serves the task).
Source of truth for tokens is [frontend/src/styles.css](frontend/src/styles.css).

## Direction

LillA (formerly LillAI) is a calm, personal career copilot used in unhurried review sessions.
It handles a CV and personal data, so it should read as **professional and trustworthy**, not a
flashy SaaS dashboard nor a bare form. Earned familiarity over novelty: the tool disappears into
the task, but with real presence and hierarchy.

- **Theme:** light default, committed; full **dark** theme too (toggle in the topbar, persisted).
- **Name/colour tie-in:** "Lilla" is Italian for lilac. The palette is a soft **lilac/mauve**
  derived from the user's chosen tone **#D9D2E0**, kept **pastel** (tenue) per user preference.
- **Avoided reflexes:** recruiting-blue, cream+serif editorial, and saturated purple-blue
  gradients. The lilac is muted, not candy.

## Tokens (OKLCH, hue ≈ 302)

- **Neutrals** tinted toward the lilac hue; #D9D2E0 lives in `--border-strong` / secondary
  surfaces. No pure #000/#fff.
- **Accent:** muted violet-lilac `oklch(0.575 0.1 300)` (light) / `oklch(0.72 0.1 300)` (dark).
  Actions, current selection, focus rings, tags, eyebrows only.
- **Sidebar:** soft **dusty mauve** `oklch(0.41 0.038 305)` (light) / deep `oklch(0.24 …)` (dark),
  light text — the two-tone that gives the app-shell presence.
- **Semantic:** danger clay-red, warn amber — separate from the accent.
- **Status (dataviz):** fixed hues distinct from the semantic pair above, used for scored
  states — critical red, warn amber, good green — each as an ink + a soft track color
  (`--status-*` / `--status-*-track`). Used for the Costi budget meter and the Opportunità
  fit badges (never a side-stripe — severity lives in the badge only).
- **Type:** system stack, one family, fixed rem scale (`--t-xs`…`--t-xl`), strong weight
  contrast (550–750), tabular-nums for dates. (A bundled grotesk can be added later.)
- **Radius** 8/12/14px. **Shadow** minimal, tinted. **Motion** 150–250ms ease-out;
  honors `prefers-reduced-motion`.

## Layout / components

- **App shell:** fixed 244px sidebar (brand, nav sections "Il mio profilo" + "Ricerca" with
  Scansiona/Opportunità/Costi, language toggle, user chip with CV-owner initials) + main
  column with a sticky topbar (page name + theme toggle) and a `.content` (max-width 900) body.
- **Profilo:** identity hero (monogram avatar + name + current role·company) → panels with
  uppercase **eyebrow** headers and count badges (Contatti, Sommario, Competenze, Esperienza,
  Formazione, Lingue). Experience/education/languages are repeatable items with hairline dividers.
- **Scansiona:** scan-schedule day/time picker + a single manual-trigger button ("Cerca e
  valuta" — scan then score in sequence, phase-labeled while running) + a last-run summary panel
  (stat tiles, session-only — scan/score results aren't persisted server-side, so there's no
  history across reloads).
- **Opportunità:** a list of `<details>` cards (native disclosure, no bespoke JS toggle), one per
  sourced job. Header row: numeric fit badge (status-good/warn/critical, or a neutral dash while
  unscored) + title/company·location + source pill + chevron. Expanded body: rationale, a fixed
  2×2 breakdown grid (seniority/domain/location/compensation), a concerns list, a "view listing"
  link, and a disabled "Apply" button badged `presto` — reserved as Phase 5's entry point (tailored
  CV/cover letter), not wired to anything yet.
- Full interactive state vocabulary; skeletons for loading; toasts for save/error; empty state
  that teaches (upload CV to begin).
- **i18n:** `it`/`en`, default `it`; language toggle rebuilds from persisted in-memory model so
  unsaved edits survive. No framework — hand-rolled DOM helpers + per-view module state.

## Bans honored

No side-stripe borders, no gradient text, no glassmorphism, no hero-metric template, no identical
card grids, no modals-as-first-thought, no em dashes in copy, no display fonts in UI labels.
