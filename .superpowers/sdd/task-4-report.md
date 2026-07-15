# Task 4 Report

## Status

Completed.

## Summary

- Replaced the legacy browser integration with a standalone OpenAPI dashboard.
- Added public `window.SpecDeckUI` OpenAPI helpers and a Node-executed regression test.
- Rendered endpoint, quality, schema, operation, and direct-fetch request-runner surfaces for the standalone shell.
- Restored inline application-script embedding through the template and renderer.

## Tests Run

- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest tests\test_renderer.py -q -k standalone_js` - 1 passed.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest tests\test_renderer.py -q` - 9 passed.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run ruff check src\specdeck\renderer.py tests\test_renderer.py` - passed.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest -q` - 18 passed, 1 existing FastAPI/TestClient deprecation warning.

## Commit

- `2a4eda309d51ddf173a7cbeb618e4ca279daaa72` - `feat: add standalone dashboard behavior`

## Self-Review Notes

- The browser code has no legacy UI bundle dependency or DOM assumptions.
- The request runner uses direct browser `fetch` and displays the required browser-failure guidance.
- The rendered page injects the standalone script after `window.SpecDeck` configuration.

## Concerns

- Task 5 still owns the stylesheet; its legacy selectors remain intentionally untouched in this checkpoint.

## Review Fixes

- Resolved relative OpenAPI server URLs against `window.location.origin` and moved request URL construction inside the request-runner failure handler.
- Merged path-item parameters into extracted operations, with operation-level parameters overriding matching `(in, name)` entries.
- Normalized untagged operations to the `API` group for fallback group counts and filtering.

## Review Fix Tests

- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest tests\test_renderer.py -q -k standalone_js` - 1 passed, 8 deselected.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest tests\test_renderer.py -q` - 9 passed.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run ruff check tests\test_renderer.py` - passed.

## Review Fix Commit

- `33e0ab0923a0b123038f4af1345e223f4b42a74e` - `fix: handle openapi request runner edge cases`

## Remaining Re-Review Fix

- Built section groups and counts from extracted operations' normalized `group` values, preserving analyzer data for stats, auth, and quality issues.
- Exposed `window.SpecDeckUI.buildGroups(operations)` and added a Node regression proving untagged operations remain under `API` when analyzer groups contain the path segment.

## Remaining Re-Review Fix Tests

- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest tests\test_renderer.py -q -k standalone_js` - 2 passed, 8 deselected.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest tests\test_renderer.py -q` - 10 passed.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run ruff check tests\test_renderer.py` - All checks passed.

## Remaining Re-Review Fix Commit

- `f7a5f85` - `fix: normalize standalone operation grouping`

## Final Task 4 Review Fix

- Added a runner-local Bearer / API token textarea initialized from and persisted to `tokenStorageKey`.
- Added `window.SpecDeckUI.buildRequestHeaders` and used it for case-insensitive `Authorization` and `Content-Type` handling.
- Added a Node regression test covering bearer injection, manual authorization preservation, lowercase content type preservation, and JSON body defaults.

## Final Task 4 Review Fix Tests

- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest tests\test_renderer.py -q -k standalone_js` - 3 passed.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run pytest tests\test_renderer.py -q` - 11 passed.
- `$env:UV_CACHE_DIR='.uv-cache'; uv run ruff check tests\test_renderer.py` - All checks passed.
