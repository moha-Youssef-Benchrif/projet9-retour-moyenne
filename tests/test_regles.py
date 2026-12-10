"""Règles de signal (phase 7) : causalité, équivalence avec le moteur de base, comparaison Réglage/Test."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from meanrev import config, engine, lecture, regles


def _serie(n: int = 600, graine: int = 1) -> pd.Series:
    rng = np.random.default_rng(graine)
    idx = pd.bdate_range("2015-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, n))), index=idx, name="Adj Close")


@pytest.mark.parametrize("regle", list(regles.REGLES))
def test_le_score_ne_regarde_pas_le_futur(regle):
    prix = _serie()
    complet = regles.score(prix, regle, 20)
    coupe = regles.score(prix.iloc[:400], regle, 20)
    pd.testing.assert_series_equal(complet.iloc[:400], coupe, check_names=False)


@settings(max_examples=25, deadline=None)
@given(st.integers(min_value=60, max_value=300), st.sampled_from(list(regles.REGLES)))
def test_changer_le_futur_ne_change_pas_le_passe(k, regle):
    prix = _serie(400, graine=k)
    modifie = prix.copy()
    modifie.iloc[k:] = modifie.iloc[k:] * 1.7
    a, b = regles.score(prix, regle, 20), regles.score(modifie, regle, 20)
    pd.testing.assert_series_equal(a.iloc[:k], b.iloc[:k], check_names=False)


def test_le_score_zscore_est_celui_du_moteur_et_le_backtest_est_identique():
    prix, p = _serie(), config.Params()
    pd.testing.assert_series_equal(regles.score(prix, "zscore", p.fenetre), engine.indicateurs(prix, p.fenetre)["z"], check_names=False)
    base = engine.backtest(prix, p)
    avec = engine.backtest(prix, p, score=regles.score(prix, "zscore", p.fenetre))
    pd.testing.assert_frame_equal(base.df, avec.df)
    pd.testing.assert_frame_equal(base.trades, avec.trades)


def test_pendant_l_echauffement_le_score_est_indisponible_pas_nul():
    prix = _serie()
    for regle in regles.REGLES:
        assert regles.score(prix, regle, 20).iloc[:5].isna().all()


def test_une_regle_inconnue_est_refusee():
    with pytest.raises(ValueError):
        regles.score(_serie(), "inconnue", 20)


def test_comparer_regles_donne_deux_periodes_par_regle_et_une_valeur_p_sur_le_test():
    tab = regles.comparer_regles(_serie(1500), config.Params(), n_tirages=50)
    assert len(tab) == 2 * len(regles.REGLES)
    assert set(tab["Période"]) == {"Réglage", "Test"}
    assert tab.loc[tab["Période"] == "Réglage", "Valeur p (hasard)"].isna().all()


def test_la_lecture_ne_designe_aucune_regle_gagnante():
    tab = regles.comparer_regles(_serie(1500), config.Params(), n_tirages=50)
    phrases = " ".join(lecture.lecture_regles(tab)).lower()
    assert "ne choisit rien" in phrases
    assert "rentable" not in phrases and "gagnante" not in phrases
