"""Tests du moteur (étapes 3 et 4). Données SYNTHÉTIQUES : aucun accès réseau."""
import numpy as np
import pandas as pd
import pytest

from meanrev.config import Params
from meanrev.engine import appliquer_decalage, backtest, drawdown, indicateurs
from meanrev.metrics import (dates_separation, evaluer_reglage_test, metriques, optimiser_sur_reglage,
                             reference_achat_conserve)


def ou(n=1500, seed=0, theta=0.1, sigma=1.0):
    """Processus d'Ornstein-Uhlenbeck (retour à la moyenne) en niveaux de prix."""
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = x[i - 1] - theta * x[i - 1] + sigma * rng.standard_normal()
    return pd.Series(100 + x, index=pd.bdate_range("2010-01-01", periods=n), name="Adj Close")


P0 = Params(frais_bps=0, slippage_bps=0)


def test_signal_en_t_pas_applique_au_rendement_de_t():
    px = ou()
    df = backtest(px, P0).df
    jours_signal = df.index[(df["etat"] != 0) & (df["etat"].shift(1).fillna(0) == 0)]
    assert len(jours_signal) > 0
    for d in jours_signal:
        assert df.loc[d, "exposition"] == 0   # exposition nulle le jour du signal
        assert df.loc[d, "ret_brut"] == 0     # donc rendement de la stratégie nul ce jour-là
    # le décalage est appliqué UNE seule fois : exposition_t == etat_{t-1} * levier
    pd.testing.assert_series_equal(df["exposition"], appliquer_decalage(df["etat"], 1) * P0.levier,
                                   check_names=False)
    assert (df["exposition"].iloc[1:].to_numpy() == df["etat"].iloc[:-1].to_numpy()).all()


def test_decalage_deux_est_un_cran_plus_tard():
    px = ou()
    e1 = backtest(px, Params(frais_bps=0, slippage_bps=0, decalage=1)).df
    e2 = backtest(px, Params(frais_bps=0, slippage_bps=0, decalage=2)).df
    assert (e2["exposition"].iloc[2:].to_numpy() == e1["etat"].iloc[:-2].to_numpy()).all()


def test_alignement_positions_rendements_calcul_manuel():
    px = ou()
    df = backtest(px, P0).df
    np.testing.assert_allclose(df["ret_brut"], df["exposition"] * px.pct_change().fillna(0))


def test_les_frais_ne_peuvent_pas_ameliorer_le_net():
    px = ou(seed=3)
    sans = backtest(px, Params(frais_bps=0, slippage_bps=0)).df
    avec = backtest(px, Params(frais_bps=10, slippage_bps=5)).df
    assert (avec["ret_net"] <= sans["ret_net"] + 1e-15).all()
    assert avec["capital"].iloc[-1] <= sans["capital"].iloc[-1]
    np.testing.assert_allclose(avec["ret_brut"], sans["ret_brut"])  # le brut ne dépend pas des frais
    with pytest.raises(AssertionError):
        Params(frais_bps=-1).valider()  # frais négatifs interdits


def test_cout_manuel_entree_et_sortie():
    px = ou(seed=1)
    p = Params(frais_bps=10, slippage_bps=0, levier=1.0)
    bt = backtest(px, p)
    tr = bt.trades
    # 1 unité de turnover à l'entrée, 1 à la sortie (la sortie manque si la position reste ouverte)
    unites = 2 * (tr["statut"] == "clôturée").sum() + (tr["statut"] == "ouverte").sum()
    assert bt.df["turnover"].sum() == pytest.approx(unites)
    assert bt.df["cout"].sum() == pytest.approx(unites * 10 / 1e4)


def test_aucune_transaction_ne_plante_pas():
    px = pd.Series(np.linspace(100, 101, 200), index=pd.bdate_range("2020-01-01", periods=200))
    bt = backtest(px, P0)
    m = metriques(bt)
    assert m["nb_transactions"] == 0 and np.isnan(m["taux_gain"])
    assert m["rendement_total"] == 0 and m["max_drawdown"] == 0
    assert np.isnan(m["sharpe"])  # volatilité nulle -> Sharpe impossible (ni 0 ni inf)
    assert any("Aucune transaction" in a for a in bt.avertissements)


def test_ecart_type_nul_donne_z_nan_sans_division_par_zero():
    px = pd.Series(50.0, index=pd.bdate_range("2020-01-01", periods=100))
    assert indicateurs(px, 20)["z"].isna().all()
    assert np.isfinite(metriques(backtest(px, P0))["rendement_total"])


def test_serie_trop_courte():
    bt = backtest(ou(n=10), P0)
    assert bt.df.empty and bt.avertissements
    m = metriques(bt)
    assert np.isnan(m["rendement_total"]) and m["nb_transactions"] == 0


