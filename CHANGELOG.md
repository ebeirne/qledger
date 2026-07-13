# Changelog

All notable changes to qattest are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versioning follows [SemVer](https://semver.org/).

## [0.1.0] - 2026-07-13

### Added
- Append-only, hash-chained audit ledger over SQLite (invariants I1–I4).
- Canonical JSON hashing core (`hashing.py`) — stdlib-only trust primitive.
- OpenQASM 3 structural canonicalization with dependency-free fallback.
- Policy router (`explicit`, `lowest_2q_error`, `cheapest_feasible`) that records
  submission-time device snapshots for every candidate backend.
- Backend adapters: deterministic mock (2 variants), Qiskit Aer, MQT DDSIM
  (direct + QDMI routes), QRMI remote (simulators only).
- Evidence bundle export (`qattest.evidence/v1`) and standalone stdlib-only
  verifier `verify_bundle.py`.
- CLI: `run`, `verify`, `replay`, `evidence`, `log`.
- Test suite (hashing, canonicalization, ledger chain/tamper, router policy).
- Full-receipt demo including live tamper detection.
