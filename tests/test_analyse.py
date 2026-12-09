"""Tests de la logique d'analyse de la phase 4 : rendements mensuels, Sharpe glissant, pires pertes, zoom, scénarios A/B."""
import math

import numpy as np
import pandas as pd
import pytest

from meanrev import analyse, config
from meanrev.config import Params


def _serie(valeurs, debut="2020-01-01"):
    return pd.Series(valeurs, index=pd.bdate_range(debut, periods=len(valeurs)), dtype=float)


# ----------------------------------------------------------------------------- rendements mensuels
def test_rendements_mensuels_composes_et_jours():
    idx = pd.to_datetime(["2020-01-30", "2020-01-31", "2020-02-03", "2020-02-04", "2021-01-04"])
    ret = pd.Series([0.10, 0.10, -0.50, 0.0, 0.02], index=idx)
    rend, jours = analyse.rendements_mensuels(ret)
    assert rend.loc[2020, 1] == pytest.approx(1.1 * 1.1 - 1)                 # composé, pas additionné
    assert rend.loc[2020, 2] == pytest.approx(-0.50)
    assert rend.loc[2021, 1] == pytest.approx(0.02)
    assert rend.loc[2020, "Année"] == pytest.approx(1.1 * 1.1 * 0.5 - 1)
    assert jours.loc[2020, 1] == 2 and jours.loc[2020, "Année"] == 4
    assert math.isnan(rend.loc[2020, 3])                                      # mois sans barre : NaN, jamais 0
    assert list(rend.columns) == list(range(1, 13)) + ["Année"]


def test_rendements_mensuels_serie_vide():
    rend, jours = analyse.rendements_mensuels(pd.Series(dtype=float))
    assert rend.empty and jours.empty


# ----------------------------------------------------------------------------- Sharpe glissant
def test_sharpe_glissant_suit_la_formule_des_metriques():
    rng = np.random.default_rng(1)
    ret = _serie(rng.normal(0.0005, 0.01, 400))
    s = analyse.sharpe_glissant(ret, 0.02, fenetre=100)
    assert s.iloc[:99].isna().all() and s.iloc[99:].notna().all()             # NaN tant que la fenêtre n'est pas pleine
    w = ret.iloc[-100:]
    rf_j = 1.02 ** (1 / config.PERIODES_ANNEE) - 1
    attendu = (w.mean() - rf_j) / w.std(ddof=1) * math.sqrt(config.PERIODES_ANNEE)
    assert s.iloc[-1] == pytest.approx(attendu)


def test_sharpe_glissant_ecart_type_nul_donne_nan():
    s = analyse.sharpe_glissant(_serie([0.001] * 30), 0.02, fenetre=10)
    assert s.isna().all()                                                     # jamais un Sharpe infini ou 0 par défaut


# ----------------------------------------------------------------------------- pires pertes
def test_pires_drawdowns_sur_courbe_construite_a_la_main():
    cap = _serie([100, 110, 99, 105, 110, 120, 90, 100, 108])
    t = analyse.pires_drawdowns(cap)
    assert list(t.columns) == analyse.COLONNES_DRAWDOWN
    assert len(t) == 2
    pire = t.iloc[0]                                                          # 120 -> 90 : jamais regagné
    assert pire["Rang"] == 1 and pire["Profondeur"] == pytest.approx(90 / 120 - 1)
    assert pire["Plus haut"] == cap.index[5] and pire["Creux"] == cap.index[6]
    assert pd.isna(pire["Reprise"]) and math.isnan(pire["Reprise (jours)"])   # épisode non terminé : NaT, pas de date inventée
    assert pire["Durée totale (jours)"] == 3                                  # du plus haut (idx 5) à la dernière barre (idx 8)
    autre = t.iloc[1]                                                         # 110 -> 99 -> retour à 110
    assert autre["Profondeur"] == pytest.approx(99 / 110 - 1)
    assert autre["Reprise"] == cap.index[4] and autre["Baisse (jours)"] == 1 and autre["Reprise (jours)"] == 2


def test_pires_drawdowns_sans_perte_ou_trop_court():
    assert analyse.pires_drawdowns(_serie([100, 101, 102, 103])).empty
    assert analyse.pires_drawdowns(_serie([100])).empty


def test_pires_drawdowns_respecte_n_et_trie_par_profondeur():
    cap = _serie([100, 90, 100, 80, 100, 95, 100, 70, 100])
    t = analyse.pires_drawdowns(cap, n=2)
    assert len(t) == 2 and t["Profondeur"].is_monotonic_increasing
    assert t["Profondeur"].iloc[0] == pytest.approx(-0.30)


# ----------------------------------------------------------------------------- zoom sur une transaction
def test_fenetre_transaction_marge_et_bornes():
    df = pd.DataFrame({"prix": range(100)}, index=pd.bdate_range("2020-01-01", periods=100))
    trade = pd.Series({"date_entree": df.index[30], "date_sortie": df.index[40]})
    fen = analyse.fenetre_transaction(df, trade, marge=5)
    assert fen.index[0] == df.index[25] and fen.index[-1] == df.index[45]
    debut = pd.Series({"date_entree": df.index[2], "date_sortie": df.index[4]})
    assert analyse.fenetre_transaction(df, debut, marge=20).index[0] == df.index[0]        # tronquée au début des données
    ouverte = pd.Series({"date_entree": df.index[90], "date_sortie": pd.NaT})
    assert analyse.fenetre_transaction(df, ouverte, marge=5).index[-1] == df.index[-1]     # ouverte : jusqu'à la dernière barre
    hors = pd.Series({"date_entree": pd.Timestamp("1999-01-01"), "date_sortie": pd.NaT})
    assert analyse.fenetre_transaction(df, hors).empty and analyse.fenetre_transaction(df, None).empty


# ----------------------------------------------------------------------------- scénarios A/B
def _prix():
    rng = np.random.default_rng(0)
    x = np.zeros(1200)
    for i in range(1, 1200):
        x[i] = x[i - 1] * 0.9 + rng.standard_normal()
    return pd.Series(100 + x, index=pd.bdate_range("2018-01-01", periods=1200))


def test_ecarts_hypotheses():
    a = Params()
    assert analyse.ecarts_hypotheses(a, a) == []
    b = Params(fenetre=40, frais_bps=12.0)
    assert [e[0] for e in analyse.ecarts_hypotheses(a, b)] == ["Fenêtre glissante", "Frais (bps)"]
    assert analyse.ecarts_hypotheses(a, b)[0][1:] == (a.fenetre, 40)


def test_scenarios_identiques_donnent_des_ecarts_nuls():
    prix = _prix()
    comp = analyse.comparer_scenarios(prix, Params(), Params())
    assert comp["memes_dates"]
    for ligne in comp["lignes"]:
        for periode in ("reglage", "test"):
            a, ecart = ligne[f"a_{periode}"], ligne[f"ecart_{periode}"]
            assert (math.isnan(a) and math.isnan(ecart)) or ecart == 0, ligne["cle"]


def test_scenarios_differents_ecart_egal_b_moins_a():
    prix = _prix()
    comp = analyse.comparer_scenarios(prix, Params(), Params(fenetre=40))
    ligne = next(l for l in comp["lignes"] if l["cle"] == "nb_transactions")
    assert ligne["ecart_test"] == ligne["b_test"] - ligne["a_test"]
    assert any(l["ecart_test"] != 0 for l in comp["lignes"] if not math.isnan(l["ecart_test"]))     # un autre réglage change au moins une mesure
