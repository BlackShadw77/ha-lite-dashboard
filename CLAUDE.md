# HA Lite Dashboard: instructions for Claude Code

A single-file HTML dashboard for Home Assistant (`lite-dash/ha-lite-dashboard.html`; the installed files all live in `lite-dash/`), written for an iPad mini 2 on iOS 12 Safari and used in modern browsers too. The owner tests on the iPad and reports back. Read `PROJECT_NOTES.md` first: it has the feature list, code map, storage keys, lessons learned and the changelog.

## How we work
- Changes are batched. Discuss and keep a running list of pending changes. Do not edit files until the owner says "build".
- If anything is ambiguous, ask clarifying questions before writing code. Do not guess. Ask before big builds.
- Build in segments, not one big build, to save usage.
- Make small targeted edits to the existing file. Never rewrite it or paste it whole.
- Keep code readable: descriptive names, no cryptic abbreviations.
- Keep replies short: what changed, what to know, anything the owner must do.
- Pull requests go into the `beta` branch; the owner merges `beta` into `main` after testing on the iPad.
- Commit after each working segment with a clear message. One build number bump per commit that changes the page.

## Technical rules
- iOS 12 safe: ES5 only (`var`, `function`; no arrow functions, `let`/`const`, template strings, `?.`, `??`, spread), no flex `gap`, no `aspect-ratio`, no `inset`. Use `-webkit-` prefixes where the file already does.
- Bump `var BUILD = '...'` on every change; it must sort higher as text than the previous build. Build numbers are date-based (`2026-12-04a`, next `2026-12-04b`).
- Add one short, plain line for the people using the panel to the top of `WHATS_NEW` (next to `BUILD`) for each build they would notice; keep about 30 entries. Fixes can share a line with the next feature.
- Before adding a top-level `var` or `function`, search the script for the name. A duplicate `var MP` once removed every media player's controls.
- No browser dialogs (`alert/confirm/prompt`); use in-page pop-ups. Destructive buttons take two taps.
- Keep it light for the A7 chip: no always-running animation, redraw only when something visible changed.
- Files the owner adds by hand live in `/config/www/lite-dash-extras/` (`CONFIG.extrasPath`), outside `lite-dash` so updates keep them. Load only fonts, pictures and sounds from it, never scripts, and nothing from it goes in the repo or releases.
- A per-card option that has a master setting in Look goes inside the card editor's Styling "Custom" block (`#c_cust`).

## Testing
Run from the repo root (see `tests/README.md`):
- `python tests/smoke.py` after every change: loads the page with mock data, checks for script errors and exercises the main controls.
- `python tests/regress.py tests/out/base <ref>` then `python tests/regress.py tests/out/after` then `python tests/compare.py tests/out/base tests/out/after` before any refactor: screenshots of every theme, style and pop-up, compared pixel by pixel. Keep the output under `tests/out/` (git-ignored).
- Say plainly what could not be tested. Mock data is not a real Home Assistant, and Chromium is not iOS 12 Safari. Never claim something works on the iPad.

## At the end of a work session
Update `PROJECT_NOTES.md` (changelog, lessons, ideas not built). The README stays short: a new feature gets at most one line in its Features list (plus a Good to know line only if setup or a limit would trip someone up). No feature write-ups or new screenshots there; detail belongs in `PROJECT_NOTES.md`. Re-take a README screenshot in `docs/img/` only if a change makes it wrong.
