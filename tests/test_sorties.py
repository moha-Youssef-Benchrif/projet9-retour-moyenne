"""Règles de sortie (phase 15) : variantes fixées d'avance, un seul réglage modifié, lecture honnête."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from meanrev import config, lecture, sorties


def _serie(n: int = 1500, graine: int = 1) -> pd.Series:
    rng = np.random.default_rng(graine)
    idx = pd.bdate_range("2015-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, n))), index=idx, name="Adj Close")


def test_chaque_variante_est_valide_et_ne_modifie_que_des_reglages_de_sortie():
    p = config.Params()
    for libelle, modif in sorties.VARIANTES:
        assert set(modif) <= {"duree_max", "stop_perte_pct", "stop_z"}, libelle
        from dataclasses import replace
        replace(p, **modif).valider()


def test_tableau_deux_periodes_par_variante_et_valeur_p_seulement_sur_le_test():
    tab = sorties.comparer_sorties(_serie(), config.Params(), n_tirages=30)
    assert len(tab) == 2 * len(sorties.VARIANTES)
    assert tab["Variante"].iloc[0] == "Réglages actuels"
    assert tab[tab["Période"] == "Réglage"]["Valeur p (hasard)"].isna().all()
    assert tab[tab["Période"] == "Test"]["Valeur p (hasard)"].notna().any()


def test_la_premiere_variante_reproduit_le_backtest_de_base():
    from meanrev import engine
    from meanrev.metrics import dates_separation, metriques
    prix, p = _serie(), config.Params()
    d = dates_separation(prix.index, p.part_reglage)
    m = metriques(engine.backtest(prix, p, debut=d["debut_test"], fin=d["fin_test"]))
    tab = sorties.comparer_sorties(prix, p, n_tirages=20)
    ligne = tab[(tab["Variante"] == "Réglages actuels") & (tab["Période"] == "Test")].iloc[0]
    assert ligne["Rendement net"] == pytest.approx(m["rendement_total"])


def test_la_part_de_sorties_par_retour_est_une_proportion():
    tab = sorties.comparer_sorties(_serie(), config.Params(), n_tirages=20)
    part = tab["Sorties par retour à la moyenne"].dropna()
    assert ((part >= 0) & (part <= 1)).all()


def test_lecture_signale_un_garde_fou_jamais_declenche_sans_conclure():
    assert lecture.lecture_sorties(pd.DataFrame()) == []
    base = {"Rendement net": 0.1, "Sharpe": 1.0, "Perte maximale": -0.05, "Transactions": 10, "Taux de gain": 0.8,
            "Sorties par retour à la moyenne": 1.0, "Valeur p (hasard)": 0.01}
    lignes = []
    for v in ("Réglages actuels", "Sans durée maximale"):
        lignes.append({"Variante": v, "Période": "Réglage", **base})
        lignes.append({"Variante": v, "Période": "Test", **base})
    texte = " ".join(lecture.lecture_sorties(pd.DataFrame(lignes)))
    assert "même résultat" in texte and "ne prouve pas" in texte
    assert "meilleur" not in texte.lower()
