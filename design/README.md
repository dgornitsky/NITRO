# NITRO Design System

A component library for the NITRO intake experience, built for
[Claude Design](https://claude.ai/design).

Ten previews across five groups. Every value in them — status strings,
governance path names, role names, the access matrix — is normative and comes
from `docs/NITRO — Executive Briefing.pdf` and the Power Apps source in
`screens/`. Nothing here was invented for the sake of the design.

## Why this exists

The Copilot Studio review (`docs/reviews/copilot-studio-yaml-review-2026-08-11.md`)
found the same class of defect over and over: no canonical set of values existed
anywhere, so each part of the solution invented its own.

- The agent writes the status `"Under PMO Review"`. The document says
  `PMO Review`. The app stores `nod_pr_status_choice.'PMO Review'`. (S-H2)
- The document defines three governance paths and the app uses those literals
  24 times. The agent produces none of them. (C-H1)
- The role check is implemented twice in the agent and again in the app,
  640 duplicated lines between two topics alone. (CC-4)

This bundle is the single place those values are written down.

## Layout

```
design/
  tokens.css              canonical CSS custom properties (light + dark)
  build.py                generator — edit values HERE, not in dist/
  preview.html            contact sheet, open in any browser
  preview.artifact.html   same page, shaped for an Artifact publish
  dist/                   the upload bundle
    foundations/color.html          type.html
    status/status-badge.html        status-flow.html
    governance/path-chip.html       gate.html
    roles/role-badge.html           access-matrix.html
    patterns/readiness-checklist.html   audit-row.html
```

## Build

```bash
python3 design/build.py
```

No dependencies. Each file in `dist/` is fully self-contained — tokens are
inlined, so a card renders correctly on its own with no shared stylesheet.

## Uploading to Claude Design

Every file's **first line** carries its card marker:

```html
<!-- @dsCard group="Status" name="Status badge" subtitle="6 states, 3 sizes, pill + square" -->
```

The Design System pane builds its card index from those markers, so there is no
manual registration step — upload the contents of `dist/` and the five groups
appear as written.

This session could not authenticate to Claude Design directly (`/design-login`
needs an interactive terminal). Two ways in:

1. **From Claude Design** — use *Send to Claude Code Web*, which seeds the
   project into a workspace; a session started that way can push with
   `DesignSync`.
2. **Upload `dist/` directly** in the Claude Design UI.

## Editing

Change values in `build.py` — the `STATUSES`, `GOVERNANCE`, `GATE`, `ROLES`,
`ACCESS` and `CHECKS` tables near the top — then rebuild. Colors live in
`tokens.css` and are inlined at build time.

Both themes are defined for every token. Dark values are redefined under
`prefers-color-scheme` *and* `[data-theme="dark"]`, so an explicit theme choice
wins in either direction and the default un-stamped state still resolves.

## Known gaps

The **classification gate** card documents the five questions and the three
outcomes, both of which the design document specifies. It does *not* encode the
threshold table mapping answers to a path, because the document does not publish
one — p.3 describes the inputs and the outcomes but not the rule between them.
The review proposes an inferred rule; it needs PMO sign-off before it belongs
here.
