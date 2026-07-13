"""MQT DDSIM adapter.

Two routes to the same simulator:
  (A) direct  : from mqt.ddsim import DDSIMProvider           (simplest)
  (B) via QDMI: from mqt.core.plugins.qiskit import QDMIProvider
                -> QDMISampler over 'MQT Core DDSIM QDMI Device' (no auth)

Route B is the standards-aligned path (this is the QDMI hardware-abstraction the
whole thesis leans on) but its API surface is younger. Start on A, switch the two
marked lines to B once you've confirmed the QDMI device names against MQT Core docs.
"""
from __future__ import annotations
import time

from .base import JobResult, register
from ..models import DeviceSnapshot


class DDSIMAdapter:
    def __init__(self, backend_id: str = "mqt.ddsim", use_qdmi: bool = False):
        self.backend_id = backend_id
        self._use_qdmi = use_qdmi

    def _backend(self):
        if self._use_qdmi:
            # VERIFY: route B — MQT Core QDMI provider + local DDSIM device name
            from mqt.core.plugins.qiskit import QDMIProvider
            prov = QDMIProvider()
            return prov.get_backend("MQT Core DDSIM QDMI Device")
        else:
            # VERIFY: route A — direct DDSIM provider backend name
            from mqt.ddsim import DDSIMProvider
            return DDSIMProvider().get_backend("qasm_simulator")

    def describe(self) -> DeviceSnapshot:
        be = self._backend()
        # BackendV2.target exposes num_qubits + coupling; QDMI populates it from FoMaC.
        nq = getattr(be, "num_qubits", None) or be.configuration().n_qubits
        cmap = []
        try:
            cm = be.target.build_coupling_map()
            cmap = [list(e) for e in cm.get_edges()] if cm else []
        except Exception:
            pass
        return DeviceSnapshot(
            backend_id=self.backend_id,
            captured_at=time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            source="qdmi.fomac" if self._use_qdmi else "simulator.ideal",
            num_qubits=nq, coupling_map=cmap,
            gate_errors={}, t1_us={}, t2_us={}, queue_depth=0,
        )

    def run(self, canonical_qasm: str, shots: int, seed: int) -> JobResult:
        from qiskit import transpile
        from qiskit.qasm3 import loads
        qc = loads(canonical_qasm)
        if not qc.clbits:
            qc.measure_all()
        be = self._backend()
        t0 = time.time()
        # VERIFY: DDSIM run() seed kwarg name (seed_simulator vs seed)
        job = be.run(transpile(qc, be), shots=shots, seed_simulator=seed)
        counts = {k.replace(" ", ""): v for k, v in job.result().get_counts().items()}
        return JobResult(
            status="COMPLETED", counts=counts,
            backend_job_ref=f"ddsim://{self.backend_id}/{seed}",
            wall_ms=int((time.time() - t0) * 1000),
            raw_metadata={"via": "qdmi" if self._use_qdmi else "direct"},
        )


register("mqt.ddsim", lambda **k: DDSIMAdapter("mqt.ddsim", use_qdmi=False))
register("mqt.ddsim.qdmi", lambda **k: DDSIMAdapter("mqt.ddsim.qdmi", use_qdmi=True))
