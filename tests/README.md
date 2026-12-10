# Tests

Playwright (Chromium) against a **mock** Home Assistant. They catch script errors, broken controls and unintended visual changes. They cannot tell you how it behaves on an iPad mini 2 or against your real Home Assistant.

## One-time setup
    pip install playwright pillow mkdocs-material
    playwright install chromium

(`mkdocs-material` is only used for its Material Design Icons SVG files, which stand in for the icon font the page loads from a CDN.)

## Run from the repo root
    python tests/smoke.py                       # quick check after every change
    python tests/regress.py tests/out/base HEAD   # screenshots of the last commit
    python tests/regress.py tests/out/after      # screenshots of the working copy
    python tests/compare.py tests/out/base tests/out/after
    python tests/themes.py                      # the same 11 screens in all five themes, side by side, in tests/out/themes

Use `tests/out/...` as the output folders (it is git-ignored). Run the baseline twice and compare it with itself first: a few screens can be noisy.

`harness.py` holds the mock data (lights, climate, vacuum, media, areas, calendar) and the stub for the Home Assistant WebSocket. To test a feature that needs other data, add states to `mkstates()` or set `harness.EXTRA` to answer extra service calls (see how the to-do and queue features were tested in `PROJECT_NOTES.md`).
