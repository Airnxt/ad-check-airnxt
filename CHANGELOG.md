# Changelog

All notable changes to AD Check by AirNxt will be documented in this file.

## [0.1.0] - 2026-04-14

Initial public release.

### Added

- AI-powered EASA Airworthiness Directive parsing using OpenAI and Anthropic LLMs
- Vision-based PDF OCR via py-zerox
- Deterministic MSN applicability matching with confidence scoring
- Supersession chain detection (best-effort)
- CLI with `--json`, `--verbose`, and `--provider` flags
- Streamlit web UI with PDF upload and color-coded results
- React + Ant Design frontend with two-column layout
- FastAPI backend with `POST /api/v1/check` endpoint
- File-based extraction cache to skip repeated OCR + LLM calls
- Docker Compose deployment (backend, frontend, Streamlit)
- GitHub Actions CI (pytest + mypy) and PyPI publishing workflow
- 58 tests covering models, matcher, parser, provider, cache, and CLI
