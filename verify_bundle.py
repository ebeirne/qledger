#!/usr/bin/env python3
"""Independent evidence-bundle verifier. No dependencies, no qattest import.
Re-derives every hash from the bundle contents. Exit 0 = valid, 1 = invalid."""
import sys, json, hashlib


def cjson(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def h(o):
    return "sha256:" + hashlib.sha256(cjson(o).encode("utf-8")).hexdigest()


def verify_bundle(path):
    b = json.load(open(path, encoding="utf-8"))

    # 0. schema id is the contract (SPEC §6: reject unknown schemas)
    if b.get("schema") != "qattest.evidence/v1":
        return False, f"unknown schema {b.get('schema')!r}"
    rec = b["record"]

    # 1. circuit content-address matches the QASM shipped in the bundle
    if h({"canonical_qasm": b["canonical_qasm"]}) != rec["circuit"]["circuit_id"]:
        return False, "circuit_id does not match provided QASM"

    # 2. device snapshot hash matches (point-in-time state is intact)
    snap = dict(rec["device_snapshot"])
    claimed_snap = snap.pop("snapshot_hash")
    if h(snap) != claimed_snap:
        return False, "device_snapshot hash mismatch"

    # 3. result hash matches the counts
    if h(rec["result"]["counts"]) != rec["result"]["result_hash"]:
        return False, "result_hash mismatch"

    # 4. record hash covers the whole record
    d = dict(rec); d.pop("record_hash")
    if h(d) != rec["record_hash"]:
        return False, "record_hash mismatch"

    return True, (f"VALID: job {rec['record_id']} on "
                  f"{rec['device_snapshot']['backend_id']} "
                  f"(policy={rec['routing']['policy']})")


if __name__ == "__main__":
    ok, msg = verify_bundle(sys.argv[1])
    print(("PASS " if ok else "FAIL ") + msg)
    sys.exit(0 if ok else 1)
