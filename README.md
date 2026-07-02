# SpecDeck

SpecDeck is a developer-friendly OpenAPI dashboard powered by Swagger UI. It
wraps the familiar "try it out" explorer with a faster navigation shell, live
API stats, dark mode, tag shortcuts, schema jumping, and bearer-token
persistence.

It started as a custom Swagger documentation dashboard in a FastAPI service and
has been extracted into a small, open-source-ready package.

## Why SpecDeck?

- Keep Swagger UI's battle-tested operation explorer.
- Add a searchable dashboard that is easier to scan on large APIs.
- Group tags by path area so developers can jump across product surfaces.
- Persist bearer tokens locally and apply them to Swagger requests.
- Mount it in FastAPI with one helper, or render the HTML from any Python app.

## FastAPI Quickstart

Install with the FastAPI extra:

```bash
python -m pip install "specdeck[fastapi]"
```

```python
from fastapi import FastAPI
from specdeck.fastapi import mount_specdeck

app = FastAPI(docs_url=None, redoc_url=None, title="Example API", version="1.0.0")

mount_specdeck(app, path="/docs", environment="local")
```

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

- Responsive OpenAPI dashboard shell.
- Light and dark themes with local preference storage.
- Endpoint, tag, schema, and security-scheme summary metrics.
- Sidebar groups built from the OpenAPI `paths` and operation tags.
- Case-insensitive operation filtering.
- Bearer-token modal that also hooks Swagger UI's authorize button.
- Optional logout action for apps that provide a docs session.

## Configuration

```python
mount_specdeck(
    app,
    path="/docs",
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

Then open http://127.0.0.1:8000/docs.

Build a local distribution:

```bash
uv build
```

## License

MIT
