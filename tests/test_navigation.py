"""Tests de la navigation à deux niveaux : logique pure, puis comportement dans l'interface."""
import pytest
from aides_nav import appli, cles, etat_nav

from meanrev import aide, navigation

CINQ_GROUPES = ["Signal", "Résultat", "Analyse", "Données", "Contrôle et aide"]


# ----------------------------------------------------------------------------- logique pure
def test_dix_sept_pages_uniques_dans_cinq_groupes():
    assert navigation.noms_groupes() == CINQ_GROUPES
    pages = navigation.toutes_les_pages()
    assert len(pages) == 17 and len(set(pages)) == 17
    assert all(navigation.pages_du_groupe(g) for g in CINQ_GROUPES)         # aucun groupe vide


def test_chaque_page_a_un_groupe_et_une_description():
    for page in navigation.toutes_les_pages():
        assert navigation.groupe_de(page) in CINQ_GROUPES
        assert len(navigation.description(page)) > 20                        # une vraie phrase, pas un mot
    assert navigation.groupe_de("Inconnue") is None and navigation.description("Inconnue") == ""
    assert navigation.pages_du_groupe("Inconnu") == []


@pytest.mark.parametrize("groupe, page, attendu", [
    ("Analyse", "Régimes", ("Analyse", "Régimes")),                         # cohérent : inchangé
    ("Analyse", "Zzz", ("Analyse", "Régimes")),                             # page inconnue : première page du groupe
    ("Inconnu", "Zzz", ("Signal", "Prix")),                                 # tout est inconnu : défaut
    (None, None, ("Signal", "Prix")),
    (None, "Capital", ("Résultat", "Capital")),                             # page seule : son groupe l'emporte
    ("Signal", "Capital", ("Résultat", "Capital")),                         # groupe faux : le groupe de la page l'emporte
    (3, 4.5, ("Signal", "Prix")),                                           # types inattendus : jamais d'exception
])
def test_valider(groupe, page, attendu):
    assert navigation.valider(groupe, page) == attendu


def test_voisins_forment_une_chaine_continue_sans_trou():
    pages = navigation.toutes_les_pages()
    assert navigation.voisins(pages[0])[0] is None                           # rien avant la première page
    assert navigation.voisins(pages[-1])[1] is None                          # rien après la dernière
    for p, suivante in zip(pages, pages[1:], strict=False):
        assert navigation.voisins(p)[1] == suivante
        assert navigation.voisins(suivante)[0] == p
    assert navigation.voisins("Inconnue") == (None, None)


def test_fil_d_ariane():
    assert navigation.fil_d_ariane("Régimes") == "Analyse › Régimes"
    assert navigation.fil_d_ariane("Inconnue") == "Inconnue"
    for page in navigation.toutes_les_pages():                               # jamais « X › X » : groupe et page se distinguent
        assert navigation.groupe_de(page) != page


def test_le_guide_est_derive_de_la_navigation():
    texte = " ".join(f"{a} {b}" for a, b in aide.GUIDE)
    for page in navigation.toutes_les_pages():
        assert page in texte
    assert aide.GUIDE[0][0] == "Barre latérale"


# ----------------------------------------------------------------------------- interface
def test_page_par_defaut_est_signal_prix(cache_synthetique):
    at = appli(termine=True).run()
    assert not at.exception
    assert etat_nav(at) == ("Signal", "Prix")
    assert any("Signal › Prix" in c.value for c in at.caption)                 # fil d'Ariane affiché
    assert at.get("plotly_chart")                                              # le graphique des prix est rendu


def test_lien_direct_ouvre_la_bonne_page(cache_synthetique):
    at = appli("Régimes", termine=True).run()
    assert etat_nav(at) == ("Analyse", "Régimes")
    assert "reg_vol" in cles(at.slider)                                        # contenu propre à la page Régimes


