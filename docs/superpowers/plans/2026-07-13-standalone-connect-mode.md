# Standalone Connect Mode Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build SpecDeck v1 Connect Mode as a standalone `/specdeck` dashboard that reads OpenAPI directly, exposes Python analysis at `/specdeck/_analysis`, and leaves existing Swagger `/docs` unchanged.

**Architecture:** Add a framework-neutral Python OpenAPI analyzer, expose it through the FastAPI adapter, and replace the Swagger UI wrapper with a plain HTML/CSS/JavaScript dashboard. The UI fetches the OpenAPI document and analyzer JSON, renders inventory/checks/schema/operation views, and uses direct browser `fetch` for request testing.

**Tech Stack:** Python 3.10+, FastAPI/Starlette, dataclasses, pytest, plain JavaScript, CSS, HTML, no frontend build step.

## Global Constraints

- Default SpecDeck endpoint is `/specdeck`.
- Existing `/docs`, `/redoc`, and `/openapi.json` routes remain unchanged.
- SpecDeck does not require, embed, or load Swagger UI.
- SpecDeck uses OpenAPI as the source of truth.
- The first standalone UI stays as plain JavaScript, CSS, and HTML.
- The FastAPI adapter exposes analyzer output from Python at `/specdeck/_analysis`.
- The request runner uses direct browser `fetch` in v1.
- No accounts, teams, cloud sync, billing, persistent organization management, central multi-API platform, Java adapter, Node adapter, or Docker server in this implementation.
- Preserve unrelated local changes. Before modifying dirty files, inspect them and merge changes intentionally.

---

## Scope Check

This plan implements only Milestone 1 from the design spec: standalone FastAPI Connect Mode.

The following spec milestones are intentionally out of scope for this plan:

- Portable npm/Maven asset packaging.
- `@specdeck/express`.
- NestJS helper.
- Spring Boot starter.
- Standalone Docker/platform mode.
- Version snapshots and diffs.
- Server-side request proxy.

## File Structure

Create:

- `src/specdeck/openapi.py`  
  Pure OpenAPI analysis functions. No FastAPI imports. Produces JSON-serializable dictionaries for counts, operations, groups, auth summary, and quality issues.

- `tests/test_openapi.py`  
  Unit tests for analyzer behavior with small in-memory OpenAPI documents.

- `docs/superpowers/plans/2026-07-13-standalone-connect-mode.md`  
  This plan.

Modify:

- `src/specdeck/config.py`  
  Add `analysis_url` and `request_proxy_url`. Remove `swagger_ui_version` because the standalone dashboard no longer loads Swagger UI.

- `src/specdeck/renderer.py`  
  Render standalone dashboard config and remove Swagger UI replacement logic.

- `src/specdeck/fastapi.py`  
  Change default `path` to `/specdeck`, preserve existing `/docs`, and add `/specdeck/_analysis` protected by the same dependencies.

- `src/specdeck/assets/template.html`  
  Remove Swagger UI CDN assets and replace `#swagger-ui` with standalone dashboard containers.

- `src/specdeck/assets/specdeck.js`  
  Replace Swagger UI bootstrapping with OpenAPI loading, analyzer loading, operation rendering, quality rendering, schema rendering, and native request runner behavior.

- `src/specdeck/assets/specdeck.css`  
  Remove Swagger UI-specific selectors and add styles for endpoint lists, quality panels, schemas, operation details, and request runner.

- `tests/test_renderer.py`  
  Update expectations so rendered HTML does not contain Swagger UI and does contain standalone config.

- `tests/test_fastapi.py`  
  Update route tests for `/specdeck`, `/specdeck/_analysis`, and preservation of default `/docs`.

- `examples/fastapi_app.py`  
  Keep FastAPI's default docs enabled and mount SpecDeck at `/specdeck`.

- `README.md`  
  Update quickstart and positioning to say SpecDeck is additive and standalone.

- `CHANGELOG.md`  
  Add an unreleased note for standalone Connect Mode.

---

### Task 1: OpenAPI Analyzer Core

**Files:**
- Create: `src/specdeck/openapi.py`
- Create: `tests/test_openapi.py`

**Interfaces:**
- Consumes: parsed OpenAPI document as `Mapping[str, Any]`.
- Produces: `analyze_openapi(spec: Mapping[str, Any]) -> dict[str, Any]`.
- Later tasks rely on:
  - `analyze_openapi(spec)["counts"]`
  - `analyze_openapi(spec)["operations"]`
  - `analyze_openapi(spec)["issues"]`
  - `analyze_openapi(spec)["groups"]`
  - `analyze_openapi(spec)["securitySchemes"]`

- [ ] **Step 1: Write failing analyzer tests**

Create `tests/test_openapi.py` with:

