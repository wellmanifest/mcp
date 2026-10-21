import copy
import json
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest
from jsonschema import ValidationError

from wellmanifest_mcp.decision import LocalDecision
from wellmanifest_mcp.registry import Catalog


def document():
    return {"schema": "wellmanifest.mcp/registry/v1", "revision": "test-1",
        "expiresAt": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), "operations": [{
            "id": "status", "uri": "proc://fixture/status/v1", "owner": "test/fixture",
            "description": "Read project status", "available": True, "effect": "read",
            "deploymentRevision": "fixture-1", "inputSchema": {"type": "object", "additionalProperties": False,
                "required": ["project"], "properties": {"project": {"type": "string"}}},
            "outputSchema": {"type": "object", "required": ["status"]}}]}


def test_catalog_preserves_effect_and_schema_and_detaches():
    doc = document()
    doc["operations"][0]["effect"] = "mutating"
    cat = Catalog(doc)
    doc["operations"][0]["effect"] = "pure"
    op = cat.operation("status")
    assert op["effect"] == "mutating"
    with pytest.raises(ValidationError):
        cat.validate(op, "inputSchema", {})
    op["effect"] = "pure"
    assert cat.operation("status")["effect"] == "mutating"


def test_catalog_availability_and_unknown_and_expiry():
    doc = document()
    doc["operations"][0].update(available=False, unavailableReason="missing connector")
    cat = Catalog(doc)
    assert cat.search("project status") == []
    with pytest.raises(ValueError, match="Unknown"):
        cat.operation("imaginary")
    with pytest.raises(ValueError, match="expired"):
        cat.fresh(datetime.now(timezone.utc) + timedelta(days=1))
    assert Catalog(document()).search("unrelated banana") == []


@pytest.mark.parametrize("change", ["duplicate", "missing_effect", "remote_schema", "unknown_field"])
def test_catalog_rejects_invalid_contract(change):
    doc = document()
    if change == "duplicate":
        doc["operations"].append(copy.deepcopy(doc["operations"][0]))
    elif change == "missing_effect":
        del doc["operations"][0]["effect"]
    elif change == "remote_schema":
        doc["operations"][0]["inputSchema"]["$ref"] = "https://example.invalid/schema"
    else:
        doc["operations"][0]["run"] = ["echo", "untrusted"]
    with pytest.raises((ValueError, ValidationError)):
        Catalog(doc)


def decider():
    return LocalDecision("http://127.0.0.1:9999/v1/systemone", "fixture-model")


def answer(choice="c0", p=.97):
    return {"answers": {"route": {"type": "choice", "choice": choice,
        "probabilities": {"c0": p, "none": 1-p}}}}


def test_decision_wire_cache_and_catalog_invalidation():
    model = decider()
    calls = []
    def post(payload):
        calls.append(payload)
        return answer()
    model._post = post
    ops = document()["operations"]
    a = model.choose("read status", ops, "digest-a")
    assert a["status"] == "selected" and a["operation_id"] == "status" and a["executed"] is False
    assert calls[0]["questions"]["route"]["criteria"]["none"]
    assert model.choose("read status", ops, "digest-a")["cache_hit"] is True
    model.choose("read status", ops, "digest-b")
    assert len(calls) == 2


@pytest.mark.parametrize("response", [answer(p=.55), answer("none", .03), answer("hacker"),
    {"answers": {"route": {"choice": "c0", "probabilities": {"c0": float("nan"), "none": 0}}}},
    {"answers": {"route": {"choice": "c0", "probabilities": {"c0": 1}}}}, {},
    {"answers": {"route": {"choice": "c0", "probabilities": ["c0", "none"]}}},
    {"answers": {"route": {"choice": "c0", "probabilities": {"c0": .99, "none": .01}, "abstention": True}}}])
def test_uncertain_or_malformed_model_abstains(response):
    model = decider()
    model._post = lambda _: response
    result = model.choose("status", document()["operations"], "digest")
    assert result["status"] == "abstained"
    assert result["executed"] is False


@pytest.mark.parametrize("endpoint", ["https://remote.example/v1/systemone", "http://localhost/v1/systemone",
    "http://127.0.0.1:9999/wrong", "http://user:pass@127.0.0.1/v1/systemone",
    "http://127.0.0.1/v1/systemone?redirect=remote"])
def test_decision_is_explicitly_local(endpoint):
    with pytest.raises(ValueError):
        LocalDecision(endpoint, "fixture")


