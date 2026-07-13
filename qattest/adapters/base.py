"""The one interface every backend implements. Keep it this small on purpose:
the router and ledger depend only on this, never on any quantum library."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from ..models import DeviceSnapshot


@dataclass
class JobHandle:
    backend_id: str
    native_id: str            # provider's own job id / reference


@dataclass
class JobResult:
    status: str               # "COMPLETED" | "FAILED"
    counts: dict              # {"00000": 512, ...}
    backend_job_ref: str
    wall_ms: int
    raw_metadata: dict


@runtime_checkable
class DispatchAdapter(Protocol):
    backend_id: str

    def describe(self) -> DeviceSnapshot:
        """Point-in-time FoMaC-style snapshot, captured NOW."""
        ...

    def run(self, canonical_qasm: str, shots: int, seed: int) -> JobResult:
        """Submit and block until result. v1 is synchronous; async submit/poll is v2."""
        ...


# --- tiny registry so the CLI can name backends as strings ---
_REGISTRY = {}


def register(backend_id: str, factory):
    _REGISTRY[backend_id] = factory


def get_adapter(backend_id: str, **kwargs) -> DispatchAdapter:
    if backend_id not in _REGISTRY:
        _load_builtins()
    if backend_id not in _REGISTRY:
        raise KeyError(f"unknown backend '{backend_id}'. registered: {list(_REGISTRY)}")
    return _REGISTRY[backend_id](**kwargs)


def _load_builtins():
    # lazy imports so missing quantum deps never break the core
    from . import mock          # noqa: F401  (always available)
    try:
        from . import aer       # noqa: F401
    except Exception:
        pass
    try:
        from . import ddsim     # noqa: F401
    except Exception:
        pass
    try:
        from . import qrmi_remote  # noqa: F401
    except Exception:
        pass
