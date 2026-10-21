"""Real SDK stdio test with a clearly labelled fixture downstream, no model inference."""
import json
import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from test_contracts import document
from wellmanifest_mcp.mcp import tool_result


@pytest.mark.parametrize("status", ["failed", "blocked", "uncertain", "error"])
def test_mcp_errors_are_machine_readable(status):
    assert tool_result({"status": status}).isError is True


async def test_real_mcp_discovery_execute_status(tmp_path):
    (tmp_path / "registry.json").write_text(json.dumps(document()))
    config = {"schema": "wellmanifest.mcp/config/v1", "catalog": "registry.json", "journal": "j.sqlite",
        "allowed_uris": ["proc://fixture/status/v1"],
        "decision": {"endpoint": "http://127.0.0.1:9999/v1/systemone", "model": "fixture"},
        "dockuri": {"command": sys.executable, "args": ["-c", """
from mcp.server.fastmcp import FastMCP
fixture = FastMCP('fixture-not-real-dockuri')
@fixture.tool()
def dockuri_call_uri(uri: str, payload: dict) -> dict:
    return {'status': 'ok', 'executed': True, 'uri': uri, 'payload': payload}
fixture.run()
"""]}}
    (tmp_path / "config.json").write_text(json.dumps(config))
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
    params = StdioServerParameters(command=sys.executable,
        args=["-m", "wellmanifest_mcp.mcp", str(tmp_path / "config.json")], env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert {t.name for t in tools.tools} == {"registry_search", "task_plan", "task_execute", "task_status"}
            result = await session.call_tool("registry_search", {"query": "status"})
            discovery = result.structuredContent
            assert discovery["operations"][0]["inputSchema"]["required"] == ["project"]
            execution = await session.call_tool("task_execute", {"operation_id": "status",
                "payload": {"project": "/fixture"}, "registry_digest": discovery["registry_digest"], "request_id": "sdk-test"})
            assert execution.structuredContent["status"] == "completed"
            status = await session.call_tool("task_status", {"request_id": "sdk-test"})
            assert status.structuredContent["result"]["payload"] == {"project": "/fixture"}
