"""Coût d'exécution dépendant de la volatilité (phase 9) : équivalence au facteur 0, monotonie, causalité, page."""
from __future__ import annotations

import numpy as np
import pandas as pd

from meanrev import config, couts, engine, lecture, metrics


def _serie(graine: int = 1, n: int = 1500) -> pd.Series:
    rng = np.random.default_rng(graine)
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = x[i - 1] * 0.9 + rng.standard_normal()
    return pd.Series(100 + x, index=pd.bdate_range("2015-01-01", periods=n))


def _bt():
    s, p = _serie(), config.Params()
    return s, metrics.evaluer_reglage_test(s, p)["test"]


def test_facteur_zero_redonne_exactement_le_rendement_net_de_base():
    s, bt = _bt()
    net, moyen = couts.net_cout_variable(bt, s, 0.0)
    pd.testing.assert_series_equal(net, bt.df["ret_net"], check_names=False)
    assert abs(moyen - (bt.params.frais_bps + bt.params.slippage_bps)) < 1e-9


def test_un_facteur_plus_grand_ne_peut_que_baisser_le_rendement_et_monter_le_cout():
    s, bt = _bt()
    tab = couts.comparer_facteurs(bt, s)
    assert tab["Rendement net"].is_monotonic_decreasing
    assert tab["Coût moyen (bps)"].is_monotonic_increasing
    assert len(tab) == len(couts.FACTEURS)


def test_la_volatilite_utilisee_est_connue_la_veille_et_ne_regarde_pas_le_futur():
    s = _serie()
    v = couts.volatilite_connue(s)
    pd.testing.assert_series_equal(v.iloc[:800], couts.volatilite_connue(s.iloc[:800]), check_names=False)
    modifie = s.copy()
    modifie.iloc[900:] *= 3.0
    pd.testing.assert_series_equal(v.iloc[:901], couts.volatilite_connue(modifie).iloc[:901], check_names=False)
    assert v.iloc[: config.VOL_FENETRE].isna().all()


def test_les_positions_ne_dependent_pas_du_cout():
    s, bt = _bt()
    avant = bt.df["exposition"].copy()
    couts.comparer_facteurs(bt, s)
    pd.testing.assert_series_equal(bt.df["exposition"], avant)


def test_backtest_vide_donne_un_tableau_vide_et_aucune_lecture():
    p = config.Params()
    vide = engine.backtest(_serie(n=10), p)
    tab = couts.comparer_facteurs(vide, _serie(n=10))
    assert tab.empty and lecture.lecture_cout_variable(tab, {}) == []


def test_la_lecture_rappelle_que_le_facteur_est_un_scenario():
    s, bt = _bt()
    texte = " ".join(lecture.lecture_cout_variable(couts.comparer_facteurs(bt, s), couts.volatilite_aux_echanges(bt, s))).lower()
    assert "scénario" in texte and "aucun écart acheteur-vendeur" in texte


def test_la_page_robustesse_affiche_le_cout_variable(cache_synthetique):
    from tests.test_robustesse import appli
    at = appli("Robustesse", termine=True).run()
    assert not at.exception
    assert any("Un coût qui monte avec la volatilité" in s.value for s in at.subheader)
