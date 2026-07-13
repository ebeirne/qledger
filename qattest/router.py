"""Policy engine. Chooses a backend from candidates by policy, and — critically —
records the snapshots the decision was made against, so the choice is auditable."""
from __future__ import annotations
from dataclasses import dataclass

from .adapters.base import get_adapter, DispatchAdapter
from .models import DeviceSnapshot


@dataclass
class RoutingDecision:
    policy: str
    candidates: list
    selected: str
    justification: str
    snapshots: dict   # backend_id -> DeviceSnapshot.with_hash()


def _snap_all(candidates: list[str]) -> dict[str, tuple[DispatchAdapter, DeviceSnapshot]]:
    out = {}
    for bid in candidates:
        ad = get_adapter(bid)
        out[bid] = (ad, ad.describe())
    return out


def route(policy: str, candidates: list[str], *, width: int | None = None) -> tuple[DispatchAdapter, RoutingDecision]:
    snaps = _snap_all(candidates)

    if policy == "explicit":
        if len(candidates) != 1:
            raise ValueError("explicit policy needs exactly one candidate")
        sel = candidates[0]
        why = "user-specified"

    elif policy == "lowest_2q_error":
        def err(bid):
            ge = snaps[bid][1].gate_errors
            return ge.get("cx", ge.get("cz", float("inf")))
        sel = min(candidates, key=err)
        why = f"cx error {err(sel):.4g} lowest of {[f'{b}:{err(b):.4g}' for b in candidates]}"

    elif policy == "cheapest_feasible":
        if width is None:
            raise ValueError("cheapest_feasible needs circuit width")
        feasible = [b for b in candidates if snaps[b][1].num_qubits >= width]
        if not feasible:
            raise ValueError(f"no candidate fits width {width}")
        # placeholder cost model: fewer qubits = cheaper. Replace with real pricing later.
        sel = min(feasible, key=lambda b: snaps[b][1].num_qubits)
        why = f"cheapest feasible for width {width}: {sel}"

    else:
        raise ValueError(f"unknown policy '{policy}'")

    decision = RoutingDecision(
        policy=policy, candidates=list(candidates), selected=sel, justification=why,
        snapshots={b: snaps[b][1].with_hash() for b in candidates},
    )
    return snaps[sel][0], decision
