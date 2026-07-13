# qattest Evidence Bundle Specification — `qattest.evidence/v1`

Status: **Stable**. This document specifies the portable evidence format produced
by qattest and the exact algorithm any independent party can use to verify one.
The reference verifier is [`verify_bundle.py`](verify_bundle.py) — ~50 lines of
Python standard library, no qattest imports.

The design goal: **an auditor with this document and a SHA-256 implementation can
re-verify a bundle in any programming language.**

---

## 1. Primitives

### 1.1 Canonical JSON

A JSON value is serialized canonically as:

- object keys sorted lexicographically (Unicode code point order),
- no insignificant whitespace (separators `,` and `:`),
- UTF-8 encoding, non-ASCII characters NOT escaped,
- numbers as produced by standard JSON serialization of integers
  (v1 records contain only integers, strings, arrays, objects, and null).

Python reference: `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`

### 1.2 Content address

```
H(value) = "sha256:" + lowercase_hex( SHA-256( UTF-8( canonical_json(value) ) ) )
```

### 1.3 Genesis constant

The chain anchor is the hash of 32 zero bytes:

```
GENESIS = "sha256:" + lowercase_hex( SHA-256( 0x00 * 32 ) )
        = "sha256:66687aadf862bd776c8fc18b8e9f8e20089714856ee233b3902a591d0d5f2925"
```

---

## 2. Bundle structure

A bundle is a single JSON document:

```json
{
  "schema": "qattest.evidence/v1",
  "canonical_qasm": "<canonical OpenQASM 3 text>",
  "record": { ... AuditRecord ... }
}
```

### 2.1 AuditRecord fields

| Field | Type | Meaning |
|---|---|---|
| `record_id` | string (UUID) | Unique id of this record |
| `prev_record_hash` | string | `record_hash` of the preceding ledger record, or GENESIS |
| `submitted_at` | string | ISO-8601 UTC timestamp at append time |
| `logical_time` | int | Monotonic sequence number (1-based) |
| `circuit` | object | `{circuit_id, canonical_qasm, width, depth, shots, seed}` |
| `routing` | object | `{policy, candidates, selected, justification}` |
| `device_snapshot` | object | Backend state at submission, incl. `snapshot_hash` |
| `result` | object | `{status, counts, result_hash, backend_job_ref, wall_ms}` |
| `supersedes` | string \| null | `record_id` this record corrects, or null |
| `actor` | string | Who submitted |
| `tool_version` | string | Producing software version |
| `record_hash` | string | `H(record minus record_hash)` — seals the record |

### 2.2 Device snapshot fields

`backend_id`, `captured_at`, `source` (`"qdmi.fomac" | "qrmi.metadata" |
"simulator.ideal" | "mock"`), `num_qubits`, `coupling_map`, `gate_errors`,
`t1_us`, `t2_us`, `queue_depth`, `snapshot_hash`.

`snapshot_hash = H(snapshot minus snapshot_hash)`.

---

## 3. Verification algorithm

A bundle is VALID iff all four checks pass:

1. **Circuit binding** — `H({"canonical_qasm": bundle.canonical_qasm})
   == record.circuit.circuit_id`
   *(the QASM you are reading is the circuit that ran)*
2. **Snapshot integrity** — remove `snapshot_hash` from `record.device_snapshot`;
   `H(remainder) == snapshot_hash`
   *(the recorded device state is intact)*
3. **Result integrity** — `H(record.result.counts) == record.result.result_hash`
   *(the measurement counts are intact)*
4. **Record seal** — remove `record_hash` from `record`;
   `H(remainder) == record.record_hash`
   *(nothing anywhere in the record was altered)*

Failure of any check MUST be reported with the specific check that failed.

## 4. Ledger chain invariants (context)

Bundles are exported from a ledger that maintains:

- **I1 CHAIN** — `record[n].prev_record_hash == record[n-1].record_hash`, genesis-anchored.
- **I2 INTEGRITY** — every record satisfies check 4 above.
- **I3 APPEND-ONLY** — records are never mutated or deleted.
- **I4 SUPERSESSION** — corrections are new records pointing at the superseded one; both remain.

A single bundle proves integrity of one record (checks 1–4). Chain membership
(I1) is verified against the ledger, or against a published chain-tip checkpoint.

## 5. Stated limitations of v1

- **Structural, not semantic, circuit identity.** Two algebraically equivalent
  circuits written differently hash differently. v1 collapses formatting
  differences only. This is documented, not hidden.
- **Integrity, not authorship.** v1 records are hashed but not signed. A v2
  schema will add detached signatures (including post-quantum schemes) over
  `record_hash`.
- **Timestamps are producer-asserted.** External anchoring of chain tips
  (RFC 3161 / transparency logs) is a planned extension.

## 6. Versioning

The `schema` field is the contract. Verifiers MUST reject unknown schema ids.
Any change to canonical serialization, hash construction, or required fields is
a new schema id (`qattest.evidence/v2`, ...). v1 bundles remain verifiable forever.
