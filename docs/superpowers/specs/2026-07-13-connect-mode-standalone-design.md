# SpecDeck Connect Mode Standalone Design

Date: 2026-07-13

## Summary

SpecDeck v1 will start with Connect Mode: a developer adds SpecDeck to an existing API application, and SpecDeck mounts a new dashboard endpoint that reads the application's existing OpenAPI document.

SpecDeck must be additive. It must not replace, mutate, hide, or depend on the application's existing Swagger UI, ReDoc, or OpenAPI routes. If an application already exposes `/docs`, `/redoc`, or `/openapi.json`, those routes continue to work exactly as before.

The default SpecDeck endpoint will be `/specdeck`.

## Product Position

SpecDeck is a standalone API management dashboard for large APIs. It uses OpenAPI as the source of truth, but it is not a Swagger UI skin.

The v1 user promise:

> Keep your existing API docs. Add `/specdeck` to get a standalone dashboard for inventory, quality checks, auth insight, and request testing.

## Goals

- Add SpecDeck beside existing docs at `/specdeck`.
- Read an existing OpenAPI JSON or YAML source.
- Render a standalone dashboard without Swagger UI.
- Provide API inventory for endpoints, tags, schemas, auth, and deprecations.
- Provide quality checks for large API surfaces.
- Provide a native request runner for simple endpoint testing.
- Keep the implementation small enough to ship as a Python package first.
- Define a framework-neutral adapter contract for future Node, Java, and Docker integrations.

## Non-Goals

- Do not replace `/docs` by default.
- Do not require Swagger UI.
- Do not embed Swagger UI inside SpecDeck.
- Do not generate OpenAPI for every framework in v1.
- Do not build the central multi-API platform in v1.
- Do not add accounts, teams, cloud sync, billing, or persistent organization management in v1.

## Default Routing

For a FastAPI application with default docs enabled:

```text
/docs          existing Swagger UI, unchanged
/redoc         existing ReDoc, unchanged
/openapi.json  existing OpenAPI schema, unchanged
/specdeck      new SpecDeck dashboard
```

FastAPI usage:

```python
from fastapi import FastAPI
from specdeck.fastapi import mount_specdeck

app = FastAPI()

mount_specdeck(app)
```

Explicit usage:

```python
mount_specdeck(
    app,
    path="/specdeck",
    openapi_url="/openapi.json",
    title="Orders API",
    environment="local",
)
```

## Architecture

SpecDeck v1 has three clear layers.

### 1. OpenAPI Source Layer

The source layer only answers: where is the OpenAPI document?

For FastAPI, the default source is `app.openapi_url` or `/openapi.json`.

Future adapters will provide equivalent defaults:

```text
Express or NestJS  /openapi.json, /api-json, or user-provided URL
Spring Boot        /v3/api-docs
Docker             remote URL or mounted OpenAPI file
```

### 2. Analysis Layer

The analysis layer converts an OpenAPI document into dashboard-ready data.

Initial analysis output:

- endpoint count
- method counts
- tag count
- schema count
- security scheme summary
- deprecated endpoint list
- unprotected endpoint list
- missing operation summary list
- missing success response schema list
- duplicate or weak tag warnings
- module/domain grouping derived from tags and paths

The analyzer should be framework-neutral. It accepts parsed OpenAPI data and returns structured JSON.

### 3. Standalone UI Layer

The UI layer renders SpecDeck directly from OpenAPI and analyzer output.

It must not use Swagger UI. It should include:

- overview dashboard
- endpoint inventory
- operation detail view
- schema browser
- auth overview
- quality checks
- native request runner

The first implementation can remain a static asset bundle served by Python:

```text
template.html
specdeck.css
specdeck.js
```

The design should keep the assets portable so future adapters can serve the same bundle from npm, Maven, Docker, or CDN packages.

## Adapter Contract

Every language adapter should provide the same small config object to the UI:

```json
{
  "openapiUrl": "/openapi.json",
  "analysisUrl": "/specdeck/_analysis",
  "title": "Orders API",
  "environment": "local",
  "requestProxyUrl": null
}
```

Required fields:

- `openapiUrl`: URL for the OpenAPI document.
- `title`: display title.

Optional fields:

- `analysisUrl`: precomputed analyzer endpoint. If omitted, the UI can analyze in the browser.
- `environment`: local, staging, production, or a user label.
- `requestProxyUrl`: future endpoint for server-side request execution.

## Data Flow

```text
Developer opens /specdeck
  -> SpecDeck HTML loads
  -> UI fetches OpenAPI from openapiUrl
  -> UI fetches analysis from analysisUrl, or analyzes locally
  -> Dashboard renders inventory, checks, schemas, and operations
  -> User opens an operation
  -> Native request runner builds and sends request
```