```python
from __future__ import annotations

from specdeck.openapi import analyze_openapi


def test_analyze_openapi_counts_operations_security_and_schemas() -> None:
    spec = {
        "openapi": "3.0.3",
        "info": {"title": "Orders API", "version": "1.2.0"},
        "security": [{"BearerAuth": []}],
        "components": {
            "securitySchemes": {
                "BearerAuth": {"type": "http", "scheme": "bearer"},
                "ApiKey": {"type": "apiKey", "name": "X-API-Key", "in": "header"},
            },
            "schemas": {
                "Order": {"type": "object"},
                "OrderCreate": {"type": "object"},
            },
        },
        "paths": {
            "/orders": {
                "get": {
                    "summary": "List orders",
                    "tags": ["orders"],
                    "responses": {
                        "200": {
                            "description": "OK",
                            "content": {
                                "application/json": {
                                    "schema": {"type": "array", "items": {"$ref": "#/components/schemas/Order"}}
                                }
                            },
                        }
                    },
                },
                "post": {
                    "operationId": "createOrder",
                    "tags": ["orders"],
                    "security": [],
                    "responses": {"201": {"description": "Created"}},
                },
            },
            "/legacy-orders": {
                "get": {
                    "summary": "Legacy list",
                    "deprecated": True,
                    "responses": {"default": {"description": "Fallback"}},
                },
            },
        },
    }

    analysis = analyze_openapi(spec)

    assert analysis["info"] == {"title": "Orders API", "version": "1.2.0"}
    assert analysis["counts"]["endpoints"] == 3
    assert analysis["counts"]["methods"] == {"GET": 2, "POST": 1}
    assert analysis["counts"]["tags"] == 1
    assert analysis["counts"]["schemas"] == 2
    assert analysis["counts"]["deprecated"] == 1
    assert analysis["counts"]["unprotected"] == 1
    assert analysis["counts"]["securitySchemes"] == 2
    assert analysis["securitySchemes"] == [
        {"name": "BearerAuth", "type": "HTTP Bearer"},
        {"name": "ApiKey", "type": "API Key"},
    ]
    assert [operation["id"] for operation in analysis["operations"]] == [
        "GET /orders",
        "POST /orders",
        "GET /legacy-orders",
    ]
    assert analysis["operations"][0]["authRequired"] is True
    assert analysis["operations"][1]["authRequired"] is False
    assert analysis["operations"][2]["deprecated"] is True


def test_analyze_openapi_reports_quality_issues() -> None:
    spec = {
        "openapi": "3.0.3",
        "info": {"title": "Quality API"},
        "paths": {
            "/orders": {
                "post": {
                    "tags": [],
                    "security": [],
                    "responses": {"201": {"description": "Created"}},
                }
            },
            "/Bad_Path": {
                "get": {
                    "summary": "Bad path",
                    "deprecated": True,
                    "responses": {"default": {"description": "Fallback"}},
                }
            },
        },
    }

    analysis = analyze_openapi(spec)
    codes = {issue["code"] for issue in analysis["issues"]}

    assert codes == {
        "missing-summary",
        "missing-success-response",
        "missing-success-response-schema",
        "missing-tags",
        "unprotected-operation",
        "deprecated-operation",
        "inconsistent-path-naming",
    }
    assert analysis["qualityScore"] == 58
    assert analysis["groups"] == [
        {"name": "orders", "count": 1, "methods": {"POST": 1}},
        {"name": "Bad_Path", "count": 1, "methods": {"GET": 1}},
    ]


def test_analyze_openapi_rejects_non_openapi_documents() -> None:
    analysis = analyze_openapi({"info": {"title": "Missing OpenAPI"}})

    assert analysis["valid"] is False
    assert analysis["issues"][0]["code"] == "invalid-openapi-document"
    assert analysis["counts"]["endpoints"] == 0
```

- [ ] **Step 2: Run analyzer tests to verify they fail**

Run:

```powershell
uv run pytest tests\test_openapi.py -q
```

Expected:

```text
ModuleNotFoundError: No module named 'specdeck.openapi'
```

- [ ] **Step 3: Implement analyzer**

Create `src/specdeck/openapi.py` with:

