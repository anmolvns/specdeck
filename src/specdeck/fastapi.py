"""FastAPI integration helpers for SpecDeck."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from specdeck.config import DEFAULT_INTRO, SpecDeckConfig
from specdeck.openapi import analyze_openapi
from specdeck.renderer import render_specdeck_html


def mount_specdeck(
    app: Any,
    *,
    path: str = "/specdeck",
    openapi_url: str | None = None,
    title: str | None = None,
    version: str | None = None,
    environment: str = "Local",
    logo_text: str = "SpecDeck",
    intro: str | None = None,
    json_url: str | None = None,
    logout_url: str | None = None,
    dependencies: Sequence[Any] | None = None,
    include_openapi_route: bool = False,
) -> None:
    """Mount SpecDeck on a FastAPI app without changing existing docs routes."""

    if not path.startswith("/"):
        raise ValueError("path must start with '/'")

    normalized_path = path.rstrip("/") or "/"
    analysis_path = "/_analysis" if normalized_path == "/" else f"{normalized_path}/_analysis"
    resolved_openapi_url = openapi_url or getattr(app, "openapi_url", None) or "/openapi.json"
    if not resolved_openapi_url.startswith(("http://", "https://", "/")):
        raise ValueError("openapi_url must be absolute or start with '/'")

    route_dependencies = list(dependencies or [])
    config = SpecDeckConfig(
        openapi_url=resolved_openapi_url,
        title=title or getattr(app, "title", None) or "API Reference",
        version=version or getattr(app, "version", None) or "",
        environment=environment,
        logo_text=logo_text,
        intro=intro or DEFAULT_INTRO,
        json_url=json_url,
        analysis_url=analysis_path,
        logout_url=logout_url,
    )

    from starlette.responses import HTMLResponse

    @app.get(normalized_path, include_in_schema=False, dependencies=route_dependencies)
    async def specdeck_dashboard() -> HTMLResponse:
        return HTMLResponse(render_specdeck_html(config))

    @app.get(analysis_path, include_in_schema=False, dependencies=route_dependencies)
    async def specdeck_analysis() -> dict[str, Any]:
        return analyze_openapi(app.openapi())

    if include_openapi_route:
        if not resolved_openapi_url.startswith("/"):
            raise ValueError("include_openapi_route requires a path-based openapi_url")

        @app.get(resolved_openapi_url, include_in_schema=False, dependencies=route_dependencies)
        async def specdeck_openapi() -> dict[str, Any]:
            return app.openapi()