def test_une_page_masquee_n_execute_pas_son_contenu(cache_synthetique):
    at = appli("Prix", termine=True).run()
    for cle in ("reg_vol", "reg_ft", "reg_st"):                                # curseurs de la page Régimes
        assert cle not in cles(at.slider)
    assert "btn_ctrl" not in cles(at.button)                                   # bouton de la page Contrôles
    assert "gloss_q" not in cles(at.text_input)                                # filtre de la page Aide
    assert not at.dataframe                                                    # aucun tableau des pages masquées


@pytest.mark.parametrize("query, attendu", [
    ({"nav_groupe": "Analyse", "nav_page": "Zzz"}, ("Analyse", "Régimes")),     # page invalide : première page du groupe
    ({"nav_groupe": "Inconnu", "nav_page": "Régimes"}, ("Signal", "Prix")),    # groupe invalide : défaut
    ({"nav_groupe": "Signal", "nav_page": "Régimes"}, ("Signal", "Prix")),     # incohérent : repli sûr
    ({"nav_page": "Régimes"}, ("Signal", "Prix")),                             # page seule : repli sûr (2 paramètres requis)
])
def test_url_invalide_ne_plante_pas_et_retombe_sur_une_page_valide(cache_synthetique, query, attendu):
    at = appli(termine=True, **query).run()
    assert not at.exception
    assert etat_nav(at) == attendu
    assert etat_nav(at)[1] in navigation.pages_du_groupe(etat_nav(at)[0])      # toujours cohérent


def test_changer_de_groupe_ouvre_sa_premiere_page(cache_synthetique):
    at = appli(termine=True).run()
    groupe = next(b for b in at.get("button_group") if b.key == "nav_groupe")
    groupe.set_value("Résultat").run()
    assert not at.exception
    assert etat_nav(at) == ("Résultat", "Capital")
    assert "reg_vol" not in cles(at.slider)


def test_changer_de_page_dans_un_groupe(cache_synthetique):
    at = appli("Capital", termine=True).run()
    page = next(b for b in at.get("button_group") if b.key == "nav_page")
    assert page.options == navigation.pages_du_groupe("Résultat")               # seules les pages du groupe sont proposées
    page.set_value("Drawdown").run()
    assert etat_nav(at) == ("Résultat", "Drawdown") and not at.exception


def test_suivant_et_precedent(cache_synthetique):
    at = appli("Prix", termine=True).run()
    assert "nav_prec" not in cles(at.button)                                    # rien avant la première page
    at.button(key="nav_suiv").click().run()
    assert etat_nav(at) == ("Signal", "Z-score")
    at.button(key="nav_prec").click().run()
    assert etat_nav(at) == ("Signal", "Prix")


def test_suivant_traverse_les_frontieres_de_groupe(cache_synthetique):
    at = appli("Positions", termine=True).run()                                 # dernière page du groupe Signal
    at.button(key="nav_suiv").click().run()
    assert etat_nav(at) == ("Résultat", "Capital")
    at.button(key="nav_prec").click().run()
    assert etat_nav(at) == ("Signal", "Positions")


def test_derniere_page_sans_bouton_suivant(cache_synthetique):
    at = appli("Aide et sources", termine=True).run()
    assert "nav_suiv" not in cles(at.button)
    assert "nav_prec" in cles(at.button)


def test_les_dix_sept_pages_s_affichent_sans_erreur(cache_synthetique):
    for page in navigation.toutes_les_pages():
        at = appli(page, termine=True).run()
        assert not at.exception, page
        assert etat_nav(at)[1] == page


def test_la_navigation_survit_a_un_changement_d_hypothese(cache_synthetique):
    at = appli("Z-score", termine=True).run()
    at.sidebar.slider(key="hyp_fenetre").set_value(40).run()
    assert etat_nav(at) == ("Signal", "Z-score") and not at.exception


def test_sans_donnees_pas_de_navigation_ni_de_resultat(tmp_path, monkeypatch):
    from meanrev import config
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "vide")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")
    at = appli(termine=True).run()
    assert not at.exception
    assert "nav_groupe" not in cles(at.get("button_group"))                     # rien à parcourir sans données
