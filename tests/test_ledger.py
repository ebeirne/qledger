import os, json, sqlite3, tempfile
from qledger.ledger import Ledger
from qledger.hashing import hash_obj


def _mk(tmp):
    led = Ledger(tmp)
    for i in range(3):
        counts = {"00": 10 + i, "11": 10 - i}
        led.append(
            circuit={"circuit_id": hash_obj({"i": i}), "canonical_qasm": f"c{i}",
                     "width": 2, "depth": 1, "shots": 20, "seed": i},
            routing={"policy": "explicit", "candidates": ["mock.a"],
                     "selected": "mock.a", "justification": "test"},
            device_snapshot={"backend_id": "mock.a", "snapshot_hash": hash_obj({"s": i})},
            result={"status": "COMPLETED", "counts": counts,
                    "result_hash": hash_obj(counts), "backend_job_ref": "x", "wall_ms": 1},
            actor="test", tool_version="t",
        )
    return led


def test_chain_intact():
    with tempfile.TemporaryDirectory() as d:
        led = _mk(os.path.join(d, "l.db"))
        ok, msg = led.verify()
        led.close()   # release the file so Windows can delete the tempdir
        assert ok, msg


def test_tamper_detected():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "l.db")
        _mk(path).close()
        raw = sqlite3.connect(path)
        lt, payload = raw.execute(
            "SELECT logical_time, payload FROM records ORDER BY logical_time LIMIT 1"
        ).fetchone()
        p = json.loads(payload)
        p["result"]["counts"]["00"] += 1
        raw.execute("UPDATE records SET payload=? WHERE logical_time=?",
                    (json.dumps(p, sort_keys=True, separators=(",", ":")), lt))
        raw.commit(); raw.close()
        led = Ledger(path)
        ok, msg = led.verify()
        led.close()
        assert not ok and "TAMPER" in msg