```python
"""OpenAPI analysis for SpecDeck dashboards."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from typing import Any

OPERATION_METHODS = {"get", "post", "put", "patch", "delete", "options", "head", "trace"}
SUCCESS_STATUS_PREFIXES = ("2",)
QUALITY_ERROR_PENALTY = 9
QUALITY_WARNING_PENALTY = 5
QUALITY_INFO_PENALTY = 2
QUALITY_PENALTIES = {
    "error": QUALITY_ERROR_PENALTY,
    "warning": QUALITY_WARNING_PENALTY,
    "info": QUALITY_INFO_PENALTY,
}


def analyze_openapi(spec: Mapping[str, Any]) -> dict[str, Any]:
    """Return dashboard-ready analysis for an OpenAPI document."""

    if not isinstance(spec, Mapping) or not spec.get("openapi"):
        return _empty_analysis(valid=False, issues=[_document_issue()])

    paths = spec.get("paths") if isinstance(spec.get("paths"), Mapping) else {}
    components = spec.get("components") if isinstance(spec.get("components"), Mapping) else {}
    schemas = components.get("schemas") if isinstance(components.get("schemas"), Mapping) else {}
    security_schemes = (
        components.get("securitySchemes")
        if isinstance(components.get("securitySchemes"), Mapping)
        else {}
    )
    global_security = spec.get("security")

    operations: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []
    methods: Counter[str] = Counter()
    tags: set[str] = set()
    groups: dict[str, Counter[str]] = defaultdict(Counter)

    for path, path_item in paths.items():
        if not isinstance(path_item, Mapping):
            continue
        for method, operation in path_item.items():
            method_key = str(method).lower()
            if method_key not in OPERATION_METHODS or not isinstance(operation, Mapping):
                continue

            method_label = method_key.upper()
            operation_tags = [str(tag) for tag in operation.get("tags", []) if str(tag).strip()]
            tags.update(operation_tags)
            group_name = operation_tags[0] if operation_tags else _path_group(path)
            groups[group_name][method_label] += 1
            methods[method_label] += 1

            success_statuses = _success_statuses(operation)
            has_success_response_schema = _has_success_response_schema(operation)
            auth_required = _auth_required(operation, global_security)
            operation_id = str(operation.get("operationId") or "")
            summary = str(operation.get("summary") or "")
            deprecated = bool(operation.get("deprecated"))

            operation_record = {
                "id": f"{method_label} {path}",
                "method": method_label,
                "path": path,
                "operationId": operation_id,
                "summary": summary,
                "description": str(operation.get("description") or ""),
                "tags": operation_tags,
                "group": group_name,
                "deprecated": deprecated,
                "authRequired": auth_required,
                "successStatuses": success_statuses,
                "hasSuccessResponseSchema": has_success_response_schema,
            }
            operations.append(operation_record)

            issues.extend(
                _operation_issues(
                    operation=operation_record,
                    has_tags=bool(operation_tags),
                    has_success_response=bool(success_statuses),
                    has_success_response_schema=has_success_response_schema,
                )
            )

    deprecated_count = sum(1 for operation in operations if operation["deprecated"])
    unprotected_count = sum(1 for operation in operations if not operation["authRequired"])
    score = _quality_score(operations, issues)

    return {
        "valid": True,
        "info": {
            "title": str(spec.get("info", {}).get("title") or "API"),
            "version": str(spec.get("info", {}).get("version") or ""),
        },
        "counts": {
            "endpoints": len(operations),
            "methods": dict(sorted(methods.items())),
            "tags": len(tags),
            "schemas": len(schemas),
            "deprecated": deprecated_count,
            "unprotected": unprotected_count,
            "securitySchemes": len(security_schemes),
        },
        "qualityScore": score,
        "securitySchemes": _security_scheme_summary(security_schemes),
        "groups": [
            {"name": name, "count": sum(counter.values()), "methods": dict(sorted(counter.items()))}
            for name, counter in groups.items()
        ],
        "operations": operations,
        "issues": issues,
    }


def _empty_analysis(*, valid: bool, issues: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "valid": valid,
        "info": {"title": "API", "version": ""},
        "counts": {
            "endpoints": 0,
            "methods": {},
            "tags": 0,
            "schemas": 0,
            "deprecated": 0,
            "unprotected": 0,
            "securitySchemes": 0,
        },
        "qualityScore": 0,
        "securitySchemes": [],
        "groups": [],
        "operations": [],
        "issues": issues,
    }


def _document_issue() -> dict[str, Any]:
    return {
        "code": "invalid-openapi-document",
        "severity": "error",
        "message": "The document does not contain an OpenAPI version.",
        "method": "",
        "path": "",
    }


def _path_group(path: str) -> str:
    parts = [part for part in str(path).split("/") if part and not part.startswith("{")]
    if parts and parts[0] == "api" and len(parts) > 1 and parts[1].lower().startswith("v"):
        parts = parts[2:]
    return parts[0] if parts else "api"


def _success_statuses(operation: Mapping[str, Any]) -> list[str]:
    responses = operation.get("responses") if isinstance(operation.get("responses"), Mapping) else {}
    return sorted(status for status in responses if str(status).startswith(SUCCESS_STATUS_PREFIXES))


def _has_success_response_schema(operation: Mapping[str, Any]) -> bool:
    responses = operation.get("responses") if isinstance(operation.get("responses"), Mapping) else {}
    for status, response in responses.items():
        if not str(status).startswith(SUCCESS_STATUS_PREFIXES):
            continue
        if str(status) == "204":
            return True
        if not isinstance(response, Mapping):
            continue
        content = response.get("content")
        if not isinstance(content, Mapping):
            continue
        for media in content.values():
            if isinstance(media, Mapping) and isinstance(media.get("schema"), Mapping):
                return True
    return False


def _auth_required(operation: Mapping[str, Any], global_security: Any) -> bool:
    security = operation["security"] if "security" in operation else global_security
    if security is None:
        return False
    if security == []:
        return False
    return bool(security)


def _operation_issues(
    *,
    operation: Mapping[str, Any],
    has_tags: bool,
    has_success_response: bool,
    has_success_response_schema: bool,
) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    method = str(operation["method"])
    path = str(operation["path"])

    def add(code: str, severity: str, message: str) -> None:
        issues.append(
            {
                "code": code,
                "severity": severity,
                "message": message,
                "method": method,
                "path": path,
            }
        )

    if not operation["summary"] and not operation["operationId"]:
        add("missing-summary", "warning", f"{method} {path} is missing a summary or operationId.")
    if not has_success_response:
        add("missing-success-response", "error", f"{method} {path} has no 2xx response.")
    if not has_success_response_schema:
        add("missing-success-response-schema", "warning", f"{method} {path} has no 2xx response schema.")
    if not has_tags:
        add("missing-tags", "info", f"{method} {path} has no tags.")
    if not operation["authRequired"]:
        add("unprotected-operation", "warning", f"{method} {path} has no security requirement.")
    if operation["deprecated"]:
        add("deprecated-operation", "info", f"{method} {path} is deprecated.")
    if any(character.isupper() or character == "_" for character in path):
        add("inconsistent-path-naming", "info", f"{method} {path} uses uppercase characters or underscores.")

    return issues


def _quality_score(operations: list[dict[str, Any]], issues: list[dict[str, Any]]) -> int:
    if not operations:
        return 0
    total_penalty = sum(QUALITY_PENALTIES.get(issue["severity"], 3) for issue in issues)
    return max(0, 100 - total_penalty)


def _security_scheme_summary(schemes: Mapping[str, Any]) -> list[dict[str, str]]:
    return [
        {"name": str(name), "type": _security_scheme_label(scheme)}
        for name, scheme in schemes.items()
        if isinstance(scheme, Mapping)
    ]


def _security_scheme_label(scheme: Mapping[str, Any]) -> str:
    scheme_type = str(scheme.get("type") or "")
    if scheme_type == "http":
        http_scheme = str(scheme.get("scheme") or "").lower()
        return f"HTTP {http_scheme.title()}".strip()
    if scheme_type == "apiKey":
        return "API Key"
    if scheme_type == "oauth2":
        return "OAuth2"
    if scheme_type == "openIdConnect":
        return "OpenID Connect"
    return scheme_type.title() or "Unknown"
```

