"""Configuration for rendering the SpecDeck dashboard."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_INTRO = (
    "Explore, search, authorize, and test your OpenAPI operations from one focused "
    "developer workspace."
)


@dataclass(frozen=True, slots=True)
class SpecDeckConfig:
    """Options used to render a SpecDeck page."""

    openapi_url: str = "/openapi.json"
    title: str = "API Reference"
    version: str = ""
    environment: str = "Local"
    logo_text: str = "SpecDeck"
    intro: str = DEFAULT_INTRO
    json_url: str | None = None
    analysis_url: str | None = "/specdeck/_analysis"
    request_proxy_url: str | None = None
    logout_url: str | None = None
    theme_storage_key: str = "specdeck-theme"
    token_storage_key: str = "specdeck-auth"
