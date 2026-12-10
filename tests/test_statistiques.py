"""Outils de significativité : propriétés vérifiables (placement, reproductibilité, causalité, cohérence avec le moteur)."""
import math

import numpy as np
import pandas as pd
import pytest
from aides_nav import appli

from meanrev import lecture
from meanrev import statistiques as st
from meanrev.config import Params
from meanrev.engine import backtest
from meanrev.metrics import evaluer_reglage_test


def serie_retour_moyenne(n=2500, seed=0, phi=0.9):
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + rng.standard_normal()
    return pd.Series(100 + x, index=pd.bdate_range("2010-01-01", periods=n, name="Date"))


@pytest.fixture(scope="module")
def bt_test():
    prix = serie_retour_moyenne()
    ev = evaluer_reglage_test(prix, Params())
    assert len(ev["test"].trades) >= 10               # le scénario synthétique doit produire des transactions
    return ev["test"]


# ---------------------------------------------------------------------------------------------------- placement
@pytest.mark.parametrize("seed", range(20))
def test_placement_respecte_durees_et_separation(seed):
    rng = np.random.default_rng(seed)
    durees = np.array([5, 3, 10, 1])
    pos = st._placer_segments(rng, 60, durees)
    assert [(pos == i).sum() for i in range(4)] == list(durees)                       # durées exactes
    exp = pos >= 0
    changements = np.flatnonzero(np.diff(pos) != 0)
    for i in changements:                                                             # jamais deux segments collés
        assert not (exp[i] and exp[i + 1])


def test_placement_tient_dans_le_cas_limite():
    durees = np.array([4, 4, 4])                                                      # 12 + 2 séparateurs = 14 barres exactes
    pos = st._placer_segments(np.random.default_rng(0), 14, durees)
    assert (pos >= 0).sum() == 12


# ---------------------------------------------------------------------------------------------------- hasard
def test_le_reel_est_recalcule_comme_le_moteur(bt_test):
    r = st.entrees_au_hasard(bt_test, n_tirages=50)
    from meanrev.metrics import metriques
    m = metriques(bt_test)
    assert r.reel_rendement == pytest.approx(m["rendement_total"], rel=1e-9)
    assert r.reel_sharpe == pytest.approx(m["sharpe"], rel=1e-9)


def test_hasard_reproductible_et_graine_sensible(bt_test):
    a = st.entrees_au_hasard(bt_test, 200, graine=3)
    b = st.entrees_au_hasard(bt_test, 200, graine=3)
    c = st.entrees_au_hasard(bt_test, 200, graine=4)
    assert np.array_equal(a.rendements, b.rendements)
    assert not np.array_equal(a.rendements, c.rendements)


def test_hasard_p_valeur_bornee_et_coherente(bt_test):
    r = st.entrees_au_hasard(bt_test, 300)
    assert 1 / 301 <= r.p_rendement <= 1.0                                            # plancher 1/(n+1)
    assert r.n_transactions == len(bt_test.trades) and r.jours_exposes == int((bt_test.df["exposition"] != 0).sum())
    assert 0 <= r.percentile_rendement <= 100


def test_hasard_sans_transaction_renvoie_none():
    prix = pd.Series(100 + np.arange(400) * 0.01, index=pd.bdate_range("2010-01-01", periods=400))   # tendance lisse : jamais d'entrée
    bt = backtest(prix, Params(seuil_entree=3.0, stop_z=4.0))
    assert st.entrees_au_hasard(bt) is None


def test_un_actif_sans_aucune_tendance_ni_signal_donne_un_rang_banal():
    """Contrôle de bon sens : sur une marche aléatoire, la stratégie n'a aucune raison d'être « significative » à tout coup."""
    ps = []
    for seed in range(6):
        prix = pd.Series(100 * np.exp(np.cumsum(np.random.default_rng(100 + seed).normal(0, 0.01, 2500))),
                         index=pd.bdate_range("2010-01-01", periods=2500))
        bt = evaluer_reglage_test(prix, Params())["test"]
        r = st.entrees_au_hasard(bt, 300)
        if r is not None:
            ps.append(r.p_rendement)
    assert ps and max(ps) > 0.05                                                       # au moins un cas non significatif sur 6


# ---------------------------------------------------------------------------------------------------- bootstrap
def test_bootstrap_intervalle_ordonne_et_reproductible(bt_test):
    a = st.bootstrap_blocs(bt_test.df["ret_net"], bt_test.params, bloc=20, n_tirages=300, graine=1)
    b = st.bootstrap_blocs(bt_test.df["ret_net"], bt_test.params, bloc=20, n_tirages=300, graine=1)
    assert a.rendement[0] <= a.rendement[1] <= a.rendement[2]
    assert a.sharpe[0] <= a.sharpe[1] <= a.sharpe[2]
    assert a.rendement == b.rendement and 0 <= a.p_sharpe_non_positif <= 1


def test_bootstrap_refuse_une_serie_trop_courte():
    p = Params()
    assert st.bootstrap_blocs(pd.Series(np.zeros(30)), p, bloc=20) is None


def test_bootstrap_serie_constante_n_a_pas_de_sharpe():
    r = st.bootstrap_blocs(pd.Series(np.full(200, 0.001)), Params(), bloc=10, n_tirages=50)
    assert all(math.isnan(x) for x in r.sharpe)                                       # écart-type nul : NaN, jamais 0 trompeur


