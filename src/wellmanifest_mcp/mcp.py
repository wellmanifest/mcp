"""Reference MCP facade using the official SDK and one persistent Dockuri session.

Run as a conformance/adoption example: python -m wellmanifest_mcp.mcp CONFIG.json.
Production service lifecycle belongs to the adopting runtime owner.
"""
from __future__ import annotations

import asyncio
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from importlib.resources import files
from jsonschema import Draft202012Validator

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP

from .decision import LocalDecision
from .gateway import Gateway
from .registry import canonical


def tool_result(result):
    error = result.get("status") in {"failed", "blocked", "uncertain", "error"}
    return types.CallToolResult(content=[types.TextContent(type="text", text=canonical(result))],
                                structuredContent=result, isError=error)


def create_server(config):
    schema = json.loads(files("wellmanifest_mcp").joinpath("schemas/contracts.json").read_text())["$defs"]["config"]
    Draft202012Validator(schema).validate(config)
    decision = LocalDecision(**config["decision"])
    runtime = {}

    @asynccontextmanager
    async def lifespan(server):
        downstream = config["dockuri"]
        params = StdioServerParameters(command=downstream["command"], args=downstream.get("args", []))
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                async def call(uri, payload):
                    response = await session.call_tool("dockuri_call_uri", {"uri": uri, "payload": payload})
                    if response.isError:
                        return {"status": "error", "isError": True}
                    if response.structuredContent is not None:
                        return response.structuredContent
                    texts = [item.text for item in response.content if item.type == "text"]
                    if len(texts) != 1:
                        raise ValueError("Expected one structured Dockuri response")
                    return json.loads(texts[0])

                runtime["gateway"] = Gateway(config["catalog"], config["journal"], call,
                    allowed_uris=config.get("allowed_uris", []), timeout=config.get("execution_timeout", 15))
                yield runtime

    server = FastMCP("wellmanifest-mcp-reference", lifespan=lifespan)

    @server.tool(annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False))
    async def registry_search(query: str, limit: int = 12) -> types.CallToolResult:
        """Find available URI operations; return schemas, effects and snapshot digest."""
        return tool_result(runtime["gateway"].discover(query, limit))

    @server.tool(annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False))
    async def task_plan(task: str) -> types.CallToolResult:
        """Ask the configured local decision model to choose a registered operation; never execute."""
        result = await asyncio.to_thread(runtime["gateway"].plan, task, decision)
        return tool_result(result)

    @server.tool(annotations=types.ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True))
    async def task_execute(operation_id: str, payload: dict, registry_digest: str, request_id: str) -> types.CallToolResult:
        """Delegate a host-enabled read operation to Dockuri and durably record/replay the result."""
        return tool_result(await runtime["gateway"].execute(operation_id, payload, registry_digest, request_id))

    @server.tool(annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False))
    async def task_status(request_id: str) -> types.CallToolResult:
        """Read an existing execution receipt without retrying the operation."""
        return tool_result(runtime["gateway"].journal.status(request_id))

    return server


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m wellmanifest_mcp.mcp CONFIG.json")
    config = json.loads(Path(sys.argv[1]).read_text())
    base = Path(sys.argv[1]).resolve().parent
    for key in ("catalog", "journal"):
        path = Path(config[key]).expanduser()
        config[key] = str(path if path.is_absolute() else base / path)
    create_server(config).run(transport="stdio")


if __name__ == "__main__":
    main()
