"""Zero-dependency mock backend. Deterministic given a seed. Two variants with
different reported 2q error so routing policies have something to choose between."""
from __future__ import annotations
import random
import time

from .base import DispatchAdapter, JobResult, register
from ..models import DeviceSnapshot


class MockAdapter:
    def __init__(self, backend_id: str = "mock.a", cx_error: float = 0.004):
        self.backend_id = backend_id
        self._cx_error = cx_error

    def describe(self) -> DeviceSnapshot:
        return DeviceSnapshot(
            backend_id=self.backend_id,
            captured_at=time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            source="mock",
            num_qubits=5,
            coupling_map=[[0, 1], [1, 2], [2, 3], [3, 4]],
            gate_errors={"cx": self._cx_error, "sx": 0.0002},
            t1_us={str(q): 118.2 for q in range(5)},
            t2_us={str(q): 96.7 for q in range(5)},
            queue_depth=0,
        )

    def run(self, canonical_qasm: str, shots: int, seed: int) -> JobResult:
        rng = random.Random(seed)   # deterministic -> replay is bit-exact
        counts = {"00000": 0, "11111": 0}
        for _ in range(shots):
            counts["00000" if rng.random() < 0.5 else "11111"] += 1
        return JobResult(
            status="COMPLETED", counts=counts,
            backend_job_ref=f"mock://{self.backend_id}/{seed}",
            wall_ms=1, raw_metadata={"note": "deterministic mock"},
        )


register("mock.a", lambda **k: MockAdapter("mock.a", cx_error=0.004))
register("mock.b", lambda **k: MockAdapter("mock.b", cx_error=0.009))
