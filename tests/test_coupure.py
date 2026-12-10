"""Sensibilité à la coupure Réglage/Test (phase 16) : parts fixées d'avance, réglages inchangés, lecture prudente."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from meanrev import config, coupure, engine, lecture
from meanrev.metrics import dates_separation, metriques


def _serie(n: int = 1500, graine: int = 1) -> pd.Series:
    rng = np.random.default_rng(graine)
    idx = pd.bdate_range("2012-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.011, n))), index=idx, name="Adj Close")


def test_une_ligne_par_part_et_les_debuts_de_test_se_decalent_dans_le_temps():
    tab = coupure.comparer_coupures(_serie(), config.Params(), n_tirages=20)
    assert list(tab["Part Réglage"]) == list(coupure.PARTS)
    assert tab["Début du Test"].is_monotonic_increasing and tab["Début du Test"].is_unique


def test_la_ligne_70_pour_cent_reproduit_le_test_de_la_barre_laterale():
    prix, p = _serie(), config.Params()
    d = dates_separation(prix.index, p.part_reglage)
    m = metriques(engine.backtest(prix, p, debut=d["debut_test"], fin=d["fin_test"]))
    tab = coupure.comparer_coupures(prix, p, n_tirages=20)
    ligne = tab[tab["Part Réglage"] == 0.7].iloc[0]
    assert ligne["Rendement net"] == pytest.approx(m["rendement_total"])
    assert ligne["Transactions"] == m["nb_transactions"]


def test_la_coupure_ne_change_que_la_periode_pas_les_reglages():
    prix = _serie()
    a = coupure.comparer_coupures(prix, config.Params(part_reglage=0.5), n_tirages=20)
    b = coupure.comparer_coupures(prix, config.Params(part_reglage=0.8), n_tirages=20)
    pd.testing.assert_frame_equal(a, b)    # la part de la barre latérale n'influe pas : les parts testées sont fixées d'avance


def test_les_valeurs_p_sont_des_probabilites():
    tab = coupure.comparer_coupures(_serie(), config.Params(), n_tirages=30)
    assert ((tab["Valeur p (hasard)"] > 0) & (tab["Valeur p (hasard)"] <= 1)).all()


def test_lecture_coupures_est_prudente_et_tolere_le_vide():
    assert lecture.lecture_coupures(pd.DataFrame()) == []
    tab = coupure.comparer_coupures(_serie(), config.Params(), n_tirages=20)
    texte = " ".join(lecture.lecture_coupures(tab))
    assert "se chevauchent" in texte
    assert "bonne coupure" not in texte.lower() and "meilleure" not in texte.lower()
