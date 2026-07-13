"""Evidence bundle: a self-contained, independently-verifiable proof that one job
ran as recorded. Contains everything verify_bundle.py needs and nothing it doesn't."""
from __future__ import annotations
import json

from .ledger import Ledger


def export_bundle(ledger: Ledger, record_id: str, out_path: str) -> dict:
    rec = ledger.get(record_id)
    if rec is None:
        raise KeyError(f"no record {record_id}")
    bundle = {
        "schema": "qattest.evidence/v1",
        "canonical_qasm": rec["circuit"]["canonical_qasm"],
        "record": rec,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2)
    return bundle
