# SpecDeck

SpecDeck is a standalone OpenAPI dashboard for developers managing large API
surfaces. It mounts beside your existing docs, reads the same OpenAPI document,
and adds endpoint inventory, quality checks, schema browsing, auth insight, and
a native request runner.

It started as a custom API documentation dashboard in a FastAPI service and has
been extracted into a small, open-source-ready package.

## Why SpecDeck?

- Keep your existing `/docs`, `/redoc`, and `/openapi.json` routes unchanged.
- Add a searchable dashboard that is easier to scan on large APIs.
- Inspect endpoint inventory, tags, schemas, security schemes, and quality issues.
- Test operations from a native OpenAPI request runner.
- Mount it in FastAPI with one helper, or render the HTML from any Python app.

## FastAPI Quickstart

Install with the FastAPI extra:

```bash
python -m pip install "specdeck[fastapi]"
```

```python
from fastapi import FastAPI
from specdeck.fastapi import mount_specdeck

app = FastAPI(title="Example API", version="1.0.0")

mount_specdeck(app)
```

Then open:

```text
http://127.0.0.1:8000/docs       existing Swagger UI
http://127.0.0.1:8000/specdeck   SpecDeck dashboard
```

SpecDeck reads the existing OpenAPI document and does not replace Swagger UI,
ReDoc, or `/openapi.json`.

If your app disables FastAPI's default OpenAPI route, let SpecDeck publish it:

```python
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

mount_specdeck(app, include_openapi_route=True)
```

To protect the dashboard, pass the same dependencies you would use on a normal
FastAPI route:

```python
from fastapi import Depends

mount_specdeck(
    app,
    dependencies=[Depends(require_docs_access)],
    include_openapi_route=True,
)
```

## Connect Mode

Connect Mode is the default v1 integration. SpecDeck mounts a standalone
`/specdeck` dashboard beside an existing API and reads the app's OpenAPI
document. The dashboard is not a Swagger UI wrapper and does not load Swagger UI
assets.

## Render HTML Directly

```python
from specdeck import SpecDeckConfig, render_specdeck_html

html = render_specdeck_html(
    SpecDeckConfig(
        openapi_url="/openapi.json",
        title="Billing API",
        version="2026.6",
        environment="production",
    )
)
```

## Features

- Standalone OpenAPI dashboard shell.
- Light and dark themes with local preference storage.
- Endpoint, tag, schema, auth, deprecation, and quality metrics.
- Sidebar groups built from OpenAPI operations.
- Endpoint inventory with operation details.
- Schema browser and quality issue list.
- Native request runner with bearer/API-token support.
- Optional logout action for apps that provide a docs session.

## Configuration

```python
mount_specdeck(
    app,
    path="/specdeck",
    openapi_url="/openapi.json",
    title="Billing API",
    version="1.2.0",
    environment="staging",
    logo_text="Billing Docs",
    intro="Internal API reference for billing developers.",
    logout_url="/docs/logout",
)
```

`mount_specdeck` does not add authentication by itself. Use `dependencies=` or
your gateway/proxy when documentation should be private.

## Project Name

The chosen name is **SpecDeck**: a compact "deck" for navigating an OpenAPI
spec. Before publishing to a package registry, check the exact namespace you
plan to use.

## Development

Set up the local development environment:

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
uv run ruff format .
```

If you are not using `uv`, install the package with pip instead:

```bash
python -m pip install -e ".[dev]"
```

Run the demo FastAPI app:

```bash
uv run uvicorn examples.fastapi_app:app --reload
```

Use `uv run` here so Uvicorn runs inside the project environment and can import
the local `src/specdeck` package. If you prefer plain `uvicorn`, install the
package in your active Python environment first:

```bash
python -m pip install -e ".[dev]"
uvicorn examples.fastapi_app:app --reload
```

Then open:

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/specdeck
```

Build a local distribution:

```bash
uv build
```

## License

MIT
