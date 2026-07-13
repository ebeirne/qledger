"""The receipt. Runs on mock backends alone (no quantum deps needed).
Swap candidates to ['mqt.ddsim','aer.qasm'] once those adapters are installed."""
import json, os, sqlite3, subprocess, sys

from qattest.ledger import Ledger
from qattest.canonical import circuit_meta
from qattest.hashing import hash_obj, canonical_json
from qattest.router import route
from qattest.adapters.base import get_adapter
from qattest.evidence import export_bundle

DB = "demo.db"
if os.path.exists(DB):
    os.remove(DB)

QASM = "OPENQASM 3.0; qubit[5] q; h q[0]; cx q[0],q[1];"
CANDIDATES = ["mock.a", "mock.b"]
SHOTS, SEED = 1024, 42


def record_run(led, policy):
    meta = circuit_meta(QASM)
    adapter, decision = route(policy, CANDIDATES, width=meta.get("width"))
    result = adapter.run(meta["canonical_qasm"], SHOTS, SEED)
    return led.append(
        circuit={**meta, "shots": SHOTS, "seed": SEED},
        routing={"policy": decision.policy, "candidates": decision.candidates,
                 "selected": decision.selected, "justification": decision.justification},
        device_snapshot=decision.snapshots[decision.selected],
        result={"status": result.status, "counts": result.counts,
                "result_hash": hash_obj(result.counts),
                "backend_job_ref": result.backend_job_ref, "wall_ms": result.wall_ms},
        actor="cli:e@localhost", tool_version="qattest/0.1.0",
    )


print("=" * 60)
print("STEP 1  route the same workload two ways under a policy")
led = Ledger(DB)
r1 = record_run(led, "lowest_2q_error")
print(f"  chose {r1.routing['selected']}  because {r1.routing['justification']}")
# also record an explicit run on the other backend to show heterogeneity
meta = circuit_meta(QASM)
adB = get_adapter("mock.b"); resB = adB.run(meta["canonical_qasm"], SHOTS, SEED)
led.append(circuit={**meta, "shots": SHOTS, "seed": SEED},
           routing={"policy": "explicit", "candidates": ["mock.b"],
                    "selected": "mock.b", "justification": "user-specified"},
           device_snapshot=adB.describe().with_hash(),
           result={"status": resB.status, "counts": resB.counts,
                   "result_hash": hash_obj(resB.counts),
                   "backend_job_ref": resB.backend_job_ref, "wall_ms": resB.wall_ms},
           actor="cli:e@localhost", tool_version="qattest/0.1.0")

print("\nSTEP 2  verify the chain")
print("  ", led.verify()[1])

print("\nSTEP 3  prove replay determinism (same seed -> same counts)")
a = get_adapter("mock.a")
print("  bit-exact:", a.run(QASM, SHOTS, SEED).counts == a.run(QASM, SHOTS, SEED).counts)

print("\nSTEP 4  export an evidence bundle for the first job")
export_bundle(led, r1.record_id, "bundle.json")
out = subprocess.run([sys.executable, "verify_bundle.py", "bundle.json"],
                     capture_output=True, text=True)
print("  ", out.stdout.strip())

print("\nSTEP 5  TAMPER — falsify one recorded count directly in SQLite")
raw = sqlite3.connect(DB)
lt, payload = raw.execute(
    "SELECT logical_time, payload FROM records ORDER BY logical_time LIMIT 1").fetchone()
p = json.loads(payload)
p["result"]["counts"]["00000"] += 1
raw.execute("UPDATE records SET payload=? WHERE logical_time=?", (canonical_json(p), lt))
raw.commit(); raw.close()

print("STEP 6  verify again — the tamper is caught and pinned")
print("  ", Ledger(DB).verify()[1])
print("=" * 60)