- [ ] **Step 4: Run analyzer tests**

Run:

```powershell
uv run pytest tests\test_openapi.py -q
```

Expected:

```text
3 passed
```

- [ ] **Step 5: Commit analyzer**

Run:

```powershell
git add src\specdeck\openapi.py tests\test_openapi.py
git commit -m "feat: add openapi analyzer"
```

### Task 2: FastAPI Connect Routes

**Files:**
- Modify: `src/specdeck/fastapi.py`
- Modify: `src/specdeck/config.py`
- Modify: `tests/test_fastapi.py`

**Interfaces:**
- Consumes: `analyze_openapi(spec: Mapping[str, Any]) -> dict[str, Any]` from Task 1.
- Produces:
  - `mount_specdeck(app, path="/specdeck", ...) -> None`
  - `GET /specdeck` returns HTML.
  - `GET /specdeck/_analysis` returns analyzer JSON.
  - `SpecDeckConfig.analysis_url: str | None`
  - `SpecDeckConfig.request_proxy_url: str | None`

- [ ] **Step 1: Write failing FastAPI route tests**

Replace route-focused expectations in `tests/test_fastapi.py` with tests that include these cases:

```python
def test_mount_specdeck_defaults_to_specdeck_and_preserves_fastapi_docs() -> None:
    app = FastAPI(title="Example API", version="1.2.3")

    @app.get("/items", tags=["items"])
    async def list_items() -> list[str]:
        return ["one"]

    mount_specdeck(app, environment="test")
    client = TestClient(app)

    docs_response = client.get("/docs")
    specdeck_response = client.get("/specdeck")
    analysis_response = client.get("/specdeck/_analysis")

    assert docs_response.status_code == 200
    assert "Swagger UI" in docs_response.text
    assert specdeck_response.status_code == 200
    assert "Example API" in specdeck_response.text
    assert "SwaggerUIBundle" not in specdeck_response.text
    assert analysis_response.status_code == 200
    assert analysis_response.json()["counts"]["endpoints"] == 1
    assert analysis_response.json()["operations"][0]["id"] == "GET /items"
```

Also update the dependency test so it checks `/specdeck` and `/specdeck/_analysis`:

```python
def test_mount_specdeck_applies_dependencies_to_dashboard_analysis_and_openapi() -> None:
    def require_docs_header() -> None:
        raise HTTPException(status_code=401, detail="docs locked")

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    mount_specdeck(
        app,
        dependencies=[Depends(require_docs_header)],
        include_openapi_route=True,
    )
    client = TestClient(app)

    dashboard_response = client.get("/specdeck")
    analysis_response = client.get("/specdeck/_analysis")
    openapi_response = client.get("/openapi.json")

    assert dashboard_response.status_code == 401
    assert analysis_response.status_code == 401
    assert openapi_response.status_code == 401
```

Keep the existing path validation test, but assert the default route is now `/specdeck`.

- [ ] **Step 2: Run FastAPI tests to verify they fail**

Run:

```powershell
uv run pytest tests\test_fastapi.py -q
```

Expected failures:

```text
AssertionError: assert 404 == 200
```

for `/specdeck`, because the adapter still defaults to `/docs` and has no analysis route.

- [ ] **Step 3: Update config fields**

Modify `src/specdeck/config.py` so `SpecDeckConfig` includes:

```python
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
```

Remove `swagger_ui_version` from the dataclass. Renderer tests in Task 3 will cover the absence of Swagger UI assets.

- [ ] **Step 4: Update FastAPI adapter**

Modify `src/specdeck/fastapi.py`:

```python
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
    analysis_path = f"{normalized_path}/_analysis"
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
```

- [ ] **Step 5: Run FastAPI tests**

Run:

```powershell
uv run pytest tests\test_fastapi.py -q
```

Expected:

```text
all tests in tests/test_fastapi.py pass
```

- [ ] **Step 6: Commit FastAPI routes**

Run:

```powershell
git add src\specdeck\fastapi.py src\specdeck\config.py tests\test_fastapi.py
git commit -m "feat: mount standalone specdeck routes"
```

### Task 3: Standalone Renderer And HTML Template

**Files:**
- Modify: `src/specdeck/renderer.py`
- Modify: `src/specdeck/assets/template.html`
- Modify: `tests/test_renderer.py`

**Interfaces:**
- Consumes:
  - `SpecDeckConfig.analysis_url`
  - `SpecDeckConfig.request_proxy_url`
- Produces:
  - HTML containing `window.SpecDeck` with `openapiUrl`, `jsonUrl`, `analysisUrl`, `requestProxyUrl`, `themeStorageKey`, and `tokenStorageKey`.
  - HTML with dashboard containers: `api-section-tree`, `endpoint-list`, `quality-list`, `schema-list`, `operation-detail`, `request-runner`.

- [ ] **Step 1: Write failing renderer tests**

Update `tests/test_renderer.py` so standalone behavior is explicit:

```python
def test_render_specdeck_html_is_standalone_and_does_not_load_swagger_ui() -> None:
    html = render_specdeck_html()

    assert "SwaggerUIBundle" not in html
    assert "swagger-ui-dist" not in html
    assert 'id="swagger-ui"' not in html
    assert 'id="endpoint-list"' in html
    assert 'id="quality-list"' in html
    assert 'id="schema-list"' in html
    assert 'id="operation-detail"' in html
    assert 'id="request-runner"' in html
```

