"""Tests de la phase 3 : diagnostic du retour à la moyenne, taille de position par cible de volatilité, paires et page Diagnostic."""
import math

import numpy as np
import pandas as pd
import pytest
from aides_nav import appli

from meanrev import config, diagnostic, lecture
from meanrev.config import Params
from meanrev.engine import backtest, tailles_positions


def indice(n):
    return pd.bdate_range("2010-01-04", periods=n, name="Date")


def marche(n=2000, graine=1, derive=0.0003, vol=0.01):
    """Prix FICTIFS en marche aléatoire (log-prix = somme de bruits)."""
    rng = np.random.default_rng(graine)
    return pd.Series(100 * np.exp(np.cumsum(derive + vol * rng.standard_normal(n))), index=indice(n), name="Adj Close")


def retour(n=2000, graine=1, phi=0.9, vol=0.01):
    """Prix FICTIFS dont le LOG est un AR(1) stationnaire (retour à la moyenne net)."""
    rng = np.random.default_rng(graine)
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + vol * rng.standard_normal()
    return pd.Series(100 * np.exp(x), index=indice(n), name="Adj Close")


# ------------------------------------------------------------------------------------------ valeurs critiques et ADF
def test_valeurs_critiques_asymptotiques_connues():
    assert diagnostic.valeur_critique(0.05, 10 ** 7) == pytest.approx(-2.8615, abs=2e-3)
    assert diagnostic.valeur_critique(0.01, 10 ** 7) == pytest.approx(-3.4304, abs=2e-3)
    assert diagnostic.valeur_critique(0.05, 10 ** 7, engle_granger=True) == pytest.approx(-3.3361, abs=2e-3)
    assert diagnostic.valeur_critique(0.05, 100) == pytest.approx(-2.89, abs=0.01)               # valeur de table pour n = 100 : plus exigeante qu'en grand échantillon


def test_adf_rejette_une_serie_stationnaire_et_pas_une_marche_aleatoire():
    r = diagnostic.adf(np.log(retour().to_numpy()))
    assert r["rejet"] is True or r["rejet"] == True  # noqa: E712
    assert r["stat"] < r["cv"] < 0
    assert diagnostic.adf(np.log(marche(graine=3).to_numpy()))["rejet"] == False  # noqa: E712


def test_adf_taux_de_rejet_sous_marche_aleatoire_proche_du_niveau():
    """Vérifie par simulation les valeurs critiques recopiées : ≈ 5 % de rejets quand H0 est vraie (tolérance large, 150 séries)."""
    rng = np.random.default_rng(7)
    n_rej = sum(bool(diagnostic.adf(np.cumsum(rng.standard_normal(1200)))["rejet"]) for _ in range(150))
    assert n_rej / 150 <= 0.12


def test_adf_trop_court_renvoie_nan_pas_une_conclusion():
    r = diagnostic.adf(np.cumsum(np.random.default_rng(0).standard_normal(100)))
    assert math.isnan(r["stat"]) and r["rejet"] is None


# ------------------------------------------------------------------------------------------ Hurst et demi-vie
def test_hurst_marche_aleatoire_dans_son_intervalle():
    h = diagnostic.hurst(marche(), n_perm=60)
    assert h["bas"] < h["h"] < h["haut"] and 0.4 < h["h"] < 0.6


def test_hurst_distingue_retour_a_la_moyenne_et_tendance():
    assert diagnostic.hurst(retour(phi=0.9), n_perm=20)["h"] < 0.35
    rng = np.random.default_rng(5)
    inc = np.zeros(2000)
    for i in range(1, 2000):
        inc[i] = 0.9 * inc[i - 1] + 0.01 * rng.standard_normal()      # incréments autocorrélés : tendance
    tendance = pd.Series(100 * np.exp(np.cumsum(inc)), index=indice(2000))
    h = diagnostic.hurst(tendance, n_perm=20)
    assert h["h"] > 0.6 and h["h"] > h["haut"]               # au-dessus de l'intervalle d'une marche aléatoire


def test_demi_vie_ar1_proche_de_la_valeur_theorique():
    d = diagnostic.demi_vie_ou(np.log(retour(n=6000, phi=0.95).to_numpy()))
    assert d["definie"] and d["jours"] == pytest.approx(math.log(2) / -math.log(0.95), rel=0.25)


def test_demi_vie_non_definie_si_la_serie_diverge():
    x = np.cumsum(np.full(500, 0.01)) + 0.001 * np.arange(500) ** 1.5       # croissance accélérée : φ ≥ 1
    d = diagnostic.demi_vie_ou(x)
    assert not d["definie"] and math.isnan(d["jours"])


