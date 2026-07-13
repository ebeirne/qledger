"""Remote-backend adapter via QRMI (Quantum Resource Management Interface).

QRMI is a vendor-agnostic Rust lib with Python/C bindings + a `task_runner` CLI.
Install per-vendor extras:  pip install "qrmi[ibm]" | "qrmi[pasqal]" | "qrmi[alice-bob]"
(Braket path: confirm current extra name in QRMI docs.)

The exact Python class/method names below are marked VERIFY because they evolve;
the design keeps every QRMI call inside `_submit`/`_snapshot` so confirming them is
a two-method edit, not a rewrite.

SAFETY: v1 targets SIMULATORS ONLY (e.g. Braket SV1). Do not select a physical QPU.
"""
from __future__ import annotations
import os
import time

from .base import JobResult, register
from ..models import DeviceSnapshot


class QRMIRemoteAdapter:
    def __init__(self, backend_id: str, resource_id: str):
        self.backend_id = backend_id
        self.resource_id = resource_id   # QRMI resource identifier (sim only in v1)

    # ---- the two QRMI touch-points, isolated ----
    def _client(self):
        # VERIFY: QRMI Python entrypoint. As of writing, the package exposes a
        # resource/task API in `qrmi`. Confirm class name in the repo README.
        import qrmi  # noqa
        return qrmi

    def _snapshot(self) -> dict:
        """Pull device metadata via QRMI. VERIFY exact accessor names."""
        q = self._client()
        # Expected shape: capabilities/metadata dict with qubit count etc.
        # Fallback to minimal if the accessor differs on your QRMI version.
        try:
            meta = q.Resource(self.resource_id).metadata()   # VERIFY
        except Exception:
            meta = {}
        return meta

    def _submit(self, canonical_qasm: str, shots: int, seed: int) -> dict:
        """Run a payload and return {counts, native_id}. VERIFY task API."""
        q = self._client()
        # VERIFY: QRMI task submission signature. The `task_runner` CLI executes a
        # payload against a resource; the Python API mirrors it. Structure only:
        task = q.Task(resource=self.resource_id, program=canonical_qasm,
                      shots=shots, options={"seed": seed})   # VERIFY
        out = task.run()                                     # VERIFY (blocking)
        return {"counts": out.counts, "native_id": out.id}   # VERIFY field names

    # ---- adapter surface (stable) ----
    def describe(self) -> DeviceSnapshot:
        meta = self._snapshot()
        return DeviceSnapshot(
            backend_id=self.backend_id,
            captured_at=time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            source="qrmi.metadata",
            num_qubits=int(meta.get("num_qubits", 0)),
            coupling_map=meta.get("coupling_map", []),
            gate_errors=meta.get("gate_errors", {}),
            t1_us=meta.get("t1_us", {}), t2_us=meta.get("t2_us", {}),
            queue_depth=int(meta.get("queue_depth", 0)),
        )

    def run(self, canonical_qasm: str, shots: int, seed: int) -> JobResult:
        t0 = time.time()
        out = self._submit(canonical_qasm, shots, seed)
        counts = {str(k).replace(" ", ""): int(v) for k, v in out["counts"].items()}
        return JobResult(
            status="COMPLETED", counts=counts,
            backend_job_ref=f"qrmi://{self.resource_id}/{out['native_id']}",
            wall_ms=int((time.time() - t0) * 1000),
            raw_metadata={"resource": self.resource_id},
        )


# Example registration — resource ids come from your QRMI config / env.
# register("braket.sv1", lambda **k: QRMIRemoteAdapter("braket.sv1", os.environ["QRMI_BRAKET_SV1"]))
