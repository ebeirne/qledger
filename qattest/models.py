"""Record + snapshot dataclasses. asdict() output must be JSON-serializable
(no datetimes, no sets) so it flows straight into hashing.canonical_json."""
from __future__ import annotations
from dataclasses import dataclass, asdict, field
from typing import Any, Optional

from .hashing import hash_obj


@dataclass
class DeviceSnapshot:
    """Point-in-time state of a backend AT SUBMISSION. The moat: a result is only
    reproducible relative to the device state that produced it."""
    backend_id: str
    captured_at: str          # ISO-8601 UTC
    source: str               # "qdmi.fomac" | "qrmi.metadata" | "simulator.ideal" | "mock"
    num_qubits: int
    coupling_map: list        # list[[int,int]]
    gate_errors: dict         # {"cx": 0.004, ...}
    t1_us: dict               # {"0": 118.2, ...}
    t2_us: dict
    queue_depth: int

    def with_hash(self) -> dict:
        d = asdict(self)
        d["snapshot_hash"] = hash_obj(d)
        return d


@dataclass
class AuditRecord:
    record_id: str
    prev_record_hash: str
    submitted_at: str
    logical_time: int
    circuit: dict             # {circuit_id, canonical_qasm, width, depth, shots, seed}
    routing: dict             # {policy, candidates, selected, justification}
    device_snapshot: dict     # DeviceSnapshot.with_hash()
    result: dict              # {status, counts, result_hash, backend_job_ref, wall_ms}
    supersedes: Optional[str]
    actor: str
    tool_version: str
    record_hash: str = ""     # filled by ledger at append time

    def compute_hash(self) -> str:
        d = asdict(self)
        d.pop("record_hash")  # hash covers everything EXCEPT the hash field itself
        return hash_obj(d)