For v1, the request runner can send browser requests directly to allowed API servers. If CORS or auth blocks browser execution, SpecDeck should show the exact reason and provide a copyable request.

Server-side proxying is useful later but should not be required for the first Connect Mode release.

## Dashboard Views

### Overview

Shows high-signal API health:

- endpoints
- tags
- schemas
- auth schemes
- deprecated endpoints
- unprotected endpoints
- quality score

### Endpoint Inventory

Shows a searchable table or split list:

- method
- path
- summary
- tags
- auth status
- deprecated status
- response status coverage

### Operation Detail

Shows:

- method and path
- summary and description
- parameters
- request body schema
- responses
- security requirements
- examples when available
- request runner

### Schema Browser

Shows component schemas and relationships.

Initial v1 can focus on readable schema trees. Deep graph visualization can come later.

### Quality Checks

Shows grouped issues:

- missing summary
- missing operation id
- missing success response
- missing response schema
- deprecated endpoints
- unauthenticated endpoints
- duplicate tags
- inconsistent path naming

Each issue should link back to the affected operation.

## Request Runner

SpecDeck's request runner should be native, not Swagger-powered.

V1 capabilities:

- choose server URL
- edit path parameters
- edit query parameters
- edit headers
- edit JSON body
- apply bearer token or API key
- send request with `fetch`
- view status, duration, headers, and response body

Limitations:

- Browser CORS rules apply.
- Cookie/session behavior depends on same-origin settings.
- Complex OAuth flows are out of scope for v1.

## Security

SpecDeck must not add authentication by default. The host application controls access.

The FastAPI adapter should continue to accept dependencies:

```python
mount_specdeck(
    app,
    dependencies=[Depends(require_docs_access)],
)
```

Those dependencies protect:

- `/specdeck`
- optional `/specdeck/_analysis`

SpecDeck may store local bearer/API-key values in browser local storage only when the user opts in.

## Error Handling

The dashboard should handle:

- OpenAPI URL returns 404
- OpenAPI URL returns invalid JSON/YAML
- OpenAPI document is valid JSON but not OpenAPI
- CORS blocks request runner
- auth prevents loading OpenAPI
- analyzer endpoint fails

Errors should be shown inside `/specdeck` without affecting the host API.

## Testing Strategy

Python tests:

- renderer escapes metadata safely
- default path is `/specdeck`
- FastAPI mount preserves existing `/docs`
- FastAPI mount reads existing `app.openapi_url`
- analyzer returns expected counts and warnings
- protected SpecDeck routes use provided dependencies

JavaScript tests:

- OpenAPI parsing extracts operations
- quality checks detect missing metadata
- request runner builds URLs correctly
- auth headers are applied only when configured

Integration tests:

- demo FastAPI app exposes `/docs`, `/openapi.json`, and `/specdeck`
- `/docs` remains unchanged after mounting SpecDeck
- `/specdeck` works without loading Swagger UI assets

## Release Plan

### Milestone 1: Standalone FastAPI Connect Mode

- Change default path to `/specdeck`.
- Remove Swagger UI dependency from SpecDeck UI.
- Add OpenAPI analyzer.
- Add standalone endpoint inventory and operation details.
- Add basic native request runner.
- Keep existing Swagger `/docs` untouched.

### Milestone 2: Portable Asset Contract

- Formalize static asset config.
- Package the UI so it can be served by other adapters.
- Document adapter responsibilities.

### Milestone 3: Node Adapter

- Publish `@specdeck/express`.
- Add optional NestJS helper.
- Reuse the same static UI bundle.

### Milestone 4: Spring Boot Starter

- Publish `specdeck-spring-boot-starter`.
- Default to `/v3/api-docs`.
- Serve the same static UI bundle at `/specdeck`.

### Milestone 5: Platform Mode

- Add standalone server or Docker image.
- Connect many APIs by URL or uploaded OpenAPI file.
- Add version snapshots and diffs.

## Implementation Decisions

- The first standalone UI will stay as plain JavaScript, CSS, and HTML to match the existing package and avoid adding a frontend build step in v1.
- The FastAPI adapter will expose analyzer output from Python at `/specdeck/_analysis`.
- Browser-side analysis can be added later for non-Python adapters, but it is not required for the first implementation.
- The request runner will use direct browser `fetch` in v1. A same-origin server proxy is deferred to v2.

## Approved Direction

The approved direction is:

- Start with Connect Mode.
- Add a new `/specdeck` endpoint.
- Preserve existing `/docs`, Swagger UI, ReDoc, and OpenAPI routes.
- Build SpecDeck as a standalone dashboard.
- Do not build on top of Swagger UI.
