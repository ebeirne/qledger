# Security Policy

qattest is an audit tool: its threat model IS its product. Take reports seriously
and report responsibly.

## Reporting a vulnerability

Email **ethan.g.beirne@gmail.com** with subject `[qattest security]`. Please include
a reproduction. You will get an acknowledgment within 72 hours. Do not open public
issues for integrity-affecting bugs before a fix ships.

## In scope (highest priority first)

1. **Verifier false-positives** — any bundle that `verify_bundle.py` accepts but
   whose contents differ from what was recorded at run time.
2. **Chain bypass** — any way to mutate a stored record that `Ledger.verify()`
   does not detect.
3. **Canonicalization collisions** — two semantically different JSON objects or
   circuits producing the same content address (beyond the documented v1
   structural-equivalence limitation).
4. Adapter-level injection (e.g. crafted QASM that alters what gets recorded vs.
   what gets executed).

## Out of scope

- Compromise of the host running qattest (the ledger detects tampering; it cannot
  prevent a root attacker from rewriting the whole chain — external anchoring is
  on the roadmap for exactly this reason).
- Denial of service against local SQLite files.
- The documented v1 limitation that algebraically-equivalent circuits written
  differently hash differently.

## Current guarantees (v0.1)

- SHA-256 content addressing over canonical JSON.
- Hash-chained records with genesis anchor; tamper detection pins the exact record.
- Evidence bundles verifiable by an independent stdlib-only script.

Records are **not yet signed** — integrity is guaranteed, authorship is not.
Signatures (including post-quantum schemes) are planned for the v2 evidence schema.