Add config rendering coverage:

```python
def test_render_specdeck_html_includes_adapter_config() -> None:
    html = render_specdeck_html(
        openapi_url="/custom/openapi.json",
        analysis_url="/custom/specdeck/_analysis",
        request_proxy_url=None,
    )

    assert 'openapiUrl: "/custom/openapi.json"' in html
    assert 'analysisUrl: "/custom/specdeck/_analysis"' in html
    assert "requestProxyUrl: null" in html
```

Remove or rewrite tests that assert Swagger UI-specific CSS, `SwaggerUIBundle`, `swagger_ui_version`, or `#swagger-ui`.

- [ ] **Step 2: Run renderer tests to verify they fail**

Run:

```powershell
uv run pytest tests\test_renderer.py -q
```

Expected failures:

```text
AssertionError: assert 'SwaggerUIBundle' not in html
```

- [ ] **Step 3: Update renderer replacements**

Modify `src/specdeck/renderer.py`:

```python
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
```

Change `_json_script_literal` to accept `object`:

```python
def _json_script_literal(value: object) -> str:
    return json.dumps(value).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
```

- [ ] **Step 4: Replace template with standalone containers**

Modify `src/specdeck/assets/template.html` so it has no Swagger UI CDN links and no Swagger UI script. Keep the existing shell, header, auth modal, and theme bootstrapping, but replace the explorer body with:

```html
<section class="dashboard-grid" aria-label="API dashboard">
  <article class="panel panel-large">
    <div class="panel-header">
      <div>
        <h3>Endpoint Inventory</h3>
        <p>Search and inspect operations from the OpenAPI document.</p>
      </div>
      <input class="search-input" id="endpoint-search" type="search" placeholder="Search endpoints">
    </div>
    <div class="endpoint-list" id="endpoint-list"></div>
  </article>

  <article class="panel">
    <div class="panel-header">
      <div>
        <h3>Quality Checks</h3>
        <p>Issues detected from the OpenAPI description.</p>
      </div>
    </div>
    <div class="quality-list" id="quality-list"></div>
  </article>

  <article class="panel">
    <div class="panel-header">
      <div>
        <h3>Schemas</h3>
        <p>Component models exposed by the API.</p>
      </div>
    </div>
    <div class="schema-list" id="schema-list"></div>
  </article>
</section>

<section class="operation-workspace" aria-label="Operation workspace">
  <article class="panel operation-detail" id="operation-detail"></article>
  <article class="panel request-runner" id="request-runner"></article>
</section>
```

Update `window.SpecDeck` config:

```html
<script>
  window.SpecDeck = {
    openapiUrl: __OPENAPI_URL__,
    jsonUrl: __JSON_URL__,
    analysisUrl: __ANALYSIS_URL__,
    requestProxyUrl: __REQUEST_PROXY_URL__,
    themeStorageKey: __THEME_STORAGE_KEY__,
    tokenStorageKey: __TOKEN_STORAGE_KEY__
  };
</script>
```

- [ ] **Step 5: Run renderer tests**

Run:

```powershell
uv run pytest tests\test_renderer.py -q
```

Expected:

```text
all tests in tests/test_renderer.py pass
```

- [ ] **Step 6: Commit renderer and template**

Run:

```powershell
git add src\specdeck\renderer.py src\specdeck\assets\template.html tests\test_renderer.py
git commit -m "feat: render standalone dashboard shell"
```

### Task 4: Standalone JavaScript Dashboard

**Files:**
- Modify: `src/specdeck/assets/specdeck.js`
- Modify: `tests/test_renderer.py`

**Interfaces:**
- Consumes:
  - `window.SpecDeck.openapiUrl`
  - `window.SpecDeck.analysisUrl`
  - `window.SpecDeck.requestProxyUrl`
  - analyzer JSON shape from Task 1.
- Produces:
  - `window.SpecDeckUI.extractOperations(spec)`
  - `window.SpecDeckUI.buildRequestUrl(baseUrl, path, pathValues, queryValues)`
  - `window.SpecDeckUI.resolveServers(spec)`
  - rendered endpoint inventory, quality list, schema list, operation detail, and request runner.

- [ ] **Step 1: Write failing JavaScript helper test through pytest**

Add a test to `tests/test_renderer.py` that executes pure helpers with Node, following the existing Node pattern:

```python
def test_standalone_js_exposes_openapi_helpers() -> None:
    if shutil.which("node") is None:
        pytest.skip("Node.js is required to execute SpecDeck's browser helpers")

    asset_path = str(files("specdeck.assets").joinpath("specdeck.js"))
    script = textwrap.dedent(
        f"""
        global.window = {{ SpecDeck: {{}}, addEventListener: () => {{}} }};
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
              get: {{
                summary: "Get order",
                tags: ["orders"],
                parameters: [
                  {{ name: "order_id", in: "path", required: true, schema: {{ type: "integer" }} }},
                  {{ name: "expand", in: "query", schema: {{ type: "string" }} }}
                ],
                responses: {{ "200": {{ description: "OK" }} }}
              }}
            }}
          }}
        }};

        const operations = window.SpecDeckUI.extractOperations(spec);
        const url = window.SpecDeckUI.buildRequestUrl(
          "https://api.example.test",
          "/orders/{{order_id}}",
          {{ order_id: "42" }},
          {{ expand: "items" }}
        );
        console.log(JSON.stringify({{
          count: operations.length,
          id: operations[0].id,
          servers: window.SpecDeckUI.resolveServers(spec),
          url
        }}));
        """
    )
    result = subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)

    output = json.loads(result.stdout)

    assert output == {
        "count": 1,
        "id": "GET /orders/{order_id}",
        "servers": ["https://api.example.test"],
        "url": "https://api.example.test/orders/42?expand=items",
    }
```

