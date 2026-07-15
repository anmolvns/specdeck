from __future__ import annotations

import json
import shutil
import subprocess
import textwrap
from importlib.resources import files

import pytest

from specdeck import SpecDeckConfig, render_specdeck_html


def test_standalone_js_exposes_openapi_helpers() -> None:
    if shutil.which("node") is None:
        pytest.skip("Node.js is required to execute SpecDeck's browser helpers")

    asset_path = str(files("specdeck.assets").joinpath("specdeck.js"))
    script = textwrap.dedent(
        f"""
        global.window = {{
          SpecDeck: {{}},
          location: {{ origin: "http://localhost" }},
          addEventListener: () => {{}}
        }};
        class HTMLElement {{}}
        class HTMLInputElement extends HTMLElement {{}}
        class HTMLButtonElement extends HTMLElement {{}}
        class HTMLTextAreaElement extends HTMLElement {{}}
        global.HTMLElement = HTMLElement;
        global.HTMLInputElement = HTMLInputElement;
        global.HTMLButtonElement = HTMLButtonElement;
        global.HTMLTextAreaElement = HTMLTextAreaElement;
        global.document = {{
          documentElement: {{ dataset: {{ theme: "light" }} }},
          querySelectorAll: () => [],
          querySelector: () => null,
          getElementById: () => null,
          addEventListener: () => {{}}
        }};
        global.localStorage = {{
          getItem: () => "",
          setItem: () => {{}},
          removeItem: () => {{}}
        }};
        global.fetch = () => Promise.resolve({{ ok: false }});

        require({json.dumps(asset_path)});

        const spec = {{
          servers: [{{ url: "https://api.example.test" }}],
          paths: {{
            "/orders/{{order_id}}": {{
              parameters: [
                {{ name: "order_id", in: "path", required: true, schema: {{ type: "string" }} }},
                {{ name: "expand", in: "query", schema: {{ type: "string" }} }}
              ],
              get: {{
                summary: "Get order",
                tags: ["orders"],
                parameters: [
                  {{ name: "order_id", in: "path", required: true, schema: {{ type: "integer" }} }},
                  {{ name: "include", in: "query", schema: {{ type: "string" }} }}
                ],
                responses: {{ "200": {{ description: "OK" }} }}
              }}
            }}
          }}
        }};

        const operations = window.SpecDeckUI.extractOperations(spec);
        const groups = window.SpecDeckUI.buildGroups(operations);
        const url = window.SpecDeckUI.buildRequestUrl(
          "/api/v1",
          "/orders/{{order_id}}",
          {{ order_id: "42" }},
          {{ expand: "items" }}
        );
        console.log(JSON.stringify({{
          count: operations.length,
          groups,
          id: operations[0].id,
          parameters: operations[0].parameters.map((parameter) => ({{
            name: parameter.name,
            in: parameter.in,
            type: parameter.schema?.type
          }})),
          servers: window.SpecDeckUI.resolveServers(spec),
          url
        }}));
        """
    )
    result = subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)

    output = json.loads(result.stdout)

    assert output == {
        "count": 1,
        "groups": [{"name": "orders", "count": 1}],
        "id": "GET /orders/{order_id}",
        "parameters": [
            {"name": "order_id", "in": "path", "type": "integer"},
            {"name": "expand", "in": "query", "type": "string"},
            {"name": "include", "in": "query", "type": "string"},
        ],
        "servers": ["https://api.example.test"],
        "url": "http://localhost/api/v1/orders/42?expand=items",
    }


