# Contributing

Thanks for helping make SpecDeck better.

## Local Setup

```bash
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
python -m ruff format .
```

## Guidelines

- Keep the package framework-light. FastAPI integration belongs in
  `specdeck.fastapi`; the renderer should remain usable by any Python web app.
- Keep generated HTML safe by escaping text and using script-safe JSON literals.
- Prefer small, focused tests for renderer behavior and integration helpers.
- Avoid app-specific branding or authentication assumptions in core assets.
- Keep public functions typed.

## Pull Requests

Before opening a pull request, run:

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

Include a short note about user-visible behavior and any compatibility impact.

