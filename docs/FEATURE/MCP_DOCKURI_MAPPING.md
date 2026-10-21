---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "mcp-dockuri-mapping",
  "kind": "feature",
  "version": 1,
  "title": "Mapping Dockuri descriptors to registry v1",
  "status": "proposed",
  "owner": "wellmanifest/mcp",
  "scope": "repository",
  "updated": "2026-10-21",
  "source_revision": "5f3fb0a59c475b26a9b3f55ffe661bc29e8d7b41",
  "priority": "P1",
  "evidence": [
    "repo://wellmanifest/mcp/docs/ANALYSIS/MCP_DOCKURI_REUSE_AUDIT.md",
    "repo://dockuri/mcp/src/dockuri_mcp/export.py",
    "repo://dockuri/mcp/tests/test_export.py"
  ]
}
---

# Mapping Dockuri descriptors to registry v1

<!-- docs:section summary -->
## Purpose

A producer that converts Dockuri operation descriptors into
`wellmanifest.mcp/registry/v1` MUST apply this mapping. It closes audit
findings S1 and S2: reuse no longer depends on a hand-written catalog,
and missing contracts stay visible instead of being guessed.

<!-- docs:section details -->
## Mapping rules

| Dockuri | registry/v1 |
|---|---|
| `effects`/`effect` `read`, `pure` | same value |
| `write`, `mutating` | `mutating` |
| `unknown`, missing | `mutating`, `available: false` |
| `inputSchema` null or not an object | placeholder `{"type":"object"}`, `available: false` |
| `outputSchema` null | placeholder `{"type":"object"}`, `available: false` |
| `status` other than `declared` | `available: false`, reason from `status`/`reason` |
| `digest`, or descriptor bytes SHA-256 | `deploymentRevision` |
| URI | `id`: lowercase slug, at most 64 characters, digest suffix when truncated |

`willman.operation/v1` `parameters` maps to a closed input object:
`required: true` flags become `required`, other keys stay property keywords.
Every unavailable entry MUST name each missing contract part in
`unavailableReason`.

A declared contract is necessary but not sufficient. An operation is
available only when the host enables its exact URI after verifying the
deployed runtime. The producer sets `expiresAt` at most 24 hours ahead,
refuses duplicate URIs and enablement of undescribed URIs, and validates
the snapshot with the same rules as the gateway before writing it.

<!-- docs:section validation -->
## Conformance

The reference producer is `python -m dockuri_mcp.export` in dockuri/mcp.
Its tests cover each mapping row, enablement, duplicates and TTL.
An opt-in live canary enrolls only `proc://willgit/worktree/inspect`.
Its read contract is declared in willgit-fleet-rs.

<!-- docs:section risks -->
## Limits

Mapping does not create contracts. Operations without a declared effect and
schemas remain unavailable until their owning package declares them.
URI syntax differences (finding S4) are not normalized: the registry keeps
the URI exactly as Dockuri dispatches it.
