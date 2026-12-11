"""Tests de la phase 2 : exécution à l'ouverture, coût d'emprunt, prix d'ouverture en cache, outils de robustesse et page Robustesse."""
import math

import numpy as np
import pandas as pd
import pytest
from aides_nav import appli, cles

from meanrev import config, data, lecture, robustesse
from meanrev.config import Params
from meanrev.engine import backtest
from meanrev.metrics import evaluer_reglage_test, metriques


def serie(n=1500, graine=1, phi=0.9, base=100.0):
    """Prix FICTIFS à retour à la moyenne (AR(1)) : assez de transactions pour tester sans aucune donnée réelle."""
    rng = np.random.default_rng(graine)
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + rng.standard_normal()
    return pd.Series(base + x, index=pd.bdate_range("2012-01-02", periods=n, name="Date"), name="Adj Close")


def ouvertures(prix, graine=2, bruit=0.004):
    """Ouvertures fictives : clôture de la veille ± un petit écart de nuit."""
    rng = np.random.default_rng(graine)
    o = prix.shift(1) * (1 + bruit * rng.standard_normal(len(prix)))
    o.iloc[0] = prix.iloc[0]
    return o


P_OUV = Params(execution="ouverture")


# ------------------------------------------------------------------------------------------ moteur : exécution à l'ouverture
def test_ouverture_egale_cloture_veille_redonne_l_execution_a_la_cloture():
    s = serie()
    o = s.shift(1).fillna(s.iloc[0])          # ouverture = clôture de la veille : aucun écart de nuit
    a = backtest(s, Params())
    b = backtest(s, P_OUV, ouverture=o)
    pd.testing.assert_series_equal(a.df["ret_brut"], b.df["ret_brut"], check_names=False, atol=1e-12, rtol=0)
    pd.testing.assert_series_equal(a.df["ret_net"], b.df["ret_net"], check_names=False, atol=1e-12, rtol=0)


def test_ouverture_egale_cloture_du_jour_equivaut_a_un_decalage_de_deux_barres():
    s = serie()
    a = backtest(s, Params(decalage=2))
    b = backtest(s, P_OUV, ouverture=s.copy())  # toute la variation a lieu la nuit : la position tenue la veille la subit
    pd.testing.assert_series_equal(a.df["ret_brut"], b.df["ret_brut"], check_names=False, atol=1e-12, rtol=0)


def test_ouverture_exige_la_serie_et_un_decalage_de_un():
    s = serie(300)
    with pytest.raises(ValueError):
        backtest(s, P_OUV)
    with pytest.raises(AssertionError):
        Params(execution="ouverture", decalage=2).valider()
    with pytest.raises(AssertionError):
        Params(execution="lundi").valider()
    with pytest.raises(AssertionError):
        Params(cout_emprunt_pct=-1.0).valider()


def test_transactions_a_l_ouverture_prix_de_reference_et_resultat_coherents():
    s = serie()
    o = ouvertures(s)
    bt = backtest(s, P_OUV, ouverture=o)
    tr = bt.trades
    assert len(tr) > 20
    cloturees = tr[tr["statut"] == "clôturée"]
    for r in cloturees.head(10).itertuples():
        assert r.prix_entree == pytest.approx(o.loc[r.date_entree])      # entrée à l'ouverture de la première barre exposée
        assert r.prix_sortie == pytest.approx(o.loc[r.date_sortie])      # sortie à l'ouverture de la barre de sortie
        sous = bt.df.loc[r.date_entree:r.date_sortie, "ret_net"]
        assert r.rendement_net == pytest.approx(float(np.prod(1 + sous) - 1))


def test_ouverture_est_causale_couper_le_futur_ne_change_pas_le_passe():
    s = serie()
    o = ouvertures(s)
    fin = s.index[900]
    complet = backtest(s, P_OUV, ouverture=o).df["ret_net"]
    coupe = backtest(s, P_OUV, fin=fin, ouverture=o).df["ret_net"]
    pd.testing.assert_series_equal(complet.loc[:fin], coupe, check_names=False, atol=1e-12, rtol=0)


