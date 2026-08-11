# Configuration reviews

## copilot-studio-yaml-review-2026-08-11

Review of the nine Copilot Studio topic definitions on the `Topics` branch
(commit `4b9403e`) against Copilot Studio best practice and the NITRO Solution
Design Document. **111 findings — 37 High, 53 Medium, 21 Low.**

### Formats

| File | Use |
|---|---|
| `copilot-studio-yaml-review-2026-08-11.md` | **Source of truth.** Full prose, per-finding YAML fix snippets. |
| `…-2026-08-11.html` | Standalone page. Filter by severity, search across all findings. Open in any browser; no network needed. |
| `…-2026-08-11.pdf` | 32 pages, A4. For circulating and for UAT sign-off records. |
| `…-2026-08-11.json` | Findings as structured data, for loading into a tracker. |
| `design-cards/` | Four `@dsCard` previews for a Claude Design project. |
| `…-2026-08-11.artifact.html` | Same page as the HTML, shaped for an Artifact publish. |

Only the Markdown is written by hand. Everything else is generated from it, so
**edit the Markdown and rebuild** rather than editing an output.

### Rebuilding

```bash
python3 docs/reviews/build_report.py   # html, artifact html, json, design cards
python3 docs/reviews/make_pdf.py       # pdf (needs playwright)
```

`build_report.py` has no dependencies. `make_pdf.py` needs `playwright`; it uses
the preinstalled Chromium at `/opt/pw-browsers/` when present and falls back to
Playwright's own resolution otherwise.

If a finding is not in a Markdown findings table, it will not appear in any
output — the parser is the contract.

### Claude Design

`design-cards/` holds four cards under the group **Review**:

| Card | Contents |
|---|---|
| Severity overview | Counts and the severity bar |
| Fix in order | The three priorities and the sequencing constraint |
| Topic call graph | The dead end and the duplicate-record cycle |
| High findings | All 37, with file and line |

These are deliberately kept out of `design/dist/` so a review upload does not
mix into the NITRO design system. Upload whichever set you want, to whichever
project — each file carries its own first-line `@dsCard` marker, so the pane
builds its card index without manual registration.

### Related

`design/` holds the NITRO design system, which encodes the canonical status
values, governance paths and role names that several of these findings turn on.
