# Contributing to AD Check

Thanks for your interest in contributing to AD Check by AirNxt.

## Development Setup

### Prerequisites

- Python 3.11+
- Node.js 20+
- An OpenAI or Anthropic API key

### Backend

```bash
git clone https://github.com/airnxt/ad-check-airnxt.git
cd ad-check-airnxt
pip install -e ".[dev]"
cp .env.example .env
# Edit .env with your API key
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Running Tests

```bash
# Python tests
pytest tests/

# Type checking
mypy ad_check/

# Frontend lint
cd frontend && npm run lint
```

All tests and type checks must pass before submitting a PR.

## Pull Request Process

1. Fork the repository
2. Create a feature branch from `main`
3. Make your changes with clear, focused commits
4. Ensure tests pass and types check
5. Open a PR with a description of what changed and why

## Code Standards

- Python: type hints on all public functions, strict mypy compliance
- TypeScript: no `any` types, use the existing Ant Design component library
- Match existing code style in the file you are editing

## License

By contributing, you agree that your contributions will be licensed under the same [Source Available - Non-Commercial](LICENSE) license that covers the project.
