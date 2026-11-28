"""Tests for the minimal YAML helper."""

from slaicc import yamlmini


def test_mapping_and_scalars():
    data = yamlmini.loads("a: 1\nb: hello\nc: true\nd: 3.5\ne: null\n")
    assert data == {"a": 1, "b": "hello", "c": True, "d": 3.5, "e": None}


def test_block_sequence_of_scalars_with_colon_values():
    data = yamlmini.loads("scopes:\n  - read:claims\n  - write:claims\n")
    assert data == {"scopes": ["read:claims", "write:claims"]}


def test_sequence_of_mappings():
    text = "items:\n  - kind: mcp\n    name: a\n  - kind: skill\n    name: b\n"
    data = yamlmini.loads(text)
    assert data == {"items": [{"kind": "mcp", "name": "a"}, {"kind": "skill", "name": "b"}]}


def test_empty_inline_collections():
    data = yamlmini.loads("scopes: []\nmeta: {}\n")
    assert data == {"scopes": [], "meta": {}}


def test_round_trip():
    obj = {"plan_id": "p1", "metrics": ["accuracy", "safety"], "delta": 0.1, "flags": []}
    assert yamlmini.loads(yamlmini.dumps(obj)) == obj


def test_quoted_string_with_colon():
    data = yamlmini.loads('digest: "sha256:abc"\n')
    assert data == {"digest": "sha256:abc"}
