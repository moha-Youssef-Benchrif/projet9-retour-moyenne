"""Portefeuille multi-actifs (phase 8) : moyenne exacte, équivalence avec un actif seul, causalité, cas limites."""
from __future__ import annotations

import numpy as np
import pandas as pd

from meanrev import config, engine, lecture, metrics, portefeuille


def _serie(graine: int, n: int = 900) -> pd.Series:
    rng = np.random.default_rng(graine)
    idx = pd.bdate_range("2015-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, n))), index=idx, name="Adj Close")


def test_deux_actifs_identiques_donnent_le_meme_resultat_qu_un_seul():
    p, s = config.Params(), _serie(1)
    res = portefeuille.construire({"A": s, "B": s.copy()}, p)
    assert res is not None
    d = metrics.dates_separation(s.index, p.part_reglage)
    seul = engine.backtest(s, p, debut=d["debut_test"], fin=d["fin_test"]).df["ret_net"]
    pd.testing.assert_series_equal(res["rendements"]["A"], seul, check_names=False)
    cap = res["capital"]["Portefeuille de la stratégie"]
    assert abs(cap.iloc[-1] - p.capital * (1 + seul).prod()) < 1e-6


def test_le_rendement_du_portefeuille_est_la_moyenne_des_rendements_des_actifs():
    p = config.Params()
    res = portefeuille.construire({"A": _serie(1), "B": _serie(2), "C": _serie(3)}, p)
    assert res is not None
    attendu = p.capital * (1 + res["rendements"].mean(axis=1)).cumprod()
    pd.testing.assert_series_equal(res["capital"]["Portefeuille de la stratégie"], attendu, check_names=False)
    assert res["actifs"] == ["A", "B", "C"]
    assert res["tableau"]["Ligne"].tolist()[:2] == ["Portefeuille de la stratégie", "Portefeuille achat-conservation"]


def test_un_seul_actif_ou_un_historique_trop_court_donne_none():
    p = config.Params()
    assert portefeuille.construire({"A": _serie(1)}, p) is None
    assert portefeuille.construire({"A": _serie(1, 40), "B": _serie(2, 40)}, p) is None


def test_la_periode_est_commune_aux_actifs():
    p = config.Params()
    long, court = _serie(1, 900), _serie(2, 900).iloc[200:]
    res = portefeuille.construire({"A": long, "B": court}, p)
    assert res is not None
    assert res["rendements"].index[0] > court.index[0] and res["fin"] == court.index[-1]


def test_le_futur_d_un_actif_ne_change_pas_le_passe_du_portefeuille_avant_la_separation():
    p = config.Params()
    a, b = _serie(1), _serie(2)
    res1 = portefeuille.construire({"A": a, "B": b}, p)
    b2 = b.copy()
    b2.iloc[-30:] = b2.iloc[-30:] * 1.5
    res2 = portefeuille.construire({"A": a, "B": b2}, p)
    assert res1 is not None and res2 is not None
    pd.testing.assert_series_equal(res1["rendements"]["A"], res2["rendements"]["A"])
    pd.testing.assert_series_equal(res1["rendements"]["B"].iloc[:-31], res2["rendements"]["B"].iloc[:-31])


def test_la_lecture_est_prudente_et_rappelle_les_limites():
    res = portefeuille.construire({"A": _serie(1), "B": _serie(2)}, config.Params())
    texte = " ".join(lecture.lecture_portefeuille(res)).lower()
    assert "aucun coût de rééquilibrage" in texte and "rentable" not in texte
    assert lecture.lecture_portefeuille(None) == []


def test_l_onglet_portefeuille_s_affiche_avec_un_actif_seul_en_cache(cache_synthetique):
    from tests.test_robustesse import appli
    at = appli("Comparaison actifs", termine=True).run()
    assert not at.exception
    assert [t.label for t in at.tabs][:2] == ["Actifs côte à côte", "Portefeuille"]
    assert any("au moins deux actifs" in i.value for i in at.info)


def test_l_onglet_portefeuille_affiche_les_resultats_avec_deux_actifs_en_cache(cache_synthetique):
    from meanrev import data
    from tests.test_robustesse import appli
    rng = np.random.default_rng(5)
    x = np.zeros(1200)
    for i in range(1, 1200):
        x[i] = x[i - 1] * 0.9 + rng.standard_normal()
    brut = pd.DataFrame({"Adj Close": 100 + x}, index=pd.bdate_range("2018-01-01", periods=1200, name="Date"))
    data.mettre_a_jour("QQQ", fetch_fn=lambda t, d, f: (brut, {"currency": "USD"}))
    at = appli("Comparaison actifs", termine=True).run()
    assert not at.exception
    textes = " ".join(m.value for m in at.markdown)
    assert "Portefeuille de la stratégie" in textes or "portefeuille de la stratégie" in textes
    assert "Aucun coût de rééquilibrage" in textes or "aucun coût de rééquilibrage" in textes
