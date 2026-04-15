# AD Check by AirNxt

Check if an EASA Airworthiness Directive applies to your aircraft — in seconds.

Upload an AD PDF, enter your aircraft type and MSNs, get instant applicability analysis powered by AI.

## Quick Start

### pip install

```bash
pip install ad-check-airnxt
ad-check --pdf path/to/easa-ad.pdf --type "A320-214" --msn 1234 5678 9012
```

### Docker

```bash
cp .env.example .env
# Edit .env with your API key(s)
docker compose up
# Open http://localhost:3000 (frontend) or http://localhost:8000/api/health (API)
```

### From source

```bash
git clone https://github.com/airnxt/ad-check-airnxt.git
cd ad-check-airnxt
pip install -e ".[dev]"
ad-check --pdf examples/sample-ad.pdf --type "A320-214" --msn 1234
```

## How It Works

1. **PDF Upload** — Upload an EASA Airworthiness Directive PDF
2. **AI Extraction** — Vision-based OCR (py-zerox) extracts text, then an LLM parses the applicability section
3. **Deterministic Matching** — Python logic cross-references your fleet MSNs against the extracted AD scope
4. **Verdict** — Each MSN gets: APPLICABLE / NOT APPLICABLE / INCONCLUSIVE with confidence score and reasoning

```
AD 2024-0123: Wing Spar Inspection
Applicability: Airbus A320-214, MSN 0100-6000

MSN 1234 → APPLICABLE (95%) — within MSN range 0100-6000
MSN 5678 → APPLICABLE (95%) — within MSN range 0100-6000
MSN 9012 → INCONCLUSIVE (60%) — AD requires mod 12345 status (not provided)
```

## CLI Usage

```bash
# Basic usage
ad-check --pdf path/to/ad.pdf --type "A320-214" --msn 1234 5678

# JSON output (for scripting)
ad-check --pdf ad.pdf --type "A320" --msn 1234 --json

# Use Anthropic instead of OpenAI
ad-check --pdf ad.pdf --type "A320" --msn 1234 --provider anthropic

# Verbose mode (shows prompts and raw LLM responses)
ad-check --pdf ad.pdf --type "A320" --msn 1234 --verbose
```

## Web UI

The primary interface is a React + Ant Design frontend backed by a FastAPI API:

- Email-gated registration with rate limiting
- PDF upload with drag-and-drop
- Real-time applicability results with confidence scores
- Responsive two-column layout

Run via Docker Compose (see Quick Start) or separately:

```bash
# Backend
pip install -e ".[api]"
uvicorn api.main:app --reload

# Frontend
cd frontend && npm install && npm run dev
```

## API

```
POST /api/v1/register   — Register for an access token
POST /api/v1/check      — Check AD applicability (requires auth token)
GET  /api/v1/user/status — Check remaining daily quota
GET  /api/health         — Health check
```

## Streamlit UI (Legacy)

```bash
# Standalone (no registration gate)
streamlit run app.py

# Via Docker Compose
docker compose --profile streamlit up
```

## Environment Variables

```bash
OPENAI_API_KEY=         # If using OpenAI (default)
ANTHROPIC_API_KEY=      # If using Anthropic
```

The tool auto-detects which provider to use based on available API keys. Use `--provider` to override.

## Limitations

- This tool is an advisory aid, NOT a substitute for engineering judgment or formal applicability analysis
- Accuracy depends on AD text quality and LLM interpretation
- Mod-dependent, engine-dependent, or operator-specific applicability may return INCONCLUSIVE
- Only supports EASA ADs (FAA support planned)
- Scanned/low-quality PDFs may produce OCR errors
- Always verify results against the original AD text before taking compliance action

## Contributing

PRs welcome. Run tests with:

```bash
pip install -e ".[dev]"
pytest tests/
mypy ad_check/
```

## About AirNxt

AD Check is a source-available tool by [AirNxt](https://airnxt.ai). Free for personal and evaluation use. Commercial use requires a license. For full airworthiness management, fleet tracking, and compliance automation, visit [airnxt.ai](https://airnxt.ai).

## License

Source Available - Non-Commercial. See [LICENSE](LICENSE) for details. For commercial licensing, contact [contact@airnxt.ai](mailto:contact@airnxt.ai).