def test_ouverture_manquante_est_signalee_sans_inventer_de_prix():
    s = serie(400)
    o = ouvertures(s)
    o.iloc[50] = np.nan
    bt = backtest(s, P_OUV, ouverture=o)
    assert any("sans prix d'ouverture" in a for a in bt.avertissements)
    assert not bt.df["ret_net"].isna().any()


# ------------------------------------------------------------------------------------------ moteur : coût d'emprunt
def test_cout_emprunt_sans_effet_en_long_seulement_et_nul_par_defaut():
    s = serie()
    base = backtest(s, Params())
    avec = backtest(s, Params(cout_emprunt_pct=5.0))                   # long seulement : aucune position short
    pd.testing.assert_series_equal(base.df["ret_net"], avec.df["ret_net"], check_names=False)
    assert (base.df["cout_emprunt"] == 0).all()


def test_cout_emprunt_debite_la_part_short_au_taux_journalier():
    s = serie()
    ls = Params(mode="long_short", cout_emprunt_pct=2.52)
    a, b = backtest(s, Params(mode="long_short")), backtest(s, ls)
    assert (b.df["exposition"] < 0).any()
    attendu = (-b.df["exposition"]).clip(lower=0) * 0.0252 / config.PERIODES_ANNEE
    pd.testing.assert_series_equal(b.df["cout_emprunt"], attendu, check_names=False)
    assert float(b.df["capital"].iloc[-1]) < float(a.df["capital"].iloc[-1])
    # les positions ne dépendent pas du coût : seul le rendement net change
    pd.testing.assert_series_equal(a.df["exposition"], b.df["exposition"])
    assert metriques(b)["couts_totaux_usd"] > metriques(a)["couts_totaux_usd"]


# ------------------------------------------------------------------------------------------ données : prix d'ouverture
def brut_yahoo(prix, ouv_ratio=1.01):
    """Données brutes fictives au format Yahoo : Open, Close non ajustée (= 2 × prix ajusté, pour tester l'invariance d'échelle), Adj Close."""
    close = prix * 2.0
    return pd.DataFrame({"Open": close * ouv_ratio, "Close": close, "Adj Close": prix}, index=prix.index)


def test_construire_ouvertures_applique_le_rapport_open_close_au_prix_ajuste():
    s = serie(200)
    o, rap = data.construire_ouvertures(brut_yahoo(s, 1.01), s)
    pd.testing.assert_series_equal(o, s * 1.01, check_names=False, check_freq=False)    # l'échelle de Close n'importe pas
    assert rap["jours_ouverture"] == 200 and rap["jours_sans_ouverture"] == 0 and rap["rapports_extremes"] == 0


def test_construire_ouvertures_exclut_sans_inventer_et_signale_les_extremes():
    s = serie(200)
    b = brut_yahoo(s)
    b.iloc[10, b.columns.get_loc("Open")] = np.nan
    b.iloc[20, b.columns.get_loc("Open")] = -5.0
    b.iloc[30, b.columns.get_loc("Open")] = b["Close"].iloc[30] * 1.5        # +50 % d'écart intrajournalier : signalé, conservé
    b.index = b.index.tz_localize("America/New_York")                       # index avec fuseau : dates locales conservées
    o, rap = data.construire_ouvertures(b, s)
    assert s.index[10] not in o.index and s.index[20] not in o.index and s.index[30] in o.index
    assert rap["jours_sans_ouverture"] == 2 and rap["rapports_extremes"] == 1
    vide, rap2 = data.construire_ouvertures(pd.DataFrame(), s)
    assert vide.empty and rap2["jours_sans_ouverture"] == len(s)


