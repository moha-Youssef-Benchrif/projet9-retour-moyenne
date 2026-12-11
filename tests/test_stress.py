"""Pires jours du marché (phase 18) : sélection exacte, exposition lue sur la position effective, lecture prudente."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from meanrev import config, engine, lecture, stress


def _serie(n: int = 1200, graine: int = 4) -> pd.Series:
    rng = np.random.default_rng(graine)
    idx = pd.bdate_range("2015-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, n))), index=idx, name="Adj Close")


def test_les_pires_jours_sont_les_plus_forts_replis_dans_l_ordre():
    bt = engine.backtest(_serie(), config.Params())
    tab = stress.pires_jours(bt, 10)
    attendu = bt.df["ret_actif"].nsmallest(10)
    assert list(tab["Date"]) == list(attendu.index)
    assert np.allclose(tab["Rendement de l'actif"], attendu.to_numpy())
    assert tab["Rendement de l'actif"].is_monotonic_increasing


def test_l_exposition_et_le_rendement_net_sont_ceux_du_backtest_le_meme_jour():
    bt = engine.backtest(_serie(), config.Params())
    tab = stress.pires_jours(bt, 8)
    for _, r in tab.iterrows():
        assert r["Exposition"] == bt.df.loc[r["Date"], "exposition"]
        assert r["Rendement net de la stratégie"] == pytest.approx(bt.df.loc[r["Date"], "ret_net"])


def test_un_jour_non_expose_n_a_pas_de_perte_brute():
    bt = engine.backtest(_serie(), config.Params())
    tab = stress.pires_jours(bt, 20)
    libres = tab[tab["Exposition"] == 0]
    assert (libres["Rendement net de la stratégie"] <= 1e-12).all() and (libres["Rendement net de la stratégie"] >= -0.01).all()


def test_synthese_compte_les_jours_exposes_et_les_effets_cumules():
    tab = pd.DataFrame({"Date": pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03"]), "Rendement de l'actif": [-0.1, -0.05, -0.02],
                        "Exposition": [1.0, 0.0, 1.0], "Rendement net de la stratégie": [-0.1, 0.0, -0.02]})
    s = stress.synthese(tab)
    assert s["n"] == 3 and s["n_exposes"] == 2
    assert s["effet_actif"] == pytest.approx(0.9 * 0.95 * 0.98 - 1)
    assert s["effet_strategie"] == pytest.approx(0.9 * 0.98 - 1)


def test_serie_trop_courte_ou_vide_donne_un_tableau_vide():
    assert stress.pires_jours(engine.backtest(_serie(10), config.Params())).empty
    assert stress.synthese(pd.DataFrame()) == {}


def test_n_est_borne_par_le_nombre_de_jours():
    bt = engine.backtest(_serie(60), config.Params(fenetre=5))
    assert len(stress.pires_jours(bt, 1000)) == len(bt.df)


def test_lecture_pires_jours_est_prudente_et_tolere_le_vide():
    assert lecture.lecture_pires_jours(pd.DataFrame(), {}, "Test") == []
    bt = engine.backtest(_serie(), config.Params())
    tab = stress.pires_jours(bt)
    texte = " ".join(lecture.lecture_pires_jours(tab, stress.synthese(tab), "Test"))
    assert "ne disent rien de la réaction à un krach futur" in texte