# ------------------------------------------------------------------------------------------ étude d'événements
def test_evenements_positifs_apres_chute_sur_serie_a_retour_a_la_moyenne():
    s = retour(n=3000, phi=0.9)
    ev = diagnostic.etude_evenements(s, Params(), s.index[0], s.index[-1], horizons=[5])
    assert ev["Excès après z ≤ −seuil"].iloc[0] > 0 and ev["Excès après z ≥ +seuil"].iloc[0] < 0


def test_evenements_ne_regardent_pas_apres_la_fin_de_la_periode():
    s = marche(n=1500)
    fin = s.index[1000]
    a = diagnostic.etude_evenements(s, Params(), s.index[200], fin)
    s2 = s.copy()
    s2.iloc[1001:] *= 3.0                      # on bouleverse tout ce qui suit la période : le résultat ne doit pas changer
    b = diagnostic.etude_evenements(s2, Params(), s2.index[200], fin)
    pd.testing.assert_frame_equal(a, b)


def test_evenements_espaces_d_au_moins_h_jours():
    s = retour(n=2500)
    ev = diagnostic.etude_evenements(s, Params(), s.index[0], s.index[-1], horizons=[1, 20])
    assert ev["n (bas)"].iloc[0] >= ev["n (bas)"].iloc[1]     # plus l'horizon est long, moins il reste d'épisodes distincts


# ------------------------------------------------------------------------------------------ tableau
def test_tableau_diagnostic_structure_et_periodes():
    tab = diagnostic.tableau_diagnostic({"AAA": marche(n=2000), "BBB": retour(n=2000)}, Params(), n_perm=10)
    assert set(tab["Période"]) == {"Réglage", "Test", "Toute la période"} and set(tab["Actif"]) == {"AAA", "BBB"}
    assert tab.loc[tab["Période"] == "Toute la période", "Rendement net stratégie"].isna().all()
    assert (tab["Hurst bas"] <= tab["Hurst haut"]).all()


def test_tableau_ignore_les_series_trop_courtes():
    assert diagnostic.tableau_diagnostic({"X": marche(n=300)}, Params(), n_perm=5).empty


# ------------------------------------------------------------------------------------------ taille de position
def test_taille_fixe_par_defaut_egale_au_levier():
    s = retour(n=600)
    etat = np.array([0, 1, 1, 0, 0, 1, 0] * 3)
    t, n = tailles_positions(etat, s.iloc[:len(etat)], Params(levier=1.5))
    assert np.all(t == 1.5) and n == 0


def test_taille_cible_fixee_a_l_entree_et_plafonnee():
    s = retour(n=400, vol=0.02)
    etat = np.zeros(len(s), dtype=int)
    etat[100:110] = 1
    etat[200:205] = 1
    p = Params(cible_vol_pct=10.0)
    t, _ = tailles_positions(etat, s, p)
    vol100 = s.pct_change().rolling(config.VOL_FENETRE).std().iloc[100] * math.sqrt(252)
    assert t[100] == pytest.approx(min(1.0, 0.10 / vol100)) and np.all(t[100:110] == t[100])      # figée jusqu'à la sortie
    assert t[200] != t[100]                                                                       # nouvelle entrée, nouvelle taille
    assert np.all(t <= p.levier)


def test_taille_ne_depend_pas_de_l_avenir():
    s = retour(n=400, vol=0.02)
    etat = np.zeros(len(s), dtype=int)
    etat[100:110] = 1
    p = Params(cible_vol_pct=10.0)
    a, _ = tailles_positions(etat, s, p)
    s2 = s.copy()
    s2.iloc[101:] *= 2.0                       # tout ce qui suit l'entrée est modifié
    b, _ = tailles_positions(etat, s2, p)
    assert a[100] == b[100]


def test_cible_de_volatilite_ne_change_que_la_taille_pas_les_signaux():
    s = retour(n=2000)
    fixe, cible = backtest(s, Params()), backtest(s, Params(cible_vol_pct=10.0))
    assert (fixe.df["etat"] == cible.df["etat"]).all()
    assert list(fixe.trades["date_entree"]) == list(cible.trades["date_entree"])
    assert cible.df["exposition"].abs().max() <= 1.0 and cible.df["exposition"].abs().max() > 0
    assert (cible.df["exposition"].abs() <= fixe.df["exposition"].abs() + 1e-12).all()


def test_cible_zero_reproduit_exactement_le_comportement_historique():
    s = retour(n=1500)
    a, b = backtest(s, Params()), backtest(s, Params(cible_vol_pct=0.0))
    pd.testing.assert_frame_equal(a.df, b.df)


def test_cible_negative_refusee():
    with pytest.raises(AssertionError):
        Params(cible_vol_pct=-1.0).valider()


