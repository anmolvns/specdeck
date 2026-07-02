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


def test_render_specdeck_html_uses_script_safe_json_literals() -> None:
    html = render_specdeck_html(openapi_url='</script><script>alert("x")</script>')

    assert "</script><script>" not in html
    assert "\\u003c/script\\u003e" in html


def test_render_specdeck_html_can_include_logout_form() -> None:
    html = render_specdeck_html(logout_url="/docs/logout?next=<home>")

    assert 'action="/docs/logout?next=&lt;home&gt;"' in html
    assert "Sign out" in html


def test_render_specdeck_html_includes_mju_style_operation_colors() -> None:
    html = render_specdeck_html()

    assert "--get-bg:" in html
    assert "--post-bg:" in html
    assert "--warning-bg:" in html
    assert "--danger-bg:" in html
    assert ".swagger-ui .opblock.opblock-get" in html
    assert ".swagger-ui .opblock.opblock-post" in html
    assert ".swagger-ui .opblock.opblock-put" in html
    assert ".swagger-ui .opblock.opblock-delete" in html
    assert ".swagger-ui .opblock .opblock-section-header" in html
    assert ".swagger-ui .authorization__btn" in html


def test_render_specdeck_html_labels_token_clear_as_logout() -> None:
    html = render_specdeck_html()

    assert 'id="bearer-token-clear">Logout</button>' in html
    assert "Bearer token is currently authorized for requests." in html
    assert "Bearer token logged out." in html


def test_render_specdeck_html_rejects_unknown_options() -> None:
    with pytest.raises(TypeError, match="Unknown SpecDeckConfig option"):
        render_specdeck_html(project="unknown")