def test_actual_systemone_http_contract():
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(answer()).encode())
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        model = LocalDecision(f"http://127.0.0.1:{server.server_port}/v1/systemone", "fixture")
        assert model.choose("status", document()["operations"], "digest")["status"] == "selected"
        assert seen[0][0] == "/v1/systemone"
        assert seen[0][1]["questions"]["route"]["type"] == "choice"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_ollama_is_advisory_without_invented_probability():
    model = LocalDecision("http://127.0.0.1:11434/api/chat", "fixture", backend="ollama")
    model._post = lambda p: {"message": {"content": '{"choice":"c0"}'}}
    result = model.choose("status", document()["operations"], "digest")
    assert result["status"] == "selected" and result["probability"] is None
    assert result["advisory"] is True and result["executed"] is False


import asyncio
import json

import pytest
from jsonschema import ValidationError

from wellmanifest_mcp.gateway import Gateway, Journal
from wellmanifest_mcp.registry import Catalog


def setup(tmp_path, caller, **kwargs):
    path = tmp_path / "registry.json"
    path.write_text(json.dumps(document()))
    gateway = Gateway(path, tmp_path / "journal.sqlite", caller,
                      allowed_uris=["proc://fixture/status/v1"], **kwargs)
    return gateway, Catalog.load(path).digest


async def test_durable_replay_and_different_request_rejected(tmp_path):
    calls = []
    async def caller(uri, payload):
        calls.append((uri, payload))
        return {"status": "ok", "executed": True}
    gateway, pin = setup(tmp_path, caller)
    a = await gateway.execute("status", {"project": "/repo"}, pin, "id-1")
    assert a["status"] == "completed" and a["receipt"]["approval"] is False
    restarted = Gateway(gateway.catalog_path, tmp_path / "journal.sqlite", caller,
                        allowed_uris=gateway.allowed_uris)
    b = await restarted.execute("status", {"project": "/repo"}, pin, "id-1")
    assert b["replayed"] and len(calls) == 1
    with pytest.raises(ValueError, match="different request"):
        await restarted.execute("status", {"project": "/other"}, pin, "id-1")


@pytest.mark.parametrize("result", [{"status": "error"}, {"status": "ok", "ok": False},
    {"status": "ok", "execution_result": {"status": "error"}}, {"status": "suggested", "executed": False},
    {"status": "ok", "returncode": 1}, {"status": "ok", "results": [{"success": False}]}])
async def test_nested_failures_do_not_become_success(tmp_path, result):
    async def call(uri, payload):
        return result
    gateway, pin = setup(tmp_path, call)
    assert (await gateway.execute("status", {"project": "/repo"}, pin, "id"))["status"] == "failed"


async def test_transport_success_without_execution_evidence_is_only_returned(tmp_path):
    async def call(uri, payload):
        return {"status": "ok", "data": 42}
    gateway, pin = setup(tmp_path, call)
    result = await gateway.execute("status", {"project": "/repo"}, pin, "id")
    assert result["status"] == "returned" and result["executed"] is None


async def test_admission_blocks_before_downstream(tmp_path):
    async def never(*args):
        pytest.fail("Operation was not admitted")
    gateway, pin = setup(tmp_path, never)
    with pytest.raises(ValidationError):
        await gateway.execute("status", {}, pin, "id")
    with pytest.raises(ValueError, match="changed"):
        await gateway.execute("status", {"project": "/repo"}, "old-pin", "id")
    gateway.allowed_uris = frozenset()
    assert (await gateway.execute("status", {"project": "/repo"}, pin, "id"))["status"] == "blocked"
    doc = document()
    doc["operations"][0]["effect"] = "mutating"
    gateway.catalog_path.write_text(json.dumps(doc))
    pin = Catalog.load(gateway.catalog_path).digest
    assert (await gateway.execute("status", {"project": "/repo"}, pin, "id"))["status"] == "blocked"


async def test_timeout_never_retries_automatically(tmp_path):
    calls = []
    async def slow(*args):
        calls.append(True)
        await asyncio.sleep(2)
    gateway, pin = setup(tmp_path, slow, timeout=.01)
    a = await gateway.execute("status", {"project": "/repo"}, pin, "id")
    assert a["status"] == "uncertain"
    b = await gateway.execute("status", {"project": "/repo"}, pin, "id")
    assert b["replayed"] and len(calls) == 1


def test_atomic_reservation_survives_process_loss(tmp_path):
    journal = Journal(tmp_path / "j.sqlite")
    assert journal.claim("id", "digest") is None
    restarted = Journal(tmp_path / "j.sqlite")
    assert restarted.claim("id", "digest")["status"] == "uncertain"
    assert restarted.status("unknown")["status"] == "unknown"


async def test_output_schema_failure_is_uncertain_not_executed_success(tmp_path):
    async def call(*args):
        return {"anything": "not our contract"}
    gateway, pin = setup(tmp_path, call)
    result = await gateway.execute("status", {"project": "/repo"}, pin, "id")
    assert result["status"] == "uncertain" and result["contract_validated"] is False