def test_collecter_ouvertures_ecrit_son_cache_sans_toucher_aux_prix(cache_synthetique):
    prix, _ = data.lire_cache("SPY")
    p_csv, _ = data._chemins("SPY")
    avant = p_csv.read_bytes()
    r = data.collecter_ouvertures("SPY", fetch_fn=lambda t, d, f: (brut_yahoo(prix, 1.002), {}))
    assert r["statut"] == data.A_JOUR and r["rapport"]["jours_ouverture"] == len(prix)
    assert p_csv.read_bytes() == avant                                       # le cache des prix n'a pas bougé
    o, meta = data.lire_ouvertures("SPY")
    assert len(o) == len(prix) and meta["rapport"]["jours_sans_ouverture"] == 0
    trace = data.lire_trace()
    assert "SPY (ouvertures)" in set(trace["actif"]) and trace.iloc[-1]["statut"] == data.A_JOUR


def test_collecter_ouvertures_echec_garde_le_cache_precedent(cache_synthetique):
    prix, _ = data.lire_cache("SPY")
    data.collecter_ouvertures("SPY", fetch_fn=lambda t, d, f: (brut_yahoo(prix), {}))
    avant, _ = data.lire_ouvertures("SPY")

    def panne(t, d, f):
        raise ConnectionError("réseau coupé")
    r = data.collecter_ouvertures("SPY", fetch_fn=panne)
    assert r["statut"] == data.AUCUNE and "Connexion" in r["erreur"]
    apres, _ = data.lire_ouvertures("SPY")
    pd.testing.assert_series_equal(avant, apres)
    assert data.lire_trace().iloc[-1]["statut"] == data.AUCUNE
    sans_prix = data.collecter_ouvertures("QQQ", fetch_fn=lambda *a: (brut_yahoo(prix), {}))
    assert sans_prix["statut"] == data.AUCUNE and "prix" in sans_prix["erreur"]
    assert data.lire_ouvertures("QQQ") == (None, {})


# ------------------------------------------------------------------------------------------ 1. carte de sensibilité
def test_carte_sensibilite_ne_voit_jamais_le_test():
    s = serie(1800)
    p = Params()
    d = __import__("meanrev.metrics", fromlist=["x"]).dates_separation(s.index, p.part_reglage)
    modifie = s.copy()
    modifie[modifie.index > d["fin_reglage"]] *= 3.0                    # on bouleverse tout le Test
    a, b = robustesse.carte_sensibilite(s, p), robustesse.carte_sensibilite(modifie, p)
    pd.testing.assert_frame_equal(a, b)


def test_carte_sensibilite_forme_et_cellules_incoherentes():
    s = serie(1800)
    carte = robustesse.carte_sensibilite(s, Params())
    assert len(carte) == len(robustesse.FENETRES_CARTE) * len(robustesse.SEUILS_CARTE)
    assert set(carte.columns) == {"fenetre", "seuil_entree", "sharpe", "rendement", "transactions", "fiable"}
    # stop sur z à 4 : un seuil d'entrée de 4,5 est incohérent, la cellule est omise (jamais corrigée en silence)
    c2 = robustesse.carte_sensibilite(s, Params(), fenetres=[20], seuils=[2.0, 4.5])
    assert list(c2["seuil_entree"]) == [2.0]
    assert (carte.loc[~carte["fiable"], "transactions"] < robustesse.SEUIL_FIABLE).all() or carte.loc[~carte["fiable"], "sharpe"].isna().any()


def _carte(valeurs):
    """Carte 3×3 fabriquée : lignes = fenêtres 10/20/30, colonnes = seuils 1,5/2/2,5."""
    lignes = [{"fenetre": f, "seuil_entree": t, "sharpe": valeurs[i][j], "rendement": 0.0, "transactions": 50, "fiable": True}
              for i, f in enumerate([10, 20, 30]) for j, t in enumerate([1.5, 2.0, 2.5])]
    return pd.DataFrame(lignes)


