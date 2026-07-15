"""HTML renderer for the SpecDeck dashboard."""

from __future__ import annotations

import json
from dataclasses import fields, replace
from functools import lru_cache
from html import escape
from importlib.resources import files

from specdeck.config import SpecDeckConfig


def render_specdeck_html(config: SpecDeckConfig | None = None, **overrides: object) -> str:
    """Render a complete SpecDeck HTML document."""

    resolved_config = _with_overrides(config or SpecDeckConfig(), overrides)
    json_url = resolved_config.json_url or resolved_config.openapi_url
    version_label = f"v{resolved_config.version}" if resolved_config.version else "Versioned"

    return (
        _asset_text("template.html")
        .replace("__DOCS_CSS__", _asset_text("specdeck.css"))
        .replace("__APP_JS__", _asset_text("specdeck.js"))
        .replace("__PAGE_TITLE__", escape(f"{resolved_config.title} Docs"))
        .replace("__LOGO_TEXT__", escape(resolved_config.logo_text))
        .replace("__API_TITLE__", escape(resolved_config.title))
        .replace("__API_INTRO__", escape(resolved_config.intro))
        .replace("__API_VERSION_LABEL__", escape(version_label))
        .replace("__ENVIRONMENT_LABEL__", escape(resolved_config.environment))
        .replace("__OPENAPI_URL__", _json_script_literal(resolved_config.openapi_url))
        .replace("__JSON_URL__", _json_script_literal(json_url))
        .replace("__ANALYSIS_URL__", _json_script_literal(resolved_config.analysis_url))
        .replace("__REQUEST_PROXY_URL__", _json_script_literal(resolved_config.request_proxy_url))
        .replace("__THEME_STORAGE_KEY__", _json_script_literal(resolved_config.theme_storage_key))
        .replace("__TOKEN_STORAGE_KEY__", _json_script_literal(resolved_config.token_storage_key))
        .replace("__LOGOUT_FORM__", _render_logout_form(resolved_config.logout_url))
    )


def _with_overrides(config: SpecDeckConfig, overrides: dict[str, object]) -> SpecDeckConfig:
    if not overrides:
        return config

    allowed_fields = {field.name for field in fields(SpecDeckConfig)}
    unknown_fields = sorted(set(overrides) - allowed_fields)
    if unknown_fields:
        unknown = ", ".join(unknown_fields)
        raise TypeError(f"Unknown SpecDeckConfig option: {unknown}")

    return replace(config, **overrides)


def _render_logout_form(logout_url: str | None) -> str:
    if not logout_url:
        return ""

    escaped_url = escape(logout_url, quote=True)
    return f"""
          <form method="post" action="{escaped_url}" class="logout-form">
            <button class="signout-button" type="submit">
              <span class="material-symbols-outlined" aria-hidden="true">logout</span>
              Sign out
            </button>
          </form>
    """.rstrip()


def _json_script_literal(value: object) -> str:
    return json.dumps(value).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


@lru_cache(maxsize=8)
def _asset_text(name: str) -> str:
    return files("specdeck.assets").joinpath(name).read_text(encoding="utf-8")
