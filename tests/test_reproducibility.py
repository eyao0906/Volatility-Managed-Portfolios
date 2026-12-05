from pathlib import Path

import pytest

from scripts.run_phase1 import ROOT, run as run_phase1


def test_legacy_phase1_entrypoint_refuses_to_replace_archived_outputs():
    protected = ROOT / "results" / "original_algorithm" / "managed_factor_returns.csv"
    assert protected.exists()
    with pytest.raises(FileExistsError, match="already exist and are preserved"):
        run_phase1(offline=True)
    assert protected.exists()