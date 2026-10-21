"""Closed, expiring registry snapshots; discovery never grants execution authority."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def closed_schema(value):
    """Reject references, including remote retrieval, before compiling a schema."""
    if isinstance(value, dict):
        if any(k in value for k in ("$ref", "$dynamicRef", "$recursiveRef")):
            raise ValueError("Schema references are not supported in registry v1")
        for child in value.values():
            closed_schema(child)
    elif isinstance(value, list):
        for child in value:
            closed_schema(child)


class Catalog:
    def __init__(self, document):
        # Detach from caller mutations, reject NaN, preserve exact contract fields.
        self._document = json.loads(canonical(document))
        schema = json.loads(files("wellmanifest_mcp").joinpath("schemas/contracts.json").read_text())["$defs"]["registry"]
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(self._document)
        self.digest = digest(self._document)
        self._operations = {}
        seen_uris = set()
        for operation in self._document["operations"]:
            if operation["id"] in self._operations or operation["uri"] in seen_uris:
                raise ValueError("Duplicate operation ID or URI")
            if not operation["available"] and not operation.get("unavailableReason"):
                raise ValueError("Unavailable operation requires a reason")
            for key in ("inputSchema", "outputSchema"):
                closed_schema(operation[key])
                Draft202012Validator.check_schema(operation[key])
            if operation["inputSchema"].get("type") != "object":
                raise ValueError("Input schema must describe an object")
            seen_uris.add(operation["uri"])
            self._operations[operation["id"]] = operation

    @classmethod
    def load(cls, path):
        raw = Path(path).read_bytes()
        if len(raw) > 2_000_000:
            raise ValueError("Registry exceeds 2 MB")
        return cls(json.loads(raw))

    def fresh(self, now=None):
        expires = datetime.fromisoformat(self._document["expiresAt"].replace("Z", "+00:00"))
        if expires <= (now or datetime.now(timezone.utc)):
            raise ValueError("Registry expired; refresh availability through its owner")

    def operation(self, identifier):
        self.fresh()
        if identifier not in self._operations:
            raise ValueError("Unknown operation ID")
        return json.loads(canonical(self._operations[identifier]))

    def search(self, query, limit=12):
        self.fresh()
        if not isinstance(query, str) or not query.strip() or len(query) > 8000:
            raise ValueError("Query must contain 1..8000 characters")
        if type(limit) is not int or not 1 <= limit <= 32:
            raise ValueError("Candidate limit must be 1..32")
        words = set(re.findall(r"\w+", query.casefold()))
        scored = []
        for op in self._operations.values():
            if not op["available"]:
                continue
            haystack = set(re.findall(r"\w+", (op["description"] + " " + op["uri"]).casefold()))
            score = len(words & haystack)
            if score:
                scored.append((score, op["id"]))
        # No unrelated padding, no invented generic run URI.
        return [self.operation(identifier) for _, identifier in sorted(scored, key=lambda x: (-x[0], x[1]))[:limit]]

    def validate(self, operation, key, value):
        Draft202012Validator(operation[key], format_checker=FormatChecker()).validate(value)
