from pathlib import Path

import pytest

import mcr_agents


def test_zwanane_integration_permanently_disabled():
    assert mcr_agents.ZWANANE_INTEGRATION_ENABLED is False


def test_is_zwanane_db_detects_canonical_and_named_paths(tmp_path: Path):
    assert mcr_agents._is_zwanane_db(mcr_agents.ZWANANE_DB) is True
    assert mcr_agents._is_zwanane_db(tmp_path / "zwanane.db") is True
    assert mcr_agents._is_zwanane_db(tmp_path / "ZWANANE.DB") is True
    assert mcr_agents._is_zwanane_db(tmp_path / "mspot.db") is False


def test_ro_conn_refuses_zwanane_db(tmp_path: Path):
    fake_zw = tmp_path / "zwanane.db"
    fake_zw.write_bytes(b"")
    assert mcr_agents._ro_conn(fake_zw) is None


def test_rw_conn_raises_permission_error_on_zwanane_db(tmp_path: Path):
    fake_zw = tmp_path / "zwanane.db"
    with pytest.raises(PermissionError, match="permanently disabled"):
        mcr_agents._rw_conn(fake_zw)
    with pytest.raises(PermissionError, match="permanently disabled"):
        mcr_agents._rw_conn(mcr_agents.ZWANANE_DB)


def test_ro_and_rw_conn_still_work_for_non_zwanane_dbs(tmp_path: Path):
    other = tmp_path / "sample_app.db"
    rw = mcr_agents._rw_conn(other)
    rw.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT)")
    rw.execute("INSERT INTO items (label) VALUES ('ok')")
    rw.commit()
    rw.close()

    ro = mcr_agents._ro_conn(other)
    assert ro is not None
    row = ro.execute("SELECT label FROM items").fetchone()
    assert row["label"] == "ok"
    ro.close()
