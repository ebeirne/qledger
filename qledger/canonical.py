"""Canonicalize OpenQASM 3 to a structural normal form and content-address it.

v1 canonicalization = parse -> re-emit via Qiskit. Collapses formatting differences.
Does NOT prove semantic equivalence (an open problem). This is stated, not hidden.

If Qiskit is unavailable, falls back to a textual normalization so the core still runs.
"""
from __future__ import annotations
from .hashing import hash_obj


def _textual_normalize(qasm: str) -> str:
    """Dependency-free fallback: strip comments, collapse whitespace, one statement
    per line, normalized comma spacing — so 'a; b;' and 'a;\\nb;' hash identically."""
    out = []
    for line in qasm.splitlines():
        line = line.split("//", 1)[0].strip()
        if not line:
            continue
        for stmt in line.split(";"):
            stmt = " ".join(stmt.replace(",", " , ").split()).replace(" , ", ", ")
            if stmt:
                out.append(stmt + ";")
    return "\n".join(out)


def canonicalize(qasm: str) -> str:
    try:
        from qiskit.qasm3 import loads, dumps  # VERIFY: qiskit>=1.2 qasm3 round-trip
        qc = loads(qasm)
        return dumps(qc)  # canonical re-emission
    except Exception:
        # Qiskit missing OR parse failure -> structural text form. Core stays usable.
        return _textual_normalize(qasm)


def circuit_meta(qasm: str) -> dict:
    """Canonical form + content address + width/depth (best-effort)."""
    canon = canonicalize(qasm)
    width = depth = None
    try:
        from qiskit.qasm3 import loads
        qc = loads(qasm)
        width, depth = qc.num_qubits, qc.depth()
    except Exception:
        pass
    return {
        "circuit_id": hash_obj({"canonical_qasm": canon}),
        "canonical_qasm": canon,
        "width": width,
        "depth": depth,
    }
