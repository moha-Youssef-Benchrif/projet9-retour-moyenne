import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


import numpy as np
import pandas as pd
import pytest

from meanrev import config, data


@pytest.fixture
def cache_synthetique(tmp_path, monkeypatch):
    """Cache de prix FICTIFS (SPY) dans un dossier temporaire : aucune donnée réelle, aucun accès réseau."""
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")
    rng = np.random.default_rng(0)
    x = np.zeros(1200)
    for i in range(1, 1200):
        x[i] = x[i - 1] * 0.9 + rng.standard_normal()
    brut = pd.DataFrame({"Adj Close": 100 + x}, index=pd.bdate_range("2018-01-01", periods=1200, name="Date"))
    data.mettre_a_jour("SPY", fetch_fn=lambda t, d, f: (brut, {"currency": "USD"}))
    return tmp_path
