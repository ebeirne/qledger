"""Qiskit Aer simulator adapter. A simulator has no calibration drift, so the
snapshot is marked source='simulator.ideal' and reports zero gate error — honest,
and still exercises the full snapshot->hash->record path."""
from __future__ import annotations
import time

from .base import JobResult, register
from ..models import DeviceSnapshot


class AerAdapter:
    def __init__(self, backend_id: str = "aer.qasm", method: str = "automatic"):
        self.backend_id = backend_id
        self._method = method

    def describe(self) -> DeviceSnapshot:
        # VERIFY: qiskit-aer AerSimulator import path
        from qiskit_aer import AerSimulator
        sim = AerSimulator(method=self._method)
        nq = sim.configuration().n_qubits
        return DeviceSnapshot(
            backend_id=self.backend_id,
            captured_at=time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            source="simulator.ideal",
            num_qubits=nq,
            coupling_map=[],           # all-to-all for a statevector sim
            gate_errors={},            # ideal -> none
            t1_us={}, t2_us={}, queue_depth=0,
        )

    def run(self, canonical_qasm: str, shots: int, seed: int) -> JobResult:
        # VERIFY: qiskit>=1.2 qasm3 loader + AerSimulator.run signature
        from qiskit import transpile
        from qiskit.qasm3 import loads
        from qiskit_aer import AerSimulator

        qc = loads(canonical_qasm)
        if not qc.clbits:              # ensure measurements exist for counts
            qc.measure_all()
        sim = AerSimulator(method=self._method)
        t0 = time.time()
        job = sim.run(transpile(qc, sim), shots=shots, seed_simulator=seed)
        res = job.result()
        counts = {k.replace(" ", ""): v for k, v in res.get_counts().items()}
        return JobResult(
            status="COMPLETED", counts=counts,
            backend_job_ref=f"aer://{job.job_id()}",
            wall_ms=int((time.time() - t0) * 1000),
            raw_metadata={"method": self._method, "seed": seed},
        )


register("aer.qasm", lambda **k: AerAdapter("aer.qasm"))
