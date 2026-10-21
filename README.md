# wellmanifest/mcp

Schema-only standard for reusing registered URI operations through MCP.
The executable implementation lives in [dockuri/mcp](https://github.com/dockuri/mcp).
This repository contains contracts, a disabled example catalog and conformance
tests. It contains no server, model client, execution journal or runtime entrypoint.

## Distribution and ownership

The `wellmanifest-mcp` Python wheel contains only JSON schema resources in the
`wellmanifest_mcp` namespace and has no runtime dependencies. Consumers load
`schemas/contracts.json` using `importlib.resources`. Version 0.1.0 keeps the
registry and configuration wire identifiers unchanged during the repository split.

The runtime distribution is `dockuri-mcp-gateway`; its command has that same name.
The old unpublished `python -m wellmanifest_mcp.mcp` prototype is removed.
Existing downstream `dockuri-mcp` belongs to Dockuri and remains a separate server.
See the [runtime setup](https://github.com/dockuri/mcp#installation-and-use).

## Contract

- [Registry and host configuration schemas](src/wellmanifest_mcp/schemas/contracts.json)
- [Disabled registry example](examples/registry.json)
- [Normative behavior and conformance](docs/FEATURE/MCP_URI_REUSE.md)
- [Documentation index](docs/README.md)

A registry records operation ID, URI, owner, declared effect, input/output schemas,
availability, deployment revision and expiry. It is not a queue of issues.
Discovery and model selection never grant execution authority. Runtime consumers
must enforce semantic invariants as well as JSON shape validation.

The MCP surface comprises `registry_search`, `task_plan`, `task_execute` and
`task_status`. Local model selection may abstain. Results without explicit
execution evidence must not be presented as completed. Independent controllers
retain ownership of mutations and publication approval.

## Validate

```sh
python -m pip install -e '.[test]'
WELLMANIFEST_BASE_SHA=d12a70be5508c3baf5cbfbe09e252c264be3109a python -m pytest -q
./project/governance-check.sh
python -m pip wheel --no-deps . -w /tmp/mcp-contracts-wheel
```

Runtime conformance and live Dockuri tests belong to dockuri/mcp. Publishing these
schemas does not deploy a model, a connector, an autonomous coding service or a
protected merge process.