# ---------------------------------------------------------------------------------------------------- walk-forward
@pytest.fixture(scope="module")
def wf():
    prix = serie_retour_moyenne(n=2200, seed=5)
    grille = {"fenetre": [10, 20], "seuil_entree": [1.5, 2.0]}
    return prix, st.walk_forward(prix, Params(), train=800, test=250, grille=grille, min_trades=5)


def test_walk_forward_fenetres_disjointes_et_chronologiques(wf):
    prix, (tab, synth) = wf
    assert len(tab) == synth["n_fenetres"] >= 4
    tests = [tuple(pd.Timestamp(x) for x in t.split(" → ")) for t in tab["Test"]]
    for (_d0, f0), (d1, _f1) in zip(tests, tests[1:], strict=False):
        assert f0 < d1                                                                # aucune fenêtre de test ne chevauche la suivante
    for (_, tr_fin), (te_deb, _) in zip((tuple(pd.Timestamp(x) for x in t.split(" → ")) for t in tab["Entraînement"]), tests, strict=True):
        assert tr_fin < te_deb                                                        # l'entraînement précède toujours son test


def test_walk_forward_ne_voit_pas_le_futur(wf):
    """Le résultat d'une fenêtre ne change pas si l'on supprime tout ce qui suit sa fin de test."""
    prix, (tab, _) = wf
    fin_test_0 = pd.Timestamp(tab["Test"].iloc[0].split(" → ")[1])
    grille = {"fenetre": [10, 20], "seuil_entree": [1.5, 2.0]}
    tab2, _ = st.walk_forward(prix[prix.index <= fin_test_0], Params(), train=800, test=250, grille=grille, min_trades=5)
    assert len(tab2) == 1
    assert tab2["rendement_opt"].iloc[0] == pytest.approx(tab["rendement_opt"].iloc[0], rel=1e-12)
    assert tab2["rendement_bh"].iloc[0] == pytest.approx(tab["rendement_bh"].iloc[0], rel=1e-12)


def test_walk_forward_serie_trop_courte():
    tab, synth = st.walk_forward(serie_retour_moyenne(n=500), Params(), train=800, test=250)
    assert tab.empty and synth == {}


def test_walk_forward_reglages_choisis_dans_la_grille(wf):
    _, (tab, synth) = wf
    assert set(tab["fenetre"]) <= {10, 20} and set(tab["seuil_entree"]) <= {1.5, 2.0}
    assert synth["reglages_distincts"] >= 1 and synth["fenetres_positives"] <= synth["n_fenetres"]


# ---------------------------------------------------------------------------------------------------- exposition égale
def test_reference_exposition_egale(bt_test):
    ref = st.reference_exposition_egale(bt_test)
    assert ref["fraction"] == pytest.approx((bt_test.df["exposition"] != 0).mean())
    assert ref["rendement"] == pytest.approx(np.prod(1 + ref["fraction"] * bt_test.df["ret_actif"].to_numpy()) - 1)
    assert st.reference_exposition_egale(backtest(pd.Series([1.0]), Params())) == {}


# ---------------------------------------------------------------------------------------------------- lectures
def test_lecture_hasard_ne_conclut_pas_trop(bt_test):
    txt = " ".join(lecture.lecture_hasard(st.entrees_au_hasard(bt_test, 200)))
    assert "distinguable" in txt and "valeur p" in txt
    assert "rentable" not in txt.lower() and "prouv" not in txt.lower().replace("ne prouve", "")
    assert "pas** l'effet" in txt or "pas** l" in txt                                  # limite sur l'effet « acheter la baisse »


def test_lecture_walk_forward_compte_les_fenetres(wf):
    _, (tab, synth) = wf
    txt = " ".join(lecture.lecture_walk_forward(synth, tab))
    assert f"{synth['n_fenetres']}" in txt and "Limites" in txt


# ---------------------------------------------------------------------------------------------------- interface
def test_page_significativite_affiche_hasard_et_incertitude(cache_synthetique):
    at = appli("Significativité", termine=True).run()
    assert not at.exception
    libelles = {m.label for m in at.metric}
    assert {"Rendement net réel", "Médiane au hasard", "Rang du réel", "Valeur p", "Rendement net (90 %)", "Sharpe (90 %)"} <= libelles
    assert any("Au seuil usuel de 5 %" in m.value for m in at.markdown)                # lecture calculée présente
    assert any(b.key == "btn_wf" for b in at.button)


def test_walk_forward_non_execute_puis_execute_au_clic(cache_synthetique):
    at = appli("Significativité", termine=True).run()
    assert any("Non exécuté" in i.value for i in at.info)                              # rien n'est présenté comme calculé
    at.button(key="btn_wf").click().run()
    assert not at.exception
    assert any("Période trop courte" in w.value for w in at.warning) or "wf" in at.session_state   # 1 200 barres : trop court ou calculé


def test_l_onglet_ordre_des_transactions_s_affiche_sans_erreur_et_previent_que_ce_n_est_pas_une_prevision(cache_synthetique):
    at = appli("Significativité", termine=True).run()
    assert not at.exception
    assert "Ordre des transactions" in [t.label for t in at.tabs]
    assert any("ne dépend pas de l'ordre" in c.value for c in at.caption)
    assert "ne dit rien de transactions futures" in " ".join(m.value for m in at.markdown)
