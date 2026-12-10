"""Filtre de tendance (phase 14) : causalité, neutralité sans filtre, effet limité aux entrées, comparaison Réglage/Test."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from meanrev import config, engine, filtre, lecture


def _serie(n: int = 600, graine: int = 1) -> pd.Series:
    rng = np.random.default_rng(graine)
    idx = pd.bdate_range("2015-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, n))), index=idx, name="Adj Close")


@settings(max_examples=25, deadline=None)
@given(st.integers(min_value=120, max_value=300), st.sampled_from(filtre.FENETRES_TENDANCE))
def test_la_tendance_ne_regarde_pas_le_futur(k, fen):
    prix = _serie(400, graine=k)
    modifie = prix.copy()
    modifie.iloc[k:] = modifie.iloc[k:] * 1.7
    a, b = filtre.tendance(prix, fen), filtre.tendance(modifie, fen)
    pd.testing.assert_series_equal(a.iloc[:k], b.iloc[:k])


def test_la_tendance_est_inconnue_pendant_l_echauffement_et_vaut_plus_ou_moins_un_ensuite():
    t = filtre.tendance(_serie(), 50)
    assert (t.iloc[:49] == 0).all()
    assert set(t.iloc[49:].unique()) <= {-1, 1}


def test_une_fenetre_trop_courte_est_refusee():
    with pytest.raises(ValueError):
        filtre.tendance(_serie(), 1)


def test_un_filtre_toujours_haussier_ne_change_rien():
    prix, p = _serie(), config.Params()
    tout_haussier = pd.Series(1, index=prix.index)
    base, avec = engine.backtest(prix, p), engine.backtest(prix, p, tendance=tout_haussier)
    pd.testing.assert_frame_equal(base.df, avec.df)
    pd.testing.assert_frame_equal(base.trades, avec.trades)


def test_un_filtre_toujours_baissier_ou_inconnu_interdit_tout_long():
    prix, p = _serie(), config.Params()
    for valeur in (-1, 0):
        bt = engine.backtest(prix, p, tendance=pd.Series(valeur, index=prix.index))
        assert bt.trades.empty and (bt.df["etat"] == 0).all()


def test_le_filtre_ne_porte_que_sur_les_entrees_les_transactions_filtrees_sont_un_sous_ensemble():
    prix, p = _serie(1500, graine=3), config.Params()
    base = engine.backtest(prix, p)
    avec = engine.backtest(prix, p, tendance=filtre.tendance(prix, 100))
    assert len(avec.trades) <= len(base.trades)
    # toute entrée retenue par le filtre figurait déjà parmi les entrées de la base, à la même date
    colonne = "date_entree" if "date_entree" in base.trades.columns else base.trades.columns[0]
    assert set(avec.trades[colonne]) <= set(base.trades[colonne])


def test_mode_long_short_le_short_n_est_permis_qu_en_tendance_baissiere():
    prix = _serie(1500, graine=5)
    p = config.Params(mode="long_short")
    bt = engine.backtest(prix, p, tendance=pd.Series(1, index=prix.index))
    assert (bt.df["etat"] >= 0).all()      # tendance haussière partout : aucun short
    bt = engine.backtest(prix, p, tendance=pd.Series(-1, index=prix.index))
    assert (bt.df["etat"] <= 0).all()      # tendance baissière partout : aucun long


def test_comparer_filtres_donne_deux_periodes_par_variante_et_une_valeur_p_sur_le_test():
    tab = filtre.comparer_filtres(_serie(1500), config.Params(), n_tirages=50)
    assert len(tab) == 2 * (1 + len(filtre.FENETRES_TENDANCE))
    assert tab["Filtre"].iloc[0] == "Sans filtre (base)"
    test = tab[tab["Période"] == "Test"]
    assert test["Valeur p (hasard)"].notna().sum() >= 1
    assert tab[tab["Période"] == "Réglage"]["Valeur p (hasard)"].isna().all()


def test_la_variante_sans_filtre_reproduit_le_backtest_de_base():
    prix, p = _serie(1500), config.Params()
    tab = filtre.comparer_filtres(prix, p, n_tirages=20)
    base = tab[(tab["Filtre"] == "Sans filtre (base)") & (tab["Période"] == "Test")].iloc[0]
    from meanrev.metrics import dates_separation, metriques
    d = dates_separation(prix.index, p.part_reglage)
    m = metriques(engine.backtest(prix, p, debut=d["debut_test"], fin=d["fin_test"]))
    assert base["Rendement net"] == pytest.approx(m["rendement_total"])


def test_lecture_filtres_ne_designe_aucun_gagnant_et_tolere_le_vide():
    assert lecture.lecture_filtres(pd.DataFrame()) == []
    tab = filtre.comparer_filtres(_serie(1500), config.Params(), n_tirages=20)
    texte = " ".join(lecture.lecture_filtres(tab)).lower()
    assert "non optimisées" in texte
    assert "meilleur filtre" not in texte and "filtre gagnant" not in texte and "stratégie gagnante" not in texte