def test_comparer_tailles_structure_et_courbes():
    tab, courbes = diagnostic.comparer_tailles(retour(n=2500), Params(), cibles=[0.0, 10.0])
    assert set(tab["Cible (%)"]) == {0.0, 10.0} and set(tab["Période"]) == {"Réglage", "Test"}
    assert set(courbes) == {"fixe", "cible 10 %"}
    f, c = (tab[(tab["Cible (%)"] == v) & (tab["Période"] == "Test")].iloc[0] for v in (0.0, 10.0))
    assert c["Taille moyenne en position"] <= f["Taille moyenne en position"] and c["Transactions"] == f["Transactions"]


# ------------------------------------------------------------------------------------------ paires
def paire_cointegree(n=2500, graine=4):
    rng = np.random.default_rng(graine)
    b = np.cumsum(0.0003 + 0.01 * rng.standard_normal(n))
    ecart = np.zeros(n)
    for i in range(1, n):
        ecart[i] = 0.9 * ecart[i - 1] + 0.01 * rng.standard_normal()
    a = 0.8 * b + ecart + 0.5
    ix = indice(n)
    return pd.Series(100 * np.exp(a), index=ix), pd.Series(100 * np.exp(b), index=ix)


def test_paire_cointegree_detectee_et_beta_proche_du_vrai():
    a, b = paire_cointegree()
    pr = diagnostic.paire(a, b, Params())
    assert pr["beta"] == pytest.approx(0.8, abs=0.1)
    assert pr["eg_reglage"]["rejet"] == True and pr["adf_test"]["rejet"] == True  # noqa: E712


def test_deux_marches_independantes_ne_sont_pas_declarees_cointegrees():
    a, b = marche(graine=11), marche(graine=12)
    pr = diagnostic.paire(a, b, Params())
    assert pr["eg_reglage"]["rejet"] == False  # noqa: E712


def test_beta_estime_sur_le_reglage_seulement():
    a, b = paire_cointegree()
    p = Params()
    pr = diagnostic.paire(a, b, p)
    fin = pr["dates"]["fin_reglage"]
    a2 = a.copy()
    a2[a2.index > fin] *= 5.0                  # le Test est bouleversé : β (estimé sur le Réglage) ne bouge pas
    assert diagnostic.paire(a2, b, p)["beta"] == pytest.approx(pr["beta"])


def test_paire_historique_trop_court():
    assert diagnostic.paire(marche(n=300), marche(n=300, graine=2), Params()) is None


def test_portage_paire_degrade_le_rendement_et_met_les_couts_a_l_echelle():
    a, b = paire_cointegree()
    pr = diagnostic.paire(a, b, Params())
    tab, extra = diagnostic.portage_paire(pr, Params(), n_tirages=50)
    assert tab["Rendement net"].is_monotonic_decreasing and tab["Rendement net"].iloc[0] > tab["Rendement net"].iloc[-1]
    q = extra["backtest"].params
    assert q.frais_bps == pytest.approx(Params().frais_bps * (1 + abs(pr["beta"]))) and q.mode == "long_short"
    assert (tab["Transactions"] == tab["Transactions"].iloc[0]).all()      # le coût d'emprunt ne change pas les signaux


def test_balayage_paires_nombre_de_paires():
    series = {"A": marche(graine=1), "B": marche(graine=2), "C": marche(graine=3)}
    assert len(diagnostic.balayage_paires(series, Params())) == 3


# ------------------------------------------------------------------------------------------ lectures
def test_lecture_diagnostic_meme_verdict_pour_deux_actifs_semblables():
    tab = diagnostic.tableau_diagnostic({"SPY": marche(graine=1), "TLT": marche(graine=2, derive=-0.0002)}, Params(), n_perm=20)
    texte = " ".join(lecture.lecture_diagnostic(tab, Params()))
    assert "SPY" in texte and "TLT" in texte and "Limites" in texte
    assert lecture.lecture_diagnostic(pd.DataFrame(), Params()) == []


def test_lecture_evenements_et_tailles_et_paires_ne_concluent_pas_a_la_rentabilite():
    s = retour(n=3000)
    ev = diagnostic.etude_evenements(s, Params(), s.index[0], s.index[-1])
    tab, _ = diagnostic.comparer_tailles(s, Params(), cibles=[0.0, 10.0, 20.0])
    a, b = paire_cointegree()
    pr = diagnostic.paire(a, b, Params())
    tp, extra = diagnostic.portage_paire(pr, Params(), n_tirages=30)
    textes = (lecture.lecture_evenements(ev, "X", "Test") + lecture.lecture_tailles(tab, "X")
              + lecture.lecture_paires("A / B", pr, diagnostic.balayage_paires({"A": a, "B": b}, Params()), tp, extra["hasard"]))
    assert textes and all("rentable" not in t.lower() or "pas" in t.lower() for t in textes)
    assert any("Limites" in t for t in textes)


# ------------------------------------------------------------------------------------------ interface
def test_page_diagnostic_s_affiche_avec_ses_trois_onglets(cache_synthetique):
    at = appli("Diagnostic", termine=True, timeout=300).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Retour à la moyenne", "Taille de position", "Paires"]
