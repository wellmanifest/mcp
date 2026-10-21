"""Reference admission and durable replay; Dockuri owns procedure execution."""
from __future__ import annotations

import asyncio
import json
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .registry import Catalog, canonical, digest


def failed_result(value):
    """Do not convert successful transport around a failed operation into success."""
    if isinstance(value, dict):
        if (value.get("isError") is True or value.get("ok") is False or value.get("success") is False
                or value.get("executed") is False or value.get("error")
                or value.get("status") in {"error", "failed", "blocked", "suggested", "unavailable"}
                or value.get("returncode", 0) != 0):
            return True
        return any(failed_result(value[k]) for k in ("execution_result", "result", "results") if k in value)
    return isinstance(value, list) and any(failed_result(item) for item in value)


class Journal:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, binding TEXT NOT NULL, result TEXT)")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            with db:
                yield db
        finally:
            db.close()

    def claim(self, identifier, binding):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT binding,result FROM calls WHERE id=?", (identifier,)).fetchone()
            if row:
                if row[0] != binding:
                    raise ValueError("Idempotency key already binds a different request")
                return json.loads(row[1]) if row[1] else {"status": "uncertain", "executed": None,
                    "reason": "Prior invocation is running or interrupted; reconcile before another effect"}
            db.execute("INSERT INTO calls(id,binding) VALUES (?,?)", (identifier, binding))
        return None

    def finish(self, identifier, result):
        with self.connect() as db:
            db.execute("UPDATE calls SET result=? WHERE id=?", (canonical(result), identifier))

    def status(self, identifier):
        with self.connect() as db:
            row = db.execute("SELECT result FROM calls WHERE id=?", (identifier,)).fetchone()
        if not row:
            return {"status": "unknown", "executed": False}
        return json.loads(row[0]) if row[0] else {"status": "uncertain", "executed": None}


class Gateway:
    def __init__(self, catalog_path, journal_path, caller, *, allowed_uris=(), timeout=15):
        if not 0 < timeout <= 120:
            raise ValueError("Execution timeout must be 0..120 seconds")
        self.catalog_path = Path(catalog_path)
        self.journal = Journal(journal_path)
        self.caller, self.allowed_uris, self.timeout = caller, frozenset(allowed_uris), timeout

    def discover(self, query, limit=12):
        catalog = Catalog.load(self.catalog_path)
        return {"registry_digest": catalog.digest, "operations": catalog.search(query, limit), "executed": False}

    def plan(self, task, decision):
        catalog = Catalog.load(self.catalog_path)
        candidates = catalog.search(task)
        result = decision.choose(task, candidates, catalog.digest)
        catalog.fresh()  # An inference may outlive the observation's validity.
        if Catalog.load(self.catalog_path).digest != catalog.digest:
            return {"status": "abstained", "reason": "registry_changed", "executed": False}
        if result.get("operation_id"):
            result["operation"] = catalog.operation(result["operation_id"])
        return result

    async def execute(self, operation_id, payload, registry_digest, request_id):
        if not isinstance(request_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", request_id):
            raise ValueError("Invalid request ID")
        catalog = Catalog.load(self.catalog_path)
        op = catalog.operation(operation_id)
        if registry_digest != catalog.digest:
            raise ValueError("Registry changed; discover and validate again")
        if not op["available"]:
            raise ValueError("Operation unavailable")
        if op["effect"] not in {"read", "pure"}:
            return {"status": "blocked", "executed": False, "reason": "Mutations require the owning protected controller"}
        if op["uri"] not in self.allowed_uris:
            return {"status": "blocked", "executed": False, "reason": "URI is not enabled by host policy"}
        if len(canonical(payload)) > 100_000:
            raise ValueError("Payload exceeds limit")
        catalog.validate(op, "inputSchema", payload)
        binding = digest([catalog.digest, operation_id, payload])
        replay = self.journal.claim(request_id, binding)
        if replay is not None:
            return {**replay, "replayed": True}
        try:
            # The caller is the existing Dockuri MCP session, not an invented shell runner.
            result = await asyncio.wait_for(self.caller(op["uri"], payload), timeout=self.timeout)
            catalog.validate(op, "outputSchema", result)
            bad = failed_result(result)
            explicit = result.get("executed") if isinstance(result, dict) else None
            success = isinstance(result, dict) and result.get("status") in {"ok", "success", "succeeded", "completed"}
            outcome = {"status": "failed" if bad else ("completed" if explicit is True and success else "returned"),
                       "executed": explicit if type(explicit) is bool else None,
                       "contract_validated": True, "result": result}
        except asyncio.CancelledError:
            # Leave the durable reservation unresolved; cancellation is not proof of no effect.
            raise
        except Exception as exc:
            outcome = {"status": "uncertain", "executed": None, "contract_validated": False,
                       "error_type": type(exc).__name__, "reason": "Observe downstream before retrying"}
        outcome["receipt"] = {"request_id": request_id, "uri": op["uri"], "registry_digest": catalog.digest,
                              "deployment_revision": op["deploymentRevision"], "input_digest": digest(payload),
                              "outcome_digest": digest(outcome), "approval": False}
        self.journal.finish(request_id, outcome)
        return {**outcome, "replayed": False}
