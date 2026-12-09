"""Interface de la phase 4 (explorer les résultats) : onglets d'analyse, zoom, scénarios A/B, quiz, lien partagé, vitesse."""
import pytest
from aides_nav import appli, cles, etat_nav

from meanrev import metrics, partage
from meanrev.config import Params


def textes(at) -> str:
    """Tout le texte markdown, légendes et alertes rendu par la page."""
    return " ".join(str(e.value) for coll in (at.markdown, at.caption, at.info, at.warning, at.error, at.success) for e in coll)


def groupe_boutons(at, cle):
    return next(b for b in at.get("button_group") if b.key == cle)


# ----------------------------------------------------------------------------- Capital et Drawdown
def test_capital_a_trois_onglets_et_les_graphiques_d_analyse(cache_synthetique):
    at = appli("Capital", termine=True).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Courbe", "Rendements mensuels", "Sharpe glissant"]
    assert len(at.get("plotly_chart")) == 3                                    # courbe, carte thermique, Sharpe glissant
    assert "mens_periode" in cles(at.get("button_group"))


@pytest.mark.parametrize("periode", ["Test", "Réglage", "Tout"])
def test_rendements_mensuels_pour_chaque_periode(cache_synthetique, periode):
    at = appli("Capital", termine=True).run()
    groupe_boutons(at, "mens_periode").set_value(periode).run()
    assert not at.exception


def test_drawdown_liste_les_pires_episodes(cache_synthetique):
    at = appli("Drawdown", termine=True).run()
    assert not at.exception
    assert at.dataframe                                                        # tableau des pires épisodes
    groupe_boutons(at, "dd_periode").set_value("Réglage").run()
    assert not at.exception and at.dataframe


# ----------------------------------------------------------------------------- Transactions : explorateur
def test_transactions_ont_trois_onglets_et_un_zoom_par_defaut(cache_synthetique):
    at = appli("Transactions", termine=True).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Graphique", "Distribution", "Données détaillées et zoom"]
    assert "Transaction " in textes(at) and "la plus récente" in textes(at)    # sans clic : la plus récente, et le texte le dit
    assert len(at.get("plotly_chart")) >= 3                                    # barres, histogramme, zoom


# ----------------------------------------------------------------------------- Scénarios A/B
def test_scenarios_identiques_le_disent_et_n_inventent_aucun_ecart(cache_synthetique):
    at = appli("Scénarios", termine=True).run()
    assert not at.exception and etat_nav(at) == ("Analyse", "Scénarios")
    assert "mêmes hypothèses" in textes(at)
    assert at.dataframe and len(at.get("plotly_chart")) == 1
    assert not any("↑" in str(d.delta) or "↓" in str(d.delta) for d in at.metric if d.delta)    # aucune flèche verte sur un écart nul


def test_scenarios_changer_la_fenetre_de_b_affiche_l_ecart(cache_synthetique):
    at = appli("Scénarios", termine=True).run()
    at.slider(key="scb_fenetre").set_value(40).run()
    assert not at.exception
    texte = textes(at)
    assert "Fenêtre glissante" in texte and "→" in texte                       # la différence est nommée
    assert "mêmes hypothèses" not in texte


def test_scenarios_b_incoherent_affiche_une_erreur_et_pas_une_exception(cache_synthetique):
    at = appli("Scénarios", termine=True).run()
    at.slider(key="scb_sortie").set_value(2.0).run()                           # sortie ≥ entrée (2,0)
    assert not at.exception
    assert any("incohérentes" in e.value for e in at.error)


def test_scenarios_copier_a_dans_b(cache_synthetique):
    at = appli("Scénarios", termine=True, hyp_fenetre="35").run()
    assert at.session_state["scb_fenetre"] == Params().fenetre
    at.button(key="btn_copie_ab").click().run()
    assert at.session_state["scb_fenetre"] == 35 and not at.exception
    assert "mêmes hypothèses" in textes(at)