- [ ] **Step 2: Run helper test to verify it fails**

Run:

```powershell
uv run pytest tests\test_renderer.py -q -k standalone_js
```

Expected:

```text
TypeError: Cannot read properties of undefined
```

because `window.SpecDeckUI` does not exist yet.

- [ ] **Step 3: Replace Swagger bootstrapping with standalone helpers**

In `src/specdeck/assets/specdeck.js`, remove all `SwaggerUIBundle` setup and create these top-level helpers before DOM rendering:

```javascript
const operationMethods = new Set(["get", "post", "put", "patch", "delete", "options", "head", "trace"]);

const extractOperations = (spec) => {
  const operations = [];
  Object.entries(spec.paths || {}).forEach(([path, methods]) => {
    Object.entries(methods || {}).forEach(([method, operation]) => {
      const methodKey = method.toLowerCase();
      if (!operationMethods.has(methodKey) || !operation) {
        return;
      }
      operations.push({
        id: `${methodKey.toUpperCase()} ${path}`,
        method: methodKey.toUpperCase(),
        path,
        summary: operation.summary || operation.operationId || "",
        description: operation.description || "",
        tags: Array.isArray(operation.tags) ? operation.tags : [],
        deprecated: Boolean(operation.deprecated),
        parameters: Array.isArray(operation.parameters) ? operation.parameters : [],
        requestBody: operation.requestBody || null,
        responses: operation.responses || {},
        security: operation.security
      });
    });
  });
  return operations;
};

const resolveServers = (spec) => {
  const servers = Array.isArray(spec.servers) ? spec.servers : [];
  const urls = servers.map((server) => server && server.url).filter(Boolean);
  return urls.length ? urls : [window.location.origin];
};

const buildRequestUrl = (baseUrl, path, pathValues = {}, queryValues = {}) => {
  const normalizedBase = String(baseUrl || "").replace(/\/$/, "");
  let resolvedPath = String(path || "");
  Object.entries(pathValues).forEach(([name, value]) => {
    resolvedPath = resolvedPath.replace(`{${name}}`, encodeURIComponent(value));
  });
  const url = new URL(`${normalizedBase}${resolvedPath.startsWith("/") ? "" : "/"}${resolvedPath}`);
  Object.entries(queryValues).forEach(([name, value]) => {
    if (value !== undefined && value !== null && String(value) !== "") {
      url.searchParams.set(name, value);
    }
  });
  return url.toString();
};

window.SpecDeckUI = {
  extractOperations,
  resolveServers,
  buildRequestUrl
};
```

- [ ] **Step 4: Add dashboard data loading**

Add a startup function that:

```javascript
Promise.all([
  fetch(openapiUrl, { credentials: "same-origin" }).then((response) => response.json()),
  analysisUrl
    ? fetch(analysisUrl, { credentials: "same-origin" }).then((response) => response.ok ? response.json() : null)
    : Promise.resolve(null)
])
  .then(([spec, analysis]) => {
    const operations = extractOperations(spec);
    renderStats(spec, analysis, operations);
    renderSectionTreeFromAnalysis(analysis, operations);
    renderEndpointList(operations, analysis);
    renderQualityList(analysis);
    renderSchemaList(spec);
    selectOperation(operations[0], spec, analysis);
  })
  .catch(() => {
    renderLoadError();
  });
```

Implement these exact render targets:

- `stat-endpoints`
- `stat-tags`
- `stat-schemas`
- `stat-auth`
- `api-section-tree`
- `endpoint-list`
- `quality-list`
- `schema-list`
- `operation-detail`
- `request-runner`

- [ ] **Step 5: Add operation selection and request runner**

The request runner must render:

- server select from `resolveServers(spec)`
- path inputs for parameters where `parameter.in === "path"`
- query inputs for parameters where `parameter.in === "query"`
- header inputs for parameters where `parameter.in === "header"`
- JSON body textarea when `operation.requestBody` exists
- bearer/API token textarea connected to the existing auth modal storage key
- Send button
- response status, duration, headers, and body containers

Direct fetch behavior:

```javascript
const started = performance.now();
const response = await fetch(url, {
  method: operation.method,
  headers,
  body: bodyText && !["GET", "HEAD"].includes(operation.method) ? bodyText : undefined,
  credentials: "same-origin"
});
const duration = Math.round(performance.now() - started);
const responseText = await response.text();
```

When fetch throws, render:

```text
Request failed in the browser. Check CORS, network access, and authentication.
```

- [ ] **Step 6: Run JavaScript helper test**

Run:

```powershell
uv run pytest tests\test_renderer.py -q -k standalone_js
```

Expected:

```text
1 passed
```

- [ ] **Step 7: Commit standalone JavaScript**

Run:

```powershell
git add src\specdeck\assets\specdeck.js tests\test_renderer.py
git commit -m "feat: add standalone dashboard behavior"
```

### Task 5: Standalone Dashboard CSS

**Files:**
- Modify: `src/specdeck/assets/specdeck.css`
- Modify: `tests/test_renderer.py`

**Interfaces:**
- Consumes: template class names from Task 3 and DOM generated by Task 4.
- Produces: responsive styling for panels, endpoint rows, quality issues, schema rows, operation detail, and request runner.

- [ ] **Step 1: Write failing CSS regression test**

Add to `tests/test_renderer.py`:

