from qledger.router import route


def test_lowest_2q_error_picks_lower():
    _, d = route("lowest_2q_error", ["mock.a", "mock.b"])
    assert d.selected == "mock.a"          # 0.004 < 0.009
    assert "mock.a" in d.snapshots and "mock.b" in d.snapshots


def test_explicit_requires_single():
    import pytest
    with pytest.raises(ValueError):
        route("explicit", ["mock.a", "mock.b"])
