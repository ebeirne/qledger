# qattest

[![CI](https://github.com/ebeirne/qattest/actions/workflows/ci.yml/badge.svg)](https://github.com/ebeirne/qattest/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python ≥3.11](https://img.shields.io/badge/python-%E2%89%A53.11-blue.svg)](pyproject.toml)

**The flight recorder for quantum jobs.**

qattest is an auditable hybrid quantum job router: it routes OpenQASM 3 circuits
across heterogeneous backends (simulators today, QPUs tomorrow), and records every
job — the canonical circuit, the device state at submission, the routing decision
and its justification, and the result — in an **append-only, hash-chained audit
ledger**. Any single job exports as a self-contained **evidence bundle** that a
third party can verify with a ~50-line standard-library script and zero trust in
your infrastructure.

```
circuit ──► router (policy + snapshots) ──► backend adapter ──► result
                     │                                            │
                     └──────────► hash-chained ledger ◄───────────┘
                                        │
                                        └──► evidence bundle ──► independent verifier
```

## Why this exists

A quantum result is only reproducible relative to the device state that produced
it — calibration drifts, queues shift, backends differ. As quantum spending moves
"from hype to proof," buyers, funding agencies, and regulators increasingly ask
the same question: **can you prove this job ran the way you say it did?**

qattest's answer is a receipt, not a promise:

- **Content-addressed circuits** — canonical OpenQASM 3, hashed (`circuit_id`).
- **Submission-time device snapshots** — captured for *every candidate* backend,
  so the routing decision itself is auditable.
- **Tamper-evident chain** — SHA-256 hash chain over SQLite; editing one recorded
  count is detected and pinned to the exact record.
- **Independent verification** — [`verify_bundle.py`](verify_bundle.py) re-derives
  every hash from first principles; no qattest imports, no database access.
  The format is specified in [SPEC.md](SPEC.md) so it can be re-implemented in
  any language.
- **Corrections without mutations** — supersession records, never edits.

## Quick start — zero quantum dependencies

The core is pure standard library. The full audit loop runs on day one:

```bash
python -m venv .venv && source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -e .
python demo/demo.py
```

The demo routes a workload under a policy, verifies the chain, proves seeded
replay is bit-exact, exports an evidence bundle, verifies it independently — then
**tampers with the database and shows the tamper being caught**.

## Real backends

```bash
pip install -e ".[aer]"      # Qiskit Aer simulator          [verified: qiskit 2.5 / aer 0.17]
pip install -e ".[ddsim]"    # MQT DDSIM (direct + QDMI routes)
pip install -e ".[qrmi]"     # remote backends via QRMI — SIMULATORS ONLY in v1
```

Run a Bell circuit on Aer and produce a verifiable receipt:

```bash
qattest --ledger run.db run examples/bell.qasm --candidates aer.qasm --policy explicit --seed 7
qattest --ledger run.db verify                    # OK: 1 records, chain intact
qattest --ledger run.db replay <record_id>        # REPLAY EXACT (bit-exact, seeded)
qattest --ledger run.db evidence <record_id> -o bundle.json
python verify_bundle.py bundle.json               # PASS VALID: ...
qattest --ledger run.db log                       # list every recorded job
```

## Routing policies

| Policy | Behavior |
|---|---|
| `explicit` | User names the backend; recorded as such |
| `lowest_2q_error` | Picks the candidate with the lowest reported CX/CZ error at submission time |
| `cheapest_feasible` | Cheapest candidate that fits the circuit width |

Every decision is recorded with the snapshots of **all** candidates and a
human-readable justification.

## Architecture principles

1. **The trust primitive is tiny.** `hashing.py` is ~25 lines, dependency-free,
   and frozen: an auditor can re-implement it in any language.
2. **Core never imports a quantum library.** Backends implement a two-method
   protocol (`describe`, `run`); everything quantum is an optional extra.
3. **Honest limitations, stated.** v1 circuit identity is structural, not
   semantic; records are hashed, not yet signed. See [SPEC.md](SPEC.md) §5.

## Project layout

```
qattest/            core: hashing, models, canonical, ledger, router, evidence, cli
qattest/adapters/   mock (2 variants), aer, ddsim (direct + QDMI), qrmi_remote
tests/              invariant-referencing test suite
demo/demo.py        the full receipt, including live tamper detection
verify_bundle.py    standalone stdlib-only verifier — hand this to your auditor
SPEC.md             qattest.evidence/v1 bundle specification
```

## Roadmap

- **v0.2** — async submit/poll, Postgres ledger backend behind the same interface,
  chain-tip anchoring (RFC 3161 / transparency log).
- **v0.3** — signed records (including post-quantum signatures), `qattest.evidence/v2`.
- **v1.0** — hardened QDMI/QRMI adapters for HPC-center deployment, multi-tenant
  ledger service.

## Contributing & security

See [CONTRIBUTING.md](CONTRIBUTING.md). Integrity-affecting issues go through
[SECURITY.md](SECURITY.md), not the public tracker.

## License

[Apache-2.0](LICENSE)
