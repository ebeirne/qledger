"""Append-only, hash-chained audit ledger over SQLite.

Invariants (named, so tests can reference them):
  I1  CHAIN:   record[n].prev_record_hash == record[n-1].record_hash  (genesis for n=0)
  I2  INTEGRITY: record_hash == H(record minus record_hash)
  I3  APPEND-ONLY: rows are never UPDATEd or DELETEd by this API
  I4  SUPERSESSION: a correction is a new row whose `supersedes` points at the old row;
      both remain in the chain.
"""
from __future__ import annotations
import sqlite3
import time
import uuid
from dataclasses import asdict
from typing import Optional

from .hashing import GENESIS, canonical_json, hash_obj
from .models import AuditRecord

_SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    logical_time      INTEGER PRIMARY KEY,   -- monotonic sequence (system-time order)
    record_id         TEXT    UNIQUE NOT NULL,
    prev_record_hash  TEXT    NOT NULL,
    record_hash       TEXT    NOT NULL,
    submitted_at      TEXT    NOT NULL,
    supersedes        TEXT,                   -- record_id this corrects, or NULL
    payload           TEXT    NOT NULL        -- canonical_json(asdict(record))
);
CREATE INDEX IF NOT EXISTS idx_records_rid ON records(record_id);
CREATE INDEX IF NOT EXISTS idx_records_sup ON records(supersedes);
"""


class Ledger:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.executescript(_SCHEMA)
        self.db.commit()

    def close(self):
        """Release the SQLite handle (needed for clean teardown on Windows)."""
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _tip(self) -> tuple[int, str]:
        row = self.db.execute(
            "SELECT logical_time, record_hash FROM records ORDER BY logical_time DESC LIMIT 1"
        ).fetchone()
        return (0, GENESIS) if row is None else (row[0], row[1])

    def append(
        self, *, circuit: dict, routing: dict, device_snapshot: dict, result: dict,
        actor: str, tool_version: str, supersedes: Optional[str] = None,
    ) -> AuditRecord:
        lt_prev, prev_hash = self._tip()
        rec = AuditRecord(
            record_id=str(uuid.uuid4()),
            prev_record_hash=prev_hash,
            submitted_at=time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            logical_time=lt_prev + 1,
            circuit=circuit, routing=routing, device_snapshot=device_snapshot,
            result=result, supersedes=supersedes, actor=actor, tool_version=tool_version,
        )
        rec.record_hash = rec.compute_hash()  # seals I2
        self.db.execute(
            "INSERT INTO records "
            "(logical_time, record_id, prev_record_hash, record_hash, submitted_at, supersedes, payload) "
            "VALUES (?,?,?,?,?,?,?)",
            (rec.logical_time, rec.record_id, rec.prev_record_hash, rec.record_hash,
             rec.submitted_at, rec.supersedes, canonical_json(asdict(rec))),
        )
        self.db.commit()
        return rec

    def verify(self) -> tuple[bool, str]:
        """Walk the chain, re-checking I1 and I2 for every row."""
        prev = GENESIS
        n = 0
        for lt, stored_hash, stored_prev, payload in self.db.execute(
            "SELECT logical_time, record_hash, prev_record_hash, payload "
            "FROM records ORDER BY logical_time ASC"
        ):
            import json
            rec = json.loads(payload)
            if stored_prev != prev:                      # I1
                return False, f"chain break at logical_time={lt}: prev-hash mismatch"
            d = dict(rec); d.pop("record_hash")
            if hash_obj(d) != stored_hash:               # I2
                return False, (f"TAMPER at logical_time={lt}: record_hash mismatch "
                               f"(record_id={rec['record_id']})")
            prev = stored_hash
            n += 1
        return True, f"OK: {n} records, chain intact"

    def get(self, record_id: str) -> Optional[dict]:
        import json
        row = self.db.execute(
            "SELECT payload FROM records WHERE record_id=?", (record_id,)
        ).fetchone()
        return json.loads(row[0]) if row else None

    def latest_effective(self, record_id: str) -> Optional[dict]:
        """Follow supersession forward: return the record that currently supersedes
        `record_id`, if any, else the record itself (I4)."""
        import json
        row = self.db.execute(
            "SELECT payload FROM records WHERE supersedes=? ORDER BY logical_time DESC LIMIT 1",
            (record_id,)
        ).fetchone()
        return json.loads(row[0]) if row else self.get(record_id)
