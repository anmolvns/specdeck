from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from examples.fastapi_app import app as demo_app
from specdeck.fastapi import mount_specdeck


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


def test_mount_specdeck_can_publish_openapi_route() -> None:
    app = FastAPI(
        title="Private OpenAPI API",
        version="0.2.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    mount_specdeck(app, include_openapi_route=True)

    response = TestClient(app).get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "Private OpenAPI API"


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


def test_mount_specdeck_validates_paths() -> None:
    app = FastAPI()

    try:
        mount_specdeck(app, path="docs")
    except ValueError as exc:
        assert str(exc) == "path must start with '/'"
    else:  # pragma: no cover
        raise AssertionError("Expected invalid path to raise ValueError")


def test_mount_specdeck_handles_root_path_analysis_url() -> None:
    app = FastAPI(docs_url=None, redoc_url=None)
    mount_specdeck(app, path="/")
    client = TestClient(app)

    dashboard_response = client.get("/")
    analysis_response = client.get("/_analysis")

    assert dashboard_response.status_code == 200
    assert 'analysisUrl: "/_analysis"' in dashboard_response.text
    assert analysis_response.status_code == 200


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


def test_demo_app_exposes_crud_and_secured_operations() -> None:
    spec = TestClient(demo_app).get("/openapi.json").json()

    assert "post" in spec["paths"]["/projects"]
    assert "put" in spec["paths"]["/projects/{project_id}"]
    assert "patch" in spec["paths"]["/projects/{project_id}"]
    assert "delete" in spec["paths"]["/projects/{project_id}"]
    assert "get" in spec["paths"]["/secure/profile"]
    assert "post" in spec["paths"]["/secure/tokens/validate"]
    assert "HTTPBearer" in spec["components"]["securitySchemes"]
    assert spec["paths"]["/secure/profile"]["get"]["security"] == [{"HTTPBearer": []}]


def test_demo_secured_api_requires_bearer_token() -> None:
    client = TestClient(demo_app)

    unauthorized = client.get("/secure/profile")
    authorized = client.get("/secure/profile", headers={"Authorization": "Bearer demo-token"})

    assert unauthorized.status_code == 401
    assert authorized.status_code == 200
    assert authorized.json()["token_preview"] == "demo..."
