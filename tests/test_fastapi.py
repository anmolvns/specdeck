from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from examples.fastapi_app import app as demo_app
from specdeck.fastapi import mount_specdeck


def test_mount_specdeck_serves_dashboard() -> None:
    app = FastAPI(
        title="Example API",
        version="1.2.3",
        docs_url=None,
        redoc_url=None,
    )
    mount_specdeck(app, path="/docs", environment="test")

    response = TestClient(app).get("/docs")

    assert response.status_code == 200
    assert "Example API" in response.text
    assert "SwaggerUIBundle" in response.text
    assert "specdeck-bearer-token" in response.text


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


def test_mount_specdeck_applies_dependencies_to_docs_and_openapi() -> None:
    def require_docs_header() -> None:
        raise HTTPException(status_code=401, detail="docs locked")

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    mount_specdeck(
        app,
        dependencies=[Depends(require_docs_header)],
        include_openapi_route=True,
    )
    client = TestClient(app)

    docs_response = client.get("/docs")
    openapi_response = client.get("/openapi.json")

    assert docs_response.status_code == 401
    assert openapi_response.status_code == 401


def test_mount_specdeck_validates_paths() -> None:
    app = FastAPI()

    try:
        mount_specdeck(app, path="docs")
    except ValueError as exc:
        assert str(exc) == "path must start with '/'"
    else:  # pragma: no cover
        raise AssertionError("Expected invalid path to raise ValueError")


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
