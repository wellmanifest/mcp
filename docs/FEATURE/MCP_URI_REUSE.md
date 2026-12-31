---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "mcp-uri-reuse",
  "kind": "feature",
  "version": 2,
  "title": "MCP URI reuse with local decisions",
  "status": "proposed",
  "owner": "wellmanifest/mcp",
  "scope": "repository",
  "updated": "2026-12-31",
  "source_revision": "1bf16ea7a81cb2c6645f65b73be2999c56e7d87c",
  "priority": "P1",
  "evidence": [
    "repo://wellmanifest/mcp/tests/test_contracts.py",
    "repo://wellmanifest/mcp/src/wellmanifest_mcp/schemas/contracts.json"
  ]
}
---

# MCP URI reuse standard

<!-- docs:section summary -->
## Ownership

wellmanifest/mcp owns registry/configuration schemas, normative behavior and
schema conformance. [dockuri/mcp](https://github.com/dockuri/mcp) owns the server,
local model adapters, executor, journal, package entrypoint and live examples.
The standard wheel has no executable Python modules or runtime dependencies.

<!-- docs:section details -->
## Contract

Consumers MUST retain operation ID, URI, owner, effect, availability, deployment
revision, expiry and input/output schemas. IDs and URIs MUST be unique. An
unavailable operation MUST have a reason. Embedded schemas MUST be valid Draft
2020-12 without references; inputs MUST describe objects. Expired snapshots MUST
be refused. Shape validation alone does not enforce these semantic invariants.

`registry_search` returns relevant available operations and the catalog digest.
It MUST NOT fill an empty result with unrelated operations. `task_plan` returns
an advisory existing ID or abstention, never authority. Local System One choices
require a valid distribution, threshold and margin; provider confidence fields
are not interchangeable. Ollama is an explicit generative alternative and MUST
NOT claim calibrated probability. Hosted fallback is outside this contract.

`task_execute` MUST recheck the current digest, freshness, declared effect, host
allowlist and input schema. The initial runtime permits only `read` and `pure`.
Mutations require their existing protected owner/controller. Catalog entries
contain no commands. Unknown effects MUST NOT default to read/pure.

Execution results MUST preserve nested failures. `completed` requires explicit
successful downstream execution evidence. A schema-valid response without that
evidence is `returned`; interruption or ambiguous output is `uncertain`.
`task_status` observes the durable receipt. Identical request IDs bind the exact
catalog/operation/input, replay prior outcomes and MUST NOT repeat uncertain
operations automatically. Receipts are not signatures or merge approvals.

The schema-only distribution remains `wellmanifest-mcp==0.1.0`; JSON wire IDs
remain unchanged. The previously unpublished prototype entrypoint
`wellmanifest_mcp.mcp` is removed. Install `dockuri-mcp-gateway` and use that
command; the existing downstream `dockuri-mcp` command is distinct.

### Single-file scenario profile (`cotutorial.md` / `COTUTORIAL.md` / `*.cotutorial.md`)

When an MCP server exposes file-backed runbooks alongside CLI parity:

- A read-only planning tool (for example `markdown_plan`) accepts `{"path": "..."}`
  with `additionalProperties: false`, extracts and validates the single fenced
  `json` plan block, computes execution waves, and MUST return
  `execution_authorized: false`. It MUST NOT execute embedded shell blocks or
  mutate external state.
- Any mutating execution of a scenario file MUST route through the grant-bound
  execution surface (separate tool/profile requiring an explicit owner grant,
  contract check, and exact-input receipt), preserving strict read/mutate
  separation with the CLI (`cotutorial verify` vs `cotutorial run`).

<!-- docs:section validation -->
## Conformance

`tests/test_contracts.py` checks schema validity, the disabled example and missing
admission fields. Runtime conformance belongs to dockuri/mcp and tests semantic
invariants, local model protocol, stdio transport, replay and failure handling.
Its live example probes Dockuri before enabling an expiring router entry.

Build the standard wheel and inspect its contents: only JSON schemas and package
metadata may remain. The runtime MUST consume this dependency without duplicating
schemas. Managed governance and documentation checks remain required.

<!-- docs:section risks -->
## Remaining autonomy work

A published contract does not deploy Jev/System One, install missing connectors,
expose Willman campaign controls or establish protected merge approval. Those
require the owning runtime and independent controller. Registry producers need
real runtime availability evidence. Representative PL/EN calibration, p50/p95
latency and end-to-end delivery measurements are still needed before claiming
faster autonomous development. Reverting the split requires reinstalling the
previous local prototype; no existing service is changed by this standard.
