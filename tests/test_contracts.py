"""Schema-only conformance; no executor, model or MCP SDK dependency."""
import json
from importlib.resources import files
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError

SCHEMAS = json.loads(files("wellmanifest_mcp").joinpath("schemas/contracts.json").read_text())


def test_schemas_and_example():
    for schema in SCHEMAS["$defs"].values():
        Draft202012Validator.check_schema(schema)
    document = json.loads((Path(__file__).parents[1] / "examples/registry.json").read_text())
    Draft202012Validator(SCHEMAS["$defs"]["registry"], format_checker=FormatChecker()).validate(document)


@pytest.mark.parametrize("field", ["effect", "available", "owner", "deploymentRevision", "inputSchema", "outputSchema"])
def test_operation_requires_admission_contract(field):
    document = json.loads((Path(__file__).parents[1] / "examples/registry.json").read_text())
    del document["operations"][0][field]
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMAS["$defs"]["registry"]).validate(document)


def test_catalog_cannot_embed_executable_command():
    document = json.loads((Path(__file__).parents[1] / "examples/registry.json").read_text())
    document["operations"][0]["run"] = ["echo", "not-a-contract"]
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMAS["$defs"]["registry"]).validate(document)
