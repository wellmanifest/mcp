"""Verify wellmanifest.registry/projection/v1 + sidecar compatibility with wellmanifest.mcp/registry/v1."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError

SCHEMAS = json.loads(files("wellmanifest_mcp").joinpath("schemas/contracts.json").read_text(encoding="utf-8"))
_EFFECT_MAP = {
    "pure": "pure",
    "read": "read",
    "write": "mutating",
    "mutating": "mutating",
}


class ProjectionVerificationError(RuntimeError):
    """Fail-closed verification error for registry projection envelopes."""


def _verify_and_transform_projection(projection_path: Path, sidecar_path: Path) -> dict[str, Any]:
    raw = projection_path.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    meta = json.loads(sidecar_path.read_text(encoding="utf-8"))

    if doc.get("schema") != "wellmanifest.registry/projection/v1":
        raise ProjectionVerificationError("REG-SCHEMA-001: unexpected projection schema")
    if doc.get("authority") != "catalog_only_no_execution_grant" or doc.get("grants_execution_authority") is not False:
        raise ProjectionVerificationError("REG-AUTH-001: projection cannot grant execution authority")
    actual_sha = f"sha256:{hashlib.sha256(raw).digest().hex()}"
    if meta.get("artifactSha256") != actual_sha:
        raise ProjectionVerificationError("REG-DRIFT-001: artifactSha256 mismatch")
    if meta.get("specSha256") != doc.get("spec_sha256"):
        raise ProjectionVerificationError("REG-DRIFT-002: specSha256 mismatch")

    ops = []
    for entry in doc["entries"]:
        raw_effect = (entry.get("effects") or ["read"])[0]
        op = {
            "id": entry["id"],
            "uri": entry["uri"],
            "description": entry["description"],
            "owner": entry["owner"],
            "effect": _EFFECT_MAP[raw_effect],
            "available": entry["available"],
            "deploymentRevision": entry["deploymentRevision"],
            "inputSchema": entry["inputSchema"],
            "outputSchema": entry["outputSchema"],
        }
        if "run" in entry:
            op["run"] = entry["run"]
        ops.append(op)

    return {
        "schema": doc["target_schema"],
        "revision": doc["spec_sha256"],
        "expiresAt": "2026-12-31T00:00:00Z",
        "operations": ops,
    }


def _write_fixture(tmp_path: Path, *, override_proj: dict[str, Any] | None = None, tamper: bool = False) -> tuple[Path, Path]:
    spec_sha = "sha256:" + ("a" * 64)
    proj = {
        "schema": "wellmanifest.registry/projection/v1",
        "target_schema": "wellmanifest.mcp/registry/v1",
        "authority": "catalog_only_no_execution_grant",
        "grants_execution_authority": False,
        "spec_sha256": spec_sha,
        "entries": [
            {
                "id": "route_candidates",
                "uri": "proc://uri-router/query/route",
                "description": "Rank candidate URI processes.",
                "owner": "dockuri/uri-router-rs",
                "effects": ["pure"],
                "available": True,
                "deploymentRevision": "rev-1",
                "inputSchema": {"type": "object", "required": ["query"], "properties": {"query": {"type": "string"}}},
                "outputSchema": {"type": "object", "required": ["status"], "properties": {"status": {"const": "ok"}}},
            },
            {
                "id": "read_status",
                "uri": "proc://uri-router/query/status",
                "description": "Read URI router status.",
                "owner": "dockuri/uri-router-rs",
                "effects": ["read"],
                "available": True,
                "deploymentRevision": "rev-1",
                "inputSchema": {"type": "object"},
                "outputSchema": {"type": "object"},
            },
            {
                "id": "apply_patch",
                "uri": "proc://uri-router/mutate/apply",
                "description": "Mutating write process.",
                "owner": "dockuri/uri-router-rs",
                "effects": ["write"],
                "available": False,
                "deploymentRevision": "rev-1",
                "inputSchema": {"type": "object"},
                "outputSchema": {"type": "object"},
            },
        ],
    }
    if override_proj:
        proj.update(override_proj)

    proj_path = tmp_path / "mcp-registry.json"
    raw = (json.dumps(proj, indent=2) + "\n").encode("utf-8")
    proj_path.write_bytes(raw)
    meta = {
        "schema": "wellmanifest.registry/sidecar/v1",
        "artifactSha256": f"sha256:{hashlib.sha256(raw).hexdigest()}",
        "specSha256": spec_sha,
    }
    if tamper:
        proj_path.write_bytes(raw + b" ")
    meta_path = tmp_path / "mcp-registry.json.meta.json"
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return proj_path, meta_path


def test_registry_projection_transforms_to_valid_mcp_registry(tmp_path: Path) -> None:
    proj_path, meta_path = _write_fixture(tmp_path)
    mcp_doc = _verify_and_transform_projection(proj_path, meta_path)
    Draft202012Validator(SCHEMAS["$defs"]["registry"], format_checker=FormatChecker()).validate(mcp_doc)
    assert [op["effect"] for op in mcp_doc["operations"]] == ["pure", "read", "mutating"]


def test_registry_projection_rejects_drift_authority_and_embedded_run(tmp_path: Path) -> None:
    (tmp_path / "d").mkdir()
    drift_proj, drift_meta = _write_fixture(tmp_path / "d", tamper=True)
    with pytest.raises(ProjectionVerificationError, match="REG-DRIFT-001"):
        _verify_and_transform_projection(drift_proj, drift_meta)

    (tmp_path / "a").mkdir()
    auth_proj, auth_meta = _write_fixture(tmp_path / "a", override_proj={"grants_execution_authority": True})
    with pytest.raises(ProjectionVerificationError, match="REG-AUTH-001"):
        _verify_and_transform_projection(auth_proj, auth_meta)

    (tmp_path / "r").mkdir()
    base_proj, base_meta = _write_fixture(tmp_path / "r")
    doc = json.loads(base_proj.read_text(encoding="utf-8"))
    doc["entries"][0]["run"] = ["echo", "forbidden"]
    raw = json.dumps(doc).encode("utf-8")
    base_proj.write_bytes(raw)
    meta = json.loads(base_meta.read_text(encoding="utf-8"))
    meta["artifactSha256"] = f"sha256:{hashlib.sha256(raw).hexdigest()}"
    base_meta.write_text(json.dumps(meta), encoding="utf-8")
    mcp_doc = _verify_and_transform_projection(base_proj, base_meta)
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMAS["$defs"]["registry"]).validate(mcp_doc)
