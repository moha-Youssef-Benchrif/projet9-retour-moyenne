"""Tests de l'analyse par régime (onglet « Régimes »). Données synthétiques, aucun réseau."""
import numpy as np
import pandas as pd
import pytest

from meanrev import regimes
from meanrev.config import Params
from meanrev.engine import backtest
from test_engine import ou

P0 = Params(frais_bps=0, slippage_bps=0)


def test_regimes_causaux_le_futur_ne_change_pas_le_passe():
    px = ou()
    a = regimes.classer_regimes(px)["regime"]
    px2 = px.copy()
    px2.iloc[900:] *= 1.5  # on bouleverse le futur
    b = regimes.classer_regimes(px2)["regime"]
    pd.testing.assert_series_equal(a.iloc[:900], b.iloc[:900])


def test_pas_de_regime_avant_remplissage_des_fenetres():
    reg = regimes.classer_regimes(ou(), fen_vol=20, fen_tend=100)
    assert reg["regime"].iloc[:99].isna().all()   # moyenne 100 jours incomplète
    assert reg["regime"].notna().any()


def test_performance_alignee_sur_le_regime_de_la_veille():
    px = ou(seed=4)
    bt = backtest(px, P0)
    reg = regimes.classer_regimes(px)
    perf = regimes.performance_par_regime(bt, reg)
    veille = reg["regime"].shift(1).reindex(bt.df.index)
    for _, lig in perf.iterrows():
        masque = veille == lig["regime"]
        assert lig["jours"] == int(masque.sum())
        assert lig["jours_exposes"] == int((bt.df.loc[masque, "exposition"] != 0).sum())
        attendu = float((1 + bt.df.loc[masque, "ret_net"]).prod() - 1)
        assert lig["rendement_net_cumule"] == pytest.approx(attendu)
    assert perf["jours"].sum() == int(veille.notna().sum())


def test_indicateur_de_fiabilite():
    px = ou(seed=1)
    perf = regimes.performance_par_regime(backtest(px, P0), regimes.classer_regimes(px))
    assert ((perf["jours_exposes"] >= regimes.MIN_EXPOSES_FIABLE) == perf["fiable"]).all()


def test_serie_trop_courte_sans_erreur():
    px = ou(n=50)
    bt = backtest(px, P0)
    perf = regimes.performance_par_regime(bt, regimes.classer_regimes(px))
    assert perf.empty
    assert regimes.transactions_par_regime(bt, regimes.classer_regimes(px), px).empty


def test_transactions_par_regime_coherentes():
    px = ou(seed=2)
    bt = backtest(px, P0)
    reg = regimes.classer_regimes(px)
    trr = regimes.transactions_par_regime(bt, reg, px)
    assert not trr.empty
    assert trr["transactions"].sum() <= len(bt.trades)
    assert set(trr["regime"]) <= set(reg["regime"].dropna().unique())
    assert (trr["taux_gain"].between(0, 1)).all()


def test_sans_transaction_aucun_plantage():
    px = pd.Series(np.linspace(100, 130, 300), index=pd.bdate_range("2020-01-01", periods=300))
    bt = backtest(px, P0)
    reg = regimes.classer_regimes(px)
    assert regimes.transactions_par_regime(bt, reg, px).empty
    regimes.performance_par_regime(bt, reg)  # ne doit pas lever