def test_stabilite_distingue_plateau_et_pic_isole():
    p = Params()                                            # réglage courant : fenêtre 20, seuil 2,0 (cellule centrale)
    plateau = robustesse.stabilite_carte(_carte([[0.5, 0.6, 0.5], [0.6, 0.7, 0.6], [0.5, 0.6, 0.5]]), p)
    pic = robustesse.stabilite_carte(_carte([[-0.2, -0.1, -0.2], [-0.1, 0.9, -0.1], [-0.2, -0.1, -0.2]]), p)
    assert plateau["meilleure"]["fenetre"] == 20 and plateau["ecart_pic_voisins"] == pytest.approx(0.1)
    assert pic["ecart_pic_voisins"] == pytest.approx(1.0) and pic["part_positive"] == pytest.approx(1 / 9)
    assert pic["base"]["rang"] == 1 and pic["n_fiables"] == 9
    t_plat, t_pic = " ".join(lecture.lecture_sensibilite(plateau, p)), " ".join(lecture.lecture_sensibilite(pic, p))
    assert "plateau" in t_plat and "pic isolé" in t_pic
    assert "Réglage seulement" in t_pic and "9" in t_pic                         # limite + nombre d'essais


def test_stabilite_cellules_peu_fiables_exclues_du_classement():
    c = _carte([[0.1] * 3, [0.2, 0.3, 0.2], [0.1] * 3])
    c.loc[(c["fenetre"] == 20) & (c["seuil_entree"] == 2.0), ["fiable", "transactions"]] = [False, 3]
    st = robustesse.stabilite_carte(c, Params())
    assert st["n_fiables"] == 8 and st["base"]["fiable"] is False and st["base"]["rang"] is None
    assert "trop peu" in " ".join(lecture.lecture_sensibilite(st, Params()))
    assert robustesse.stabilite_carte(pd.DataFrame(), Params()) == {}
    assert "Aucune cellule" in lecture.lecture_sensibilite({}, Params())[0]


# ------------------------------------------------------------------------------------------ 2. coûts
def test_courbe_cout_reproduit_le_moteur_et_decroit_avec_le_cout():
    s = serie(1800)
    p = Params()
    bt = backtest(s, p)
    cout = p.frais_bps + p.slippage_bps
    courbe = robustesse.courbe_cout(bt, [0.0, cout, 50.0])
    assert courbe["rendement"].iloc[1] == pytest.approx(metriques(bt)["rendement_total"], abs=1e-12)
    assert courbe["rendement"].iloc[0] == pytest.approx(metriques(bt)["rendement_brut_total"], abs=1e-12)
    assert courbe["rendement"].is_monotonic_decreasing
    # recalcul indépendant par le moteur avec d'autres coûts
    q = Params(frais_bps=30.0, slippage_bps=20.0)
    assert courbe["rendement"].iloc[2] == pytest.approx(metriques(backtest(s, q))["rendement_total"], abs=1e-12)
    assert robustesse.courbe_cout(backtest(s.iloc[:5], p)).empty


def test_cout_equilibre_retrouve_la_cible_et_les_cas_limites():
    s = serie(1800)
    bt = backtest(s, Params())
    eq = robustesse.cout_equilibre(bt, 0.0)
    assert eq["etat"] == "ok" and eq["bps"] > 0
    assert robustesse._croissance(bt.df, eq["bps"]) == pytest.approx(0.0, abs=1e-9)
    brut = metriques(bt)["rendement_brut_total"]
    assert robustesse.cout_equilibre(bt, brut + 0.5)["etat"] == "jamais"      # cible inatteignable même à coût nul
    assert robustesse.cout_equilibre(bt, -0.99, borne=5.0)["etat"] == "au_dela"
    assert robustesse.cout_equilibre(bt, float("nan"))["etat"] == "indisponible"
    assert robustesse.turnover_annuel(bt) > 0


def test_lecture_cout_dit_jamais_quand_meme_gratuite_la_strategie_ne_gagne_pas():
    txt = " ".join(lecture.lecture_cout({"etat": "jamais"}, {"etat": "jamais"}, 7.0, 11.0, -0.05))
    assert "sans aucun coût" in txt and "aucun niveau de coût" in txt
    ok = " ".join(lecture.lecture_cout({"etat": "ok", "bps": 91.0}, {"etat": "ok", "bps": 40.0}, 7.0, 11.0, 0.8))
    assert "91 bps" in ok and "13,0 fois" in ok and "40 bps" in ok and "marge de sécurité" in ok


