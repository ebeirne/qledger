from qattest.hashing import canonical_json, hash_obj, GENESIS


def test_canonical_json_key_order_invariant():
    assert canonical_json({"b": 1, "a": 2}) == canonical_json({"a": 2, "b": 1})


def test_hash_stable():
    assert hash_obj({"x": [1, 2, 3]}) == hash_obj({"x": [1, 2, 3]})


def test_hash_sensitive():
    assert hash_obj({"x": 1}) != hash_obj({"x": 2})


def test_genesis_constant():
    assert GENESIS.startswith("sha256:") and len(GENESIS) == 7 + 64
