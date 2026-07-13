"""Canonical serialization + hashing. The entire audit guarantee rests on this file
producing byte-identical output for identical inputs, forever. No dependencies."""
from __future__ import annotations
import hashlib
import json
from typing import Any

# Genesis link for the chain: hash of 32 zero bytes.
GENESIS = "sha256:" + hashlib.sha256(b"\x00" * 32).hexdigest()


def canonical_json(obj: Any) -> str:
    """Deterministic JSON: sorted keys, no insignificant whitespace, UTF-8.
    Any two structurally-equal objects serialize to the identical string."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_str(s: str) -> str:
    return "sha256:" + hashlib.sha256(s.encode("utf-8")).hexdigest()


def hash_obj(obj: Any) -> str:
    """Content address of any JSON-serializable object."""
    return sha256_str(canonical_json(obj))
