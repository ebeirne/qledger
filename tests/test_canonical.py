from qledger.canonical import canonicalize, circuit_meta

Q = "OPENQASM 3.0;\nqubit[2] q;\nh q[0];\ncx q[0], q[1];\n"


def test_formatting_invariant():
    # same circuit, different whitespace/comments -> identical canonical form
    a = canonicalize(Q)
    b = canonicalize("OPENQASM 3.0; // c\n  qubit[2] q;  h q[0];   cx q[0],q[1];\n")
    assert a == b


def test_circuit_id_present():
    m = circuit_meta(Q)
    assert m["circuit_id"].startswith("sha256:")
    assert m["canonical_qasm"]