# ------------------------------------------------------------------------------------------ 3. exécutions
def test_comparer_executions_trois_variantes_et_base_identique_au_reglage_test():
    s = serie(1800)
    o = ouvertures(s)
    p = Params()
    tab = robustesse.comparer_executions(s, o, p)
    assert len(tab) == 6 and set(tab["Période"]) == {"Réglage", "Test"}
    e = evaluer_reglage_test(s, p)
    base = tab[tab["Exécution"].str.startswith("Clôture du jour")].set_index("Période")
    assert base.loc["Test", "Rendement net"] == pytest.approx(e["m_test"]["rendement_total"])
    assert base.loc["Réglage", "Sharpe"] == pytest.approx(e["m_reglage"]["sharpe"])
    deux = tab[tab["Exécution"].str.contains("2 barres")].set_index("Période")
    e2 = evaluer_reglage_test(s, Params(decalage=2))
    assert deux.loc["Test", "Rendement net"] == pytest.approx(e2["m_test"]["rendement_total"])
    sans = robustesse.comparer_executions(s, None, p)
    assert len(sans) == 4 and not sans["Exécution"].str.startswith("Ouverture").any()
    assert "ne sont pas en cache" in " ".join(lecture.lecture_executions(sans))
    assert "ouverture de la barre suivante donne" in " ".join(lecture.lecture_executions(tab))


def test_ecart_nuit_jour_donne_des_moyennes_coherentes():
    s = serie(600)
    o = ouvertures(s)
    bt = backtest(s, Params())
    nj = robustesse.ecart_nuit_jour(s, o, bt)
    assert nj["nuit_moyenne"] == pytest.approx(float((o / s.shift(1) - 1).dropna().mean()))
    assert nj["n_entrees"] == len(bt.trades) and math.isfinite(nj["jour_moyen"])


# ------------------------------------------------------------------------------------------ 4. par année
def test_par_annee_les_annees_se_composent_en_resultat_total():
    s = serie(1800)
    bt = backtest(s, Params())
    d = evaluer_reglage_test(s, Params())["dates"]
    tab = robustesse.par_annee(bt, d["debut_test"])
    assert float(np.prod(1 + tab["Stratégie"]) - 1) == pytest.approx(metriques(bt)["rendement_total"])
    assert float(np.prod(1 + tab["Achat-conservation"]) - 1) == pytest.approx(float(np.prod(1 + bt.df["ret_actif"]) - 1))
    assert int(tab["Transactions"].sum()) == len(bt.trades) and int(tab["Jours"].sum()) == len(bt.df)
    assert set(tab["Période"]) <= {"Réglage", "Test", "mixte"} and (tab["Période"] == "mixte").sum() <= 1
    assert (tab["Écart"] == tab["Stratégie"] - tab["Achat-conservation"]).all()
    assert robustesse.par_annee(backtest(s.iloc[:5], Params())).empty
    txt = " ".join(lecture.lecture_annees(tab))
    assert "années sur" in txt and "trois années ne permettent pas" in txt