```python
def test_render_specdeck_html_uses_standalone_dashboard_styles() -> None:
    html = render_specdeck_html()

    assert ".swagger-ui" not in html
    assert ".endpoint-list" in html
    assert ".operation-row" in html
    assert ".quality-item" in html
    assert ".schema-item" in html
    assert ".request-runner" in html
    assert ".runner-grid" in html
```

- [ ] **Step 2: Run CSS test to verify it fails**

Run:

```powershell
uv run pytest tests\test_renderer.py -q -k standalone_dashboard_styles
```

Expected:

```text
AssertionError: assert '.swagger-ui' not in html
```

- [ ] **Step 3: Remove Swagger-specific CSS**

In `src/specdeck/assets/specdeck.css`, remove selectors that start with or contain:

```text
.swagger-ui
#swagger-ui
.swagger-frame
.browser-bar
.browser-dots
.browser-url
```

Keep the root variables, shell, sidebar, topbar, stats, modal, and responsive basics.

- [ ] **Step 4: Add standalone dashboard CSS**

Add these class groups to `src/specdeck/assets/specdeck.css`:

```css
.dashboard-grid {
  display: grid;
  gap: 16px;
  grid-template-columns: minmax(0, 1.35fr) minmax(280px, 0.65fr);
}

.panel {
  background: var(--surface-low);
  border: 1px solid var(--border-muted);
  border-radius: 8px;
  box-shadow: var(--panel-shadow);
  min-width: 0;
  padding: 18px;
}

.panel-large {
  grid-row: span 2;
}

.panel-header {
  align-items: flex-start;
  display: flex;
  gap: 14px;
  justify-content: space-between;
  margin-bottom: 14px;
}

.panel-header h3 {
  font-family: "Public Sans", system-ui, sans-serif;
  font-size: 20px;
  font-weight: 800;
  letter-spacing: 0;
  margin: 0;
}

.panel-header p {
  color: var(--muted);
  font-size: 13px;
  line-height: 1.45;
  margin: 4px 0 0;
}

.search-input,
.runner-input,
.runner-select,
.runner-textarea {
  background: var(--surface-lowest);
  border: 1px solid var(--border-soft);
  border-radius: 8px;
  color: var(--text);
  outline: 0;
  padding: 10px 11px;
}

.search-input:focus,
.runner-input:focus,
.runner-select:focus,
.runner-textarea:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--focus-ring);
}

.endpoint-list,
.quality-list,
.schema-list {
  display: grid;
  gap: 8px;
}

.operation-row,
.quality-item,
.schema-item {
  background: var(--surface-lowest);
  border: 1px solid var(--border-muted);
  border-radius: 8px;
  color: var(--text);
  display: grid;
  gap: 7px;
  padding: 12px;
}

.operation-row {
  cursor: pointer;
  text-align: left;
  width: 100%;
}

.operation-row:hover,
.operation-row.active {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--focus-ring);
}

.method-badge {
  border-radius: 6px;
  color: #ffffff;
  display: inline-flex;
  font-family: "Public Sans", system-ui, sans-serif;
  font-size: 11px;
  font-weight: 800;
  justify-content: center;
  min-width: 58px;
  padding: 5px 7px;
}

.method-get { background: var(--primary); }
.method-post { background: var(--success); }
.method-put,
.method-patch { background: var(--warning); }
.method-delete { background: var(--danger); }
.method-options,
.method-head,
.method-trace { background: var(--muted-soft); }

.operation-path {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 13px;
  overflow-wrap: anywhere;
}

.operation-summary,
.quality-message,
.schema-meta {
  color: var(--muted);
  font-size: 13px;
}

.operation-workspace {
  display: grid;
  gap: 16px;
  grid-template-columns: minmax(0, 0.95fr) minmax(320px, 1.05fr);
  margin-top: 16px;
}

.detail-section {
  border-top: 1px solid var(--border-muted);
  display: grid;
  gap: 8px;
  padding-top: 14px;
}

.detail-section:first-child {
  border-top: 0;
  padding-top: 0;
}

.runner-grid {
  display: grid;
  gap: 12px;
}

.runner-field {
  display: grid;
  gap: 6px;
}

.runner-field label {
  color: var(--muted);
  font-family: "Public Sans", system-ui, sans-serif;
  font-size: 12px;
  font-weight: 700;
}

.runner-textarea {
  min-height: 118px;
  resize: vertical;
}

.response-box {
  background: var(--code-bg);
  border: 1px solid var(--border-muted);
  border-radius: 8px;
  color: var(--text);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px;
  overflow: auto;
  padding: 12px;
  white-space: pre-wrap;
}

@media (max-width: 1100px) {
  .dashboard-grid,
  .operation-workspace {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **Step 5: Run CSS regression test**

Run:

```powershell
uv run pytest tests\test_renderer.py -q -k standalone_dashboard_styles
```

Expected:

```text
1 passed
```

- [ ] **Step 6: Commit CSS**

Run:

```powershell
git add src\specdeck\assets\specdeck.css tests\test_renderer.py
git commit -m "style: add standalone dashboard layout"
```

### Task 6: Demo App And Documentation

**Files:**
- Modify: `examples/fastapi_app.py`
- Modify: `README.md`
- Modify: `CHANGELOG.md`
- Modify: `tests/test_fastapi.py`

**Interfaces:**
- Consumes: default `mount_specdeck(app)` behavior from Task 2.
- Produces:
  - demo app keeps `/docs`
  - demo app adds `/specdeck`
  - docs explain additive standalone Connect Mode

- [ ] **Step 1: Write failing demo route test**

Update `tests/test_fastapi.py`:

```python
def test_demo_app_keeps_swagger_docs_and_adds_specdeck() -> None:
    client = TestClient(demo_app)

    docs_response = client.get("/docs")
    specdeck_response = client.get("/specdeck")
    analysis_response = client.get("/specdeck/_analysis")

    assert docs_response.status_code == 200
    assert "Swagger UI" in docs_response.text
    assert specdeck_response.status_code == 200
    assert "SpecDeck Demo API" in specdeck_response.text
    assert "SwaggerUIBundle" not in specdeck_response.text
    assert analysis_response.status_code == 200
    assert analysis_response.json()["counts"]["endpoints"] >= 7