def test_echauffement_pas_de_signal_avant_fenetre_complete():
    df = backtest(ou(), P0).df
    assert df["z"].iloc[:P0.fenetre - 1].isna().all()
    assert (df["etat"].iloc[:P0.fenetre] == 0).all()


def test_drawdown_calcule_sur_capital_net():
    px = ou(seed=5)
    p = Params(frais_bps=20, slippage_bps=10)
    bt = backtest(px, p)
    manuel = bt.df["capital"] / np.maximum.accumulate(bt.df["capital"].to_numpy()) - 1
    np.testing.assert_allclose(bt.df["drawdown"], manuel)
    assert metriques(bt)["max_drawdown"] == pytest.approx(manuel.min())
    assert (bt.df["drawdown"] <= 0).all()
    pd.testing.assert_series_equal(drawdown(pd.Series([100, 120, 90, 130.0])), pd.Series([0, 0, -0.25, 0.0]))


def test_indicateurs_causaux_futur_sans_effet():
    px = ou()
    a = indicateurs(px, 20)["z"]
    px2 = px.copy()
    px2.iloc[800:] += 999  # on modifie le futur
    pd.testing.assert_series_equal(a.iloc[:800], indicateurs(px2, 20)["z"].iloc[:800])


def test_valeur_du_jour_incluse_dans_la_fenetre():
    px = pd.Series([1.0, 2, 3, 4, 5], index=pd.bdate_range("2020-01-01", periods=5))
    ind = indicateurs(px, 3)
    assert ind["moyenne"].iloc[2] == pytest.approx(2.0)  # moyenne(1,2,3) : inclut P_t
    assert ind["z"].iloc[2] == pytest.approx((3 - 2.0) / 1.0)


def test_long_only_sans_short_et_pas_de_retournement_direct():
    px = ou(seed=7)
    assert (backtest(px, P0).df["exposition"] >= 0).all()
    df = backtest(px, Params(mode="long_short", frais_bps=0, slippage_bps=0)).df
    assert (df["exposition"] < 0).any()                           # le short est bien utilisé
    assert (df["exposition"].diff().abs().iloc[1:] <= 1 + 1e-12).all()  # jamais +1 -> -1 en une barre


def test_transactions_coherentes_avec_capital():
    p = Params(frais_bps=5, slippage_bps=2)
    bt = backtest(ou(seed=2), p)
    assert (bt.trades["statut"] == "clôturée").sum() > 5
    # sans levier, une position à la fois : somme des résultats = variation du capital
    assert bt.trades["resultat_net"].sum() == pytest.approx(bt.df["capital"].iloc[-1] - p.capital, rel=1e-6)


def test_separation_chronologique_et_dates():
    px = ou()
    d = dates_separation(px.index, 0.7)
    assert d["fin_reglage"] < d["debut_test"]
    assert d["debut_reglage"] == px.index[0] and d["fin_test"] == px.index[-1]
    assert abs((px.index <= d["fin_reglage"]).mean() - 0.7) < 0.01


def test_test_utilise_le_passe_pour_les_fenetres_sans_compter_ses_rendements():
    r = evaluer_reglage_test(ou(), P0)
    test = r["test"].df
    assert test.index[0] == r["dates"]["debut_test"]
    assert test["capital"].iloc[0] == pytest.approx(P0.capital)  # repart du capital initial
    assert not test["z"].iloc[:5].isna().any()                    # fenêtres déjà initialisées
    assert test["exposition"].iloc[0] == 0                        # aucune position héritée du Réglage


def test_reglage_independant_du_test():
    px = ou()
    d = dates_separation(px.index, 0.7)
    px_alt = px.copy()
    px_alt[px_alt.index > d["fin_reglage"]] *= 3  # on bouleverse le Test
    assert metriques(evaluer_reglage_test(px, P0)["reglage"]) == metriques(evaluer_reglage_test(px_alt, P0)["reglage"])
    g = {"fenetre": [10, 20], "seuil_entree": [1.5, 2.0]}
    pd.testing.assert_frame_equal(optimiser_sur_reglage(px, P0, g, 1), optimiser_sur_reglage(px_alt, P0, g, 1))


def test_reference_achat_conserve():
    px = ou()
    d = dates_separation(px.index, 0.7)
    ref = reference_achat_conserve(px, Params(frais_bps=0, slippage_bps=0), d["debut_test"], d["fin_test"])
    t = px[px.index >= d["debut_test"]]
    assert ref["rendement_total"] == pytest.approx(t.iloc[-1] / t.iloc[0] - 1)
