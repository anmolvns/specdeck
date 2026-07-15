from __future__ import annotations

from specdeck.openapi import QUALITY_PENALTIES, analyze_openapi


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
                                    "schema": {
                                        "type": "array",
                                        "items": {"$ref": "#/components/schemas/Order"},
                                    }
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
    assert 100 - sum(QUALITY_PENALTIES[issue["severity"]] for issue in analysis["issues"]) == 58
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
