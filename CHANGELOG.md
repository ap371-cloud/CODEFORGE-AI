# Changelog

## 2026-12-03

### Added
- Product context with pinned engineering-frontend direction.
- Development tracker and initial phase status.
- Eight-page static frontend with explicit `?demo=1` sample mode and API contract document.
- Frontend architecture and verification record.
- FastAPI backend with `/api/meta`, `/api/health`, and state-backed read endpoints.
- Typed YAML settings with environment overrides, and a validated repository catalog.
- Atomic JSON state store with corruption errors surfaced as structured API errors.
- Structured JSON logging.
- Domain models for repositories, candidates, tasks, validation steps, Harbor packages, and reports.
- `codeforge` CLI with `serve` and `init-state`.
- 21 unit tests covering config, logging, state, and API behaviour.

### Changed
- Raised dim text contrast and minimum small-type size after Impeccable detector findings.
- Added inline SVG favicon to remove a console 404.
- Unimplemented write endpoints now return explicit `501 not_implemented` instead of pretending success.

### Fixed
- Demo banner stayed visible because `[hidden]` lost to a more specific display rule.
- Validation empty state crashed on a missing `items` array.
