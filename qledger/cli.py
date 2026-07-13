"""qledger CLI:  run | verify | replay | evidence"""
from __future__ import annotations
import argparse
import json
import sys

from .canonical import circuit_meta
from .hashing import hash_obj
from .ledger import Ledger
from .router import route
from .adapters.base import get_adapter
from .evidence import export_bundle

TOOL_VERSION = "qledger/0.1.0"


def _record_run(ledger: Ledger, qasm: str, shots: int, seed: int, policy: str,
                candidates: list[str], actor: str):
    meta = circuit_meta(qasm)
    adapter, decision = route(policy, candidates, width=meta.get("width"))
    result = adapter.run(meta["canonical_qasm"], shots, seed)

    counts = result.counts
    rec = ledger.append(
        circuit={**meta, "shots": shots, "seed": seed},
        routing={
            "policy": decision.policy, "candidates": decision.candidates,
            "selected": decision.selected, "justification": decision.justification,
        },
        device_snapshot=decision.snapshots[decision.selected],
        result={
            "status": result.status,
            "counts": counts,
            "result_hash": hash_obj(counts),
            "backend_job_ref": result.backend_job_ref,
            "wall_ms": result.wall_ms,
        },
        actor=actor, tool_version=TOOL_VERSION,
    )
    return rec


def cmd_run(a):
    qasm = open(a.circuit, encoding="utf-8").read() if a.circuit != "-" else sys.stdin.read()
    ledger = Ledger(a.ledger)
    rec = _record_run(ledger, qasm, a.shots, a.seed, a.policy,
                      a.candidates.split(","), a.actor)
    print(f"recorded {rec.record_id}  -> {rec.routing['selected']}  "
          f"(logical_time={rec.logical_time})")
    print(f"result_hash={rec.result['result_hash']}")


def cmd_verify(a):
    ok, msg = Ledger(a.ledger).verify()
    print(msg)
    sys.exit(0 if ok else 1)


def cmd_replay(a):
    ledger = Ledger(a.ledger)
    rec = ledger.get(a.record_id)
    if rec is None:
        print(f"no record {a.record_id}"); sys.exit(2)
    backend = rec["device_snapshot"]["backend_id"]
    adapter = get_adapter(backend)
    result = adapter.run(rec["circuit"]["canonical_qasm"],
                         rec["circuit"]["shots"], rec["circuit"]["seed"])
    orig = rec["result"]["counts"]
    new = result.counts
    identical = orig == new
    # tolerance for stochastic backends: total-variation distance
    shots = rec["circuit"]["shots"]
    keys = set(orig) | set(new)
    tvd = 0.5 * sum(abs(orig.get(k, 0) - new.get(k, 0)) for k in keys) / max(shots, 1)
    print(f"backend={backend}  bit_exact={identical}  tvd={tvd:.4f}")
    if identical:
        print("REPLAY EXACT")
    elif tvd <= a.tolerance:
        print(f"REPLAY WITHIN TOLERANCE (<= {a.tolerance})")
    else:
        print(f"REPLAY DIVERGED (tvd {tvd:.4f} > {a.tolerance})"); sys.exit(1)


def cmd_evidence(a):
    ledger = Ledger(a.ledger)
    bundle = export_bundle(ledger, a.record_id, a.out)
    print(f"wrote {a.out} for record {a.record_id}")


def cmd_log(a):
    ledger = Ledger(a.ledger)
    rows = ledger.db.execute(
        "SELECT payload FROM records ORDER BY logical_time ASC").fetchall()
    if not rows:
        print("(empty ledger)")
        return
    for (payload,) in rows:
        r = json.loads(payload)
        sup = f"  supersedes={r['supersedes']}" if r.get("supersedes") else ""
        print(f"[{r['logical_time']:>4}] {r['submitted_at']}  {r['record_id']}  "
              f"-> {r['routing']['selected']}  {r['result']['status']}  "
              f"{r['result']['result_hash'][:19]}…{sup}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="qledger")
    p.add_argument("--version", action="version", version=TOOL_VERSION)
    p.add_argument("--ledger", default="qledger.db")
    sub = p.add_subparsers(required=True)

    r = sub.add_parser("run", help="route + run + record a circuit")
    r.add_argument("circuit", help="path to OpenQASM3 file, or '-' for stdin")
    r.add_argument("--candidates", required=True, help="comma-separated backend ids")
    r.add_argument("--policy", default="explicit",
                   choices=["explicit", "lowest_2q_error", "cheapest_feasible"])
    r.add_argument("--shots", type=int, default=1024)
    r.add_argument("--seed", type=int, default=1234)
    r.add_argument("--actor", default="cli:local")
    r.set_defaults(func=cmd_run)

    v = sub.add_parser("verify", help="check chain integrity")
    v.set_defaults(func=cmd_verify)

    rp = sub.add_parser("replay", help="re-run a recorded job and diff results")
    rp.add_argument("record_id")
    rp.add_argument("--tolerance", type=float, default=0.05)
    rp.set_defaults(func=cmd_replay)

    e = sub.add_parser("evidence", help="export a verifiable bundle")
    e.add_argument("record_id")
    e.add_argument("-o", "--out", default="bundle.json")
    e.set_defaults(func=cmd_evidence)

    lg = sub.add_parser("log", help="list all records in the ledger")
    lg.set_defaults(func=cmd_log)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