# ------------------------------------------------------------------------------------------ 5. panorama
def test_panorama_bonferroni_et_reproductibilite():
    series = {f"A{i}": serie(1800, graine=i) for i in range(4)}
    series["VIDE"] = serie(30)                                        # trop courte : ignorée sans exception
    lib = {k: f"actif {k}" for k in series}
    tab, syn = robustesse.panorama(series, lib, Params(), n_tirages=200)
    assert list(tab["Actif"]) == ["A0", "A1", "A2", "A3"]
    assert syn["n_testes"] == 4 and syn["seuil_bonferroni"] == pytest.approx(0.05 / 4) and syn["attendu_hasard"] == pytest.approx(0.2)
    assert ((tab["Valeur p"] >= 1 / 201) & (tab["Valeur p"] <= 1)).all()
    assert syn["n_bonferroni"] <= syn["n_p_05"] <= syn["n_testes"]
    tab2, _ = robustesse.panorama(series, lib, Params(), n_tirages=200)
    pd.testing.assert_frame_equal(tab, tab2)
    txt = " ".join(lecture.lecture_panorama(syn))
    assert "Bonferroni" in txt and "corrélés" in txt and "20" not in txt.split("Sur ")[1][:6]
    assert robustesse.panorama({}, {}, Params()) [1] == {} and lecture.lecture_panorama({}) == []


# ------------------------------------------------------------------------------------------ 6. emprunt
def test_scenarios_emprunt_le_rendement_baisse_avec_le_taux():
    s = serie(1800)
    tab = robustesse.scenarios_emprunt(s, Params(), taux=[0.0, 2.0, 10.0])
    assert tab["Rendement net"].is_monotonic_decreasing and tab["dont short"].iloc[0] > 0
    assert tab["Coût d'emprunt payé (USD)"].iloc[0] == 0 and tab["Coût d'emprunt payé (USD)"].iloc[2] > tab["Coût d'emprunt payé (USD)"].iloc[1] > 0
    assert (tab["Transactions"] == tab["Transactions"].iloc[0]).all()               # les positions ne changent pas
    txt = " ".join(lecture.lecture_emprunt(tab))
    assert "jamais mesurés" in txt and "10,0 % par an" in txt
    assert lecture.lecture_emprunt(pd.DataFrame()) == []


def test_tableau_des_hypotheses_mentionne_execution_et_emprunt():
    lignes = {r["Paramètre"]: r for r in config.tableau_parametres(Params())}
    assert lignes["Prix d'exécution"]["Valeur"] == "clôture du jour du signal"
    assert lignes["Coût d'emprunt du short"]["Valeur"] == "non modélisé"
    ouv = {r["Paramètre"]: r for r in config.tableau_parametres(P_OUV)}
    assert ouv["Prix d'exécution"]["Valeur"] == "ouverture de la barre suivante"


# ------------------------------------------------------------------------------------------ page Robustesse
def test_page_robustesse_s_affiche_avec_ses_sept_onglets(cache_synthetique):
    at = appli("Robustesse", termine=True).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Sensibilité", "Coûts", "Exécution", "Sous-périodes", "Univers élargi", "Règles de signal", "Filtre de tendance", "Règles de sortie", "Coupure Réglage / Test"]
    libelles = " ".join(m.label for m in at.metric)
    for attendu in ("Cellules fiables", "Coût courant", "Rendement nul à", "Équilibre vs réf.", "Rotation annuelle"):
        assert attendu in libelles
    assert any("ne sont pas encore en cache" in i.value for i in at.info)            # prix d'ouverture absents
    assert "btn_ouv" in cles(at.button) and "btn_univ" in cles(at.button)             # un seul actif en cache : bouton de téléchargement


def test_page_robustesse_avec_ouvertures_en_cache_affiche_la_variante(cache_synthetique):
    prix, _ = data.lire_cache("SPY")
    data.collecter_ouvertures("SPY", fetch_fn=lambda t, d, f: (brut_yahoo(prix, 1.001), {}))
    at = appli("Robustesse", termine=True).run()
    assert not at.exception
    assert "btn_ouv" not in cles(at.button)
    textes = " ".join(m.value for m in at.markdown)
    assert "ouverture de la barre suivante donne" in textes


def test_changer_les_hypotheses_met_a_jour_la_page_robustesse(cache_synthetique):
    at = appli("Robustesse", termine=True).run()
    avant = [m.value for m in at.metric if m.label == "Coût courant"]
    at.sidebar.number_input(key="hyp_frais").set_value(20.0).run()
    apres = [m.value for m in at.metric if m.label == "Coût courant"]
    assert not at.exception and avant != apres and "22,0 bps" in apres[0]