# ----------------------------------------------------------------------------- Aide : quiz
def test_quiz_parcours_je_savais_puis_a_revoir(cache_synthetique):
    at = appli("Aide et sources", termine=True).run()
    assert not at.exception and "quiz_show" in cles(at.button)
    assert "quiz_ok" not in cles(at.button)                                    # la réponse n'est pas montrée d'emblée
    at.button(key="quiz_show").click().run()
    assert "quiz_ok" in cles(at.button) and "quiz_ko" in cles(at.button)
    at.button(key="quiz_ok").click().run()
    assert at.session_state["quiz_pos"] == 1 and list(at.session_state["quiz_suivi"].values()) == [True]
    at.button(key="quiz_show").click().run()
    at.button(key="quiz_ko").click().run()
    assert sorted(at.session_state["quiz_suivi"].values()) == [False, True]
    assert not at.exception


def test_quiz_passer_ne_compte_rien(cache_synthetique):
    at = appli("Aide et sources", termine=True).run()
    at.button(key="quiz_skip").click().run()
    assert at.session_state["quiz_pos"] == 1 and at.session_state["quiz_suivi"] == {}


def test_quiz_changer_de_theme_recommence(cache_synthetique):
    at = appli("Aide et sources", termine=True).run()
    at.button(key="quiz_skip").click().run()
    theme = at.selectbox(key="quiz_theme")
    theme.select(theme.options[1]).run()
    assert at.session_state["quiz_pos"] == 0 and not at.exception


# ----------------------------------------------------------------------------- partage : aller-retour d'un lien
def test_un_lien_de_scenario_restaure_les_hypotheses(cache_synthetique):
    p = Params(fenetre=35, seuil_entree=2.5, stop_perte_pct=0.05, mode="long_short", decalage=2, frais_bps=9.0)
    q = partage.parametres_url(p, groupe="Résultat", page="Capital")
    at = appli(termine=True, **q).run()
    assert not at.exception
    assert etat_nav(at) == ("Résultat", "Capital")
    assert at.sidebar.slider(key="hyp_fenetre").value == 35
    assert at.sidebar.slider(key="hyp_entree").value == 2.5
    assert at.sidebar.slider(key="hyp_stop_perte").value == 5
    assert at.sidebar.number_input(key="hyp_frais").value == 9.0
    assert at.session_state["hyp_mode"] == "long_short"                         # l'URL porte le libellé, le widget garde la valeur brute
    assert at.session_state["hyp_decalage"] == 2


def test_un_lien_avec_valeur_hors_bornes_retombe_sur_le_defaut(cache_synthetique):
    at = appli(termine=True, hyp_fenetre="9999", hyp_mode="n'importe quoi").run()
    assert not at.exception
    assert at.sidebar.slider(key="hyp_fenetre").value == Params().fenetre


def test_le_panneau_de_partage_et_les_exports_sont_presents(cache_synthetique):
    at = appli("Prix", termine=True, hyp_fenetre="35").run()
    assert not at.exception
    assert any("hyp_fenetre=35" in str(c.value) for c in at.sidebar.get("code"))    # le lien reprend l'hypothèse modifiée


# ----------------------------------------------------------------------------- vitesse : le cache des backtests
def test_changer_de_page_ne_recalcule_pas_les_backtests(cache_synthetique, monkeypatch):
    appels = []
    reel = metrics.evaluer_reglage_test
    monkeypatch.setattr(metrics, "evaluer_reglage_test", lambda *a, **k: (appels.append(1), reel(*a, **k))[1])
    at = appli("Prix", termine=True, hyp_fenetre="47").run()                    # valeur unique : jamais mise en cache par un autre test
    assert not at.exception
    n = len(appels)
    assert n >= 1                                                              # premier calcul
    for page in ("Capital", "Drawdown", "Transactions"):
        groupe_boutons(at, "nav_groupe").set_value("Résultat").run()
        groupe_boutons(at, "nav_page").set_value(page).run()
        assert not at.exception
    assert len(appels) == n                                                    # aucun recalcul au changement de page
    at.sidebar.slider(key="hyp_fenetre").set_value(48).run()
    assert len(appels) > n                                                     # une nouvelle hypothèse recalcule bien


def test_l_actif_du_lien_est_restaure_et_un_actif_inconnu_retombe_sur_spy(cache_synthetique):
    assert appli(termine=True, ticker="TLT").run().sidebar.selectbox(key="ticker").value == "TLT"
    at = appli(termine=True, ticker="ZZZ").run()
    assert at.sidebar.selectbox(key="ticker").value == "SPY" and not at.exception
