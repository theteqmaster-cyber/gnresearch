import sys
from pathlib import Path

import pytest

MCR_CORE_DIR = Path(__file__).resolve().parent.parent
if str(MCR_CORE_DIR) not in sys.path:
    sys.path.insert(0, str(MCR_CORE_DIR))

from mcr_db import McrDatabase  # noqa: E402


@pytest.fixture
def tmp_db(tmp_path: Path) -> McrDatabase:
    """Fresh isolated MCR Core SQLite database per test."""
    return McrDatabase(db_path=tmp_path / "test_mcrcore.db")