def test_glossaire_et_limites_couvrent_la_phase_2():
    from meanrev import aide
    termes = {g[0] for g in aide.GLOSSAIRE}
    assert {"Carte de sensibilité", "Coût d'équilibre", "Exécution à l'ouverture", "Correction de Bonferroni"} <= termes
    assert any("Robustesse" in lim for lim in aide.LIMITES)


def test_l_onglet_regles_de_signal_affiche_trois_regles_et_une_lecture_prudente(cache_synthetique):
    at = appli("Robustesse", termine=True).run()
    assert not at.exception
    textes = " ".join(m.value for m in at.markdown)
    for libelle in ("Z-score (règle de base)", "Acheter la baisse", "Z robuste (médiane)"):
        assert libelle in textes
    assert "ne choisit rien" in textes


def test_glossaire_et_limites_couvrent_les_phases_7_a_9():
    from meanrev import aide
    termes = {g[0] for g in aide.GLOSSAIRE}
    assert {"Règle de signal", "Z robuste (médiane)", "Portefeuille équipondéré", "Coût dépendant de la volatilité"} <= termes
    assert any("Règles de signal et portefeuille" in lim for lim in aide.LIMITES)
    assert any("Coût dépendant de la volatilité" in lim for lim in aide.LIMITES)


def test_l_onglet_filtre_de_tendance_affiche_les_quatre_variantes_et_une_lecture_prudente(cache_synthetique):
    at = appli("Robustesse", termine=True).run()
    assert not at.exception
    textes = " ".join(m.value for m in at.markdown)
    assert any("entrées autorisées" in c.value for c in at.caption)
    assert "fixées d'avance" in textes


def test_glossaire_et_limites_couvrent_le_filtre_de_tendance():
    from meanrev import aide
    assert "Filtre de tendance" in {g[0] for g in aide.GLOSSAIRE}
    assert any("Filtre de tendance" in lim for lim in aide.LIMITES)


def test_l_onglet_regles_de_sortie_est_prudent_sur_les_garde_fous(cache_synthetique):
    at = appli("Robustesse", termine=True).run()
    assert not at.exception
    assert any("qu'un réglage de sortie" in c.value for c in at.caption)
    assert "fixées d'avance, non optimisées" in " ".join(m.value for m in at.markdown)


def test_glossaire_et_limites_couvrent_les_regles_de_sortie():
    from meanrev import aide
    assert "Règle de sortie" in {g[0] for g in aide.GLOSSAIRE}
    assert any("Règles de sortie" in lim for lim in aide.LIMITES)


def test_l_onglet_coupure_reglage_test_previent_que_les_tests_se_chevauchent(cache_synthetique):
    at = appli("Robustesse", termine=True).run()
    assert not at.exception
    assert any("date de coupure" in c.value for c in at.caption)
    assert "se chevauchent" in " ".join(m.value for m in at.markdown)


def test_glossaire_et_limites_couvrent_la_coupure():
    from meanrev import aide
    assert "Coupure Réglage / Test" in {g[0] for g in aide.GLOSSAIRE}
    assert any("Coupure Réglage / Test" in lim for lim in aide.LIMITES)


def test_glossaire_et_limites_couvrent_l_ordre_des_transactions():
    from meanrev import aide
    assert "Ordre des transactions" in {g[0] for g in aide.GLOSSAIRE}
    assert any("Ordre des transactions" in lim for lim in aide.LIMITES)


def test_glossaire_et_limites_couvrent_les_pires_jours():
    from meanrev import aide
    assert "Pires jours du marché" in {g[0] for g in aide.GLOSSAIRE}
    assert any("Pires jours du marché" in lim for lim in aide.LIMITES)


def test_la_page_drawdown_affiche_les_pires_jours_du_marche(cache_synthetique):
    at = appli("Drawdown", termine=True).run()
    assert not at.exception
    assert any(s.value == "Les pires jours du marché" for s in at.subheader)
