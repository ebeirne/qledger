# Contributing to qattest

Thanks for your interest. qattest's value is trust, so contributions are held to
a specific bar: **the audit core must stay small, dependency-free, and boring.**

## Ground rules

1. **`hashing.py` is frozen.** Byte-identical output for identical inputs, forever.
   Changes to canonical serialization are a new evidence-schema version, never an
   edit to v1 behavior.
2. **Core stays stdlib-only.** Quantum libraries are optional extras behind
   adapters. If your change makes `pip install qattest` pull a quantum SDK, it
   will be rejected.
3. **The ledger is append-only.** No API that UPDATEs or DELETEs records.
   Corrections are supersessions (invariant I4).
4. **External-library calls live in adapters** and are marked `# VERIFY:` with the
   upstream doc they were checked against.

## Workflow

```bash
git clone <repo> && cd qattest
python -m venv .venv && . .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -e ".[dev]"
pytest -q                 # all tests must pass
python demo/demo.py       # the full receipt must reproduce
```

- One logical change per PR.
- New behavior needs a test that references the invariant it protects (I1–I4).
- Adapter PRs must state which library version the `# VERIFY:` calls were
  confirmed against.

## Reporting issues

Use the issue tracker for bugs and feature requests. For anything affecting the
integrity guarantees (hash collisions, chain bypass, verifier false-positives),
see [SECURITY.md](SECURITY.md) instead.
