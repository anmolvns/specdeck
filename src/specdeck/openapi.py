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
    responses = (
        operation.get("responses") if isinstance(operation.get("responses"), Mapping) else {}
    )
    return sorted(status for status in responses if str(status).startswith(SUCCESS_STATUS_PREFIXES))


def _has_success_response_schema(operation: Mapping[str, Any]) -> bool:
    responses = (
        operation.get("responses") if isinstance(operation.get("responses"), Mapping) else {}
    )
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
    security = operation.get("security", global_security)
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
        add(
            "missing-success-response-schema",
            "warning",
            f"{method} {path} has no 2xx response schema.",
        )
    if not has_tags:
        add("missing-tags", "info", f"{method} {path} has no tags.")
    if not operation["authRequired"]:
        add("unprotected-operation", "warning", f"{method} {path} has no security requirement.")
    if operation["deprecated"]:
        add("deprecated-operation", "info", f"{method} {path} is deprecated.")
    if any(character.isupper() or character == "_" for character in path):
        add(
            "inconsistent-path-naming",
            "info",
            f"{method} {path} uses uppercase characters or underscores.",
        )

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
