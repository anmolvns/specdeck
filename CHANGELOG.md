# Changelog

All notable changes to SpecDeck will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows semantic versioning once it reaches `1.0.0`.

## Unreleased

### Changed

- Changed the default FastAPI mount path to `/specdeck`.
- Replaced the Swagger UI wrapper with a standalone OpenAPI dashboard.

### Added

- Added OpenAPI analysis for endpoint inventory, auth summary, quality checks,
  schemas, operation grouping, deprecations, and unprotected operations.
- Added `/specdeck/_analysis` for FastAPI integrations.
- Added a native request runner with bearer/API-token support.

## [0.1.0] - 2026-06-24

### Added

- Initial SpecDeck renderer.
- FastAPI `mount_specdeck` helper.
- Responsive OpenAPI dashboard shell powered by Swagger UI.
- Theme switching, API summary metrics, sidebar tag navigation, schema jumping,
  case-insensitive filtering, and bearer-token persistence.
- MIT license and publishable Python package scaffold.

