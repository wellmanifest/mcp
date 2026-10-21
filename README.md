# wellmanifest/mcp

A standard package and reference MCP facade for reusing registered Dockuri URI
processes with local decisions. It preserves schemas, effects and availability,
separates selection from execution, and records outcomes for safe continuation.

HOME: `wellmanifest` (contracts and conformance). Product service lifecycle belongs
to the adopting runtime owner, such as Subactor. Dockuri owns execution; Willman
owns campaigns; the independent Validator owns publication approval.

```text
Development request → available registry snapshot → local choice / abstention
                                                   ↓ advisory operation ID
Host policy + input contract + current snapshot → Dockuri MCP → execution result
                                                   ↓
                                      durable receipt / uncertain outcome
```

The reference facade exposes four tools:

| Tool | Behavior |
| --- | --- |
| `registry_search` | Return relevant available operations with full schemas, effects and registry digest. |
| `task_plan` | Select a registered ID with a local model; never execute. |
| `task_execute` | Delegate an explicitly enabled read/pure operation to Dockuri. |
| `task_status` | Read the durable result without repeating the effect. |

The registry is a catalog of reusable operations, not the issue/task database.
Willman and Planfile retain task ownership and scheduling. This package does not
create another queue or infer authority from a model score.

## Try the reference implementation

Use Python 3.11+ in an isolated environment:

```sh
python -m venv .venv
.venv/bin/pip install -e '.[test]'
WELLMANIFEST_BASE_SHA=d12a70be5508c3baf5cbfbe09e252c264be3109a .venv/bin/python -m pytest -q
.venv/bin/python -m wellmanifest_mcp.mcp /path/to/host/config.json
```

Create a host-owned configuration (catalog is a path to a refreshed copy of
`examples/registry.json`):

```json
{
  "schema": "wellmanifest.mcp/config/v1",
  "catalog": "registry.json",
  "journal": "~/.local/state/wellmanifest-mcp/reference.sqlite",
  "allowed_uris": [],
  "execution_timeout": 15,
  "decision": {
    "endpoint": "http://127.0.0.1:8000/v1/systemone",
    "model": "multilingual",
    "backend": "systemone",
    "timeout": 10,
    "threshold": 0.85,
    "margin": 0.15
  },
  "dockuri": {
    "command": "dockuri-mcp",
    "args": []
  }
}
```

The final command starts the reference stdio MCP server, which opens one persistent
session with the installed `dockuri-mcp`. A client launches it with that command
and arguments. Configuration paths resolve relative to the configuration file;
`~` is expanded. The configuration is host-owned, never supplied by a tool call.

Examples deliberately contain **no executable enrollment**: the operation has
`available: false`, the host allowlist is empty, and the observation expires.
Copy the files to host runtime storage, verify the actual deployed operation,
record its deployment revision and freshness deadline, and enable its exact URI.
Do not mark a catalog available merely because a connector package is installed.

For local Jev-compatible decisions, configure a self-hosted System One server,
for example Laya, with `backend: systemone`, numeric loopback endpoint
`http://127.0.0.1:8000/v1/systemone`, and its actual model ID. Jev itself is not
bundled. Model weights, deployment and calibration remain separate prerequisites.
See [Laya's server contract](https://github.com/NandhaKishorM/laya#http-server)
and [Kev's API](https://github.com/jaredpalmer/kev#api).

An existing Ollama instance can be used explicitly with `backend: ollama`,
`endpoint: http://127.0.0.1:11434/api/chat`, and an installed model ID. This adapter
uses constrained choices but is still a generative LLM, not a Jev model. It emits
`probability: null`; no calibrated confidence or execution authority is implied.
The library never downloads models or silently falls back to a hosted provider.

## Contract and boundaries

- [Registry schema](src/wellmanifest_mcp/schemas/contracts.json)
- [Host configuration schema](src/wellmanifest_mcp/schemas/contracts.json)
- [Implementation, acceptance and remaining autonomy work](docs/FEATURE/MCP_URI_REUSE.md)
- [Documentation index](docs/README.md)

Only available, relevant operations are offered; an unknown URI is never invented.
Every call rechecks snapshot freshness, digest, input schema and host allowlist.
Mutating operations are discoverable but blocked by this reference executor until
an adopter integrates its protected controller. This is not a complete autonomous
coding or merge service.

`completed` requires an explicit downstream `executed: true`. A valid response
without that field is only `returned`; timeout or invalid output is `uncertain`.
Nested errors remain failures. Receipts bind the URI, input digest, registry and
deployment revisions, but are local records, not signatures or merge approvals.
Reusing a request ID replays the prior result; interrupted reservations never
silently retry. Journals are local private runtime data and may contain outputs.