def test_standalone_js_groups_untagged_operations_as_api_with_analysis_groups() -> None:
    if shutil.which("node") is None:
        pytest.skip("Node.js is required to execute SpecDeck's browser helpers")

    asset_path = str(files("specdeck.assets").joinpath("specdeck.js"))
    script = textwrap.dedent(
        f"""
        global.window = {{
          SpecDeck: {{}},
          location: {{ origin: "http://localhost" }},
          addEventListener: () => {{}}
        }};
        class HTMLElement {{}}
        class HTMLInputElement extends HTMLElement {{}}
        class HTMLButtonElement extends HTMLElement {{}}
        class HTMLTextAreaElement extends HTMLElement {{}}
        global.HTMLElement = HTMLElement;
        global.HTMLInputElement = HTMLInputElement;
        global.HTMLButtonElement = HTMLButtonElement;
        global.HTMLTextAreaElement = HTMLTextAreaElement;
        global.document = {{
          documentElement: {{ dataset: {{ theme: "light" }} }},
          querySelectorAll: () => [],
          querySelector: () => null,
          getElementById: () => null,
          addEventListener: () => {{}}
        }};
        global.localStorage = {{ getItem: () => "", setItem: () => {{}}, removeItem: () => {{}} }};
        global.fetch = () => Promise.resolve({{ ok: false }});
        require({json.dumps(asset_path)});

        const operations = window.SpecDeckUI.extractOperations({{
          paths: {{ "/users": {{ get: {{ responses: {{ "200": {{}} }} }} }} }}
        }});
        const analysis = {{ groups: [{{ name: "users", count: 1 }}] }};
        console.log(JSON.stringify(window.SpecDeckUI.buildGroups(operations, analysis)));
        """
    )
    result = subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)

    assert json.loads(result.stdout) == [{"name": "API", "count": 1}]


def test_standalone_js_builds_request_headers_case_insensitively() -> None:
    if shutil.which("node") is None:
        pytest.skip("Node.js is required to execute SpecDeck's browser helpers")

    asset_path = str(files("specdeck.assets").joinpath("specdeck.js"))
    script = textwrap.dedent(
        f"""
        global.window = {{
          SpecDeck: {{}},
          location: {{ origin: "http://localhost" }},
          addEventListener: () => {{}}
        }};
        class HTMLElement {{}}
        class HTMLInputElement extends HTMLElement {{}}
        class HTMLButtonElement extends HTMLElement {{}}
        class HTMLTextAreaElement extends HTMLElement {{}}
        global.HTMLElement = HTMLElement;
        global.HTMLInputElement = HTMLInputElement;
        global.HTMLButtonElement = HTMLButtonElement;
        global.HTMLTextAreaElement = HTMLTextAreaElement;
        global.document = {{
          documentElement: {{ dataset: {{ theme: "light" }} }},
          querySelectorAll: () => [],
          querySelector: () => null,
          getElementById: () => null,
          addEventListener: () => {{}}
        }};
        global.localStorage = {{ getItem: () => "", setItem: () => {{}}, removeItem: () => {{}} }};
        global.fetch = () => Promise.resolve({{ ok: false }});
        require({json.dumps(asset_path)});

        console.log(JSON.stringify({{
          token: window.SpecDeckUI.buildRequestHeaders({{}}, "abc", false),
          manualAuth: window.SpecDeckUI.buildRequestHeaders({{ authorization: "Basic xyz" }}, "abc", false),
          manualContentType: window.SpecDeckUI.buildRequestHeaders({{ "content-type": "text/plain" }}, "", true),
          defaultContentType: window.SpecDeckUI.buildRequestHeaders({{}}, "", true)
        }}));
        """
    )
    result = subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)

    assert json.loads(result.stdout) == {
        "token": {"Authorization": "Bearer abc"},
        "manualAuth": {"authorization": "Basic xyz"},
        "manualContentType": {"content-type": "text/plain"},
        "defaultContentType": {"Content-Type": "application/json"},
    }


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


def test_render_specdeck_html_uses_standalone_dashboard_styles() -> None:
    html = render_specdeck_html()

    assert ".swagger-ui" not in html
    assert ".endpoint-list" in html
    assert ".operation-row" in html
    assert ".quality-item" in html
    assert ".schema-item" in html
    assert ".request-runner" in html
    assert ".runner-grid" in html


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