```

- [ ] **Step 2: Run demo route test to verify it fails**

Run:

```powershell
uv run pytest tests\test_fastapi.py -q -k demo_app_keeps_swagger_docs_and_adds_specdeck
```

Expected:

```text
AssertionError: assert 404 == 200
```

for `/docs`, because the demo currently disables default docs.

- [ ] **Step 3: Update demo app**

Modify `examples/fastapi_app.py` so the FastAPI constructor keeps default docs:

```python
app = FastAPI(
    title="SpecDeck Demo API",
    description="Tiny app showing SpecDeck mounted beside the default Swagger docs.",
    version="0.1.0",
)
```

Keep:

```python
mount_specdeck(app, environment="local")
```

- [ ] **Step 4: Update README quickstart**

Change the FastAPI quickstart to:

````markdown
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

SpecDeck reads the existing OpenAPI document and does not replace Swagger UI, ReDoc, or `/openapi.json`.
````

Add a short positioning section:

```markdown
## Connect Mode

Connect Mode is the default v1 integration. SpecDeck mounts a standalone `/specdeck` dashboard beside an existing API and reads the app's OpenAPI document. The dashboard is not a Swagger UI wrapper and does not load Swagger UI assets.
```

- [ ] **Step 5: Update changelog**

Add at the top of `CHANGELOG.md`:

```markdown
## Unreleased

- Changed the default FastAPI mount path to `/specdeck`.
- Added standalone Connect Mode design: SpecDeck now renders its own dashboard instead of wrapping Swagger UI.
- Added OpenAPI analysis for endpoint inventory, auth summary, quality checks, schemas, and operation grouping.
- Added `/specdeck/_analysis` for FastAPI integrations.
```

- [ ] **Step 6: Run docs/demo tests**

Run:

```powershell
uv run pytest tests\test_fastapi.py -q
```

Expected:

```text
all tests in tests/test_fastapi.py pass
```

- [ ] **Step 7: Commit docs and demo**

Run:

```powershell
git add examples\fastapi_app.py README.md CHANGELOG.md tests\test_fastapi.py
git commit -m "docs: document standalone connect mode"
```

### Task 7: Full Verification

**Files:**
- No source files unless verification exposes failures.

**Interfaces:**
- Consumes all tasks.
- Produces evidence that SpecDeck is standalone, tested, linted, and docs routes are preserved.

- [ ] **Step 1: Run full test suite**

Run:

```powershell
uv run pytest -q
```

Expected:

```text
all tests pass
```

- [ ] **Step 2: Run lint**

Run:

```powershell
uv run ruff check .
```

Expected:

```text
All checks passed!
```

- [ ] **Step 3: Run format check**

Run:

```powershell
uv run ruff format --check .
```

Expected:

```text
would be left unchanged
```

- [ ] **Step 4: Inspect rendered HTML for Swagger remnants**

Run:

```powershell
rg "SwaggerUIBundle|swagger-ui-dist|id=\"swagger-ui\"|\\.swagger-ui" src tests README.md
```

Expected:

```text
No matches.
```

If README keeps historical comparison text that mentions Swagger UI, narrow the verification command to assets and renderer tests:

```powershell
rg "SwaggerUIBundle|swagger-ui-dist|id=\"swagger-ui\"|\\.swagger-ui" src tests
```

Expected:

```text
No matches.
```

- [ ] **Step 5: Inspect git status**

Run:

```powershell
git status --short
```

Expected:

```text
clean except for unrelated pre-existing local edits that were deliberately not part of this implementation
```

- [ ] **Step 6: Commit verification fixes if any were needed**

If Step 1, Step 2, Step 3, or Step 4 required source/test fixes, commit them:

```powershell
git add src tests examples README.md CHANGELOG.md
git commit -m "test: verify standalone connect mode"
```

If no fixes were needed, do not create an empty commit.

---

## Self-Review

Spec coverage:

- Additive `/specdeck` route: Task 2.
- Preserve `/docs`, `/redoc`, `/openapi.json`: Tasks 2 and 6.
- No Swagger UI dependency: Tasks 3, 4, 5, and 7.
- OpenAPI analyzer: Task 1.
- `/specdeck/_analysis`: Task 2.
- Overview, endpoint inventory, quality checks, schema browser, operation detail: Tasks 3, 4, and 5.
- Native request runner: Task 4.
- Security dependencies protect dashboard and analysis: Task 2.
- Error handling for failed OpenAPI/analyzer fetch: Task 4.
- Docs and demo update: Task 6.

Placeholder scan:

- The plan has concrete task steps, named files, named interfaces, and exact commands.

Type consistency:

- `analyze_openapi(spec: Mapping[str, Any]) -> dict[str, Any]` is defined in Task 1 and used in Task 2.
- `SpecDeckConfig.analysis_url` and `SpecDeckConfig.request_proxy_url` are defined in Task 2 and used in Task 3.
- `window.SpecDeckUI.extractOperations`, `window.SpecDeckUI.resolveServers`, and `window.SpecDeckUI.buildRequestUrl` are defined and tested in Task 4.
