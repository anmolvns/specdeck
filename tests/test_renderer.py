from __future__ import annotations

import pytest

from specdeck import SpecDeckConfig, render_specdeck_html


def test_render_specdeck_html_escapes_metadata() -> None:
    html = render_specdeck_html(
        SpecDeckConfig(
            title="<Billing API>",
            logo_text="<SpecDeck>",
            intro="Use <tokens> safely.",
            version="1.0.0",
            environment="prod",
        )
    )

    assert "&lt;Billing API&gt;" in html
    assert "&lt;SpecDeck&gt;" in html
    assert "Use &lt;tokens&gt; safely." in html
    assert "<Billing API>" not in html


def test_render_specdeck_html_supports_overrides() -> None:
    html = render_specdeck_html(title="Orders API", openapi_url="/internal/openapi.json")

    assert "Orders API" in html
    assert 'openapiUrl: "/internal/openapi.json"' in html


def test_render_specdeck_html_is_standalone_and_does_not_load_swagger_ui() -> None:
    html = render_specdeck_html()

    assert "SwaggerUIBundle" not in html
    assert "swagger-ui-dist" not in html
    assert 'id="swagger-ui"' not in html
    assert 'id="api-section-tree"' in html
    assert 'id="endpoint-list"' in html
    assert 'id="quality-list"' in html
    assert 'id="schema-list"' in html
    assert 'id="operation-detail"' in html
    assert 'id="request-runner"' in html


def test_render_specdeck_html_includes_adapter_config() -> None:
    html = render_specdeck_html(
        openapi_url="/custom/openapi.json",
        analysis_url="/custom/specdeck/_analysis",
        request_proxy_url=None,
    )

    assert 'openapiUrl: "/custom/openapi.json"' in html
    assert 'analysisUrl: "/custom/specdeck/_analysis"' in html
    assert "requestProxyUrl: null" in html


def test_render_specdeck_html_uses_script_safe_json_literals() -> None:
    html = render_specdeck_html(openapi_url='</script><script>alert("x")</script>')

    assert "</script><script>" not in html
    assert "\\u003c/script\\u003e" in html


def test_render_specdeck_html_can_include_logout_form() -> None:
    html = render_specdeck_html(logout_url="/docs/logout?next=<home>")

    assert 'action="/docs/logout?next=&lt;home&gt;"' in html
    assert "Sign out" in html


def test_render_specdeck_html_labels_token_clear_as_logout() -> None:
    html = render_specdeck_html()

    assert 'id="bearer-token-clear">Logout</button>' in html


def test_render_specdeck_html_rejects_unknown_options() -> None:
    with pytest.raises(TypeError, match="Unknown SpecDeckConfig option"):
        render_specdeck_html(project="unknown")
