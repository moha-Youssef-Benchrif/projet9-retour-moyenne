"""Tests de l'introduction guidée (première session) : logique pure puis parcours dans l'interface."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from aides_nav import appli, etat_nav
from streamlit.testing.v1 import AppTest

from meanrev import config, data, fmt, onboarding
from meanrev.config import Params

APP = str(Path(__file__).resolve().parent.parent / "app.py")


# ----------------------------------------------------------------------------- logique pure
def test_progression_et_libelles():
    assert onboarding.progression(0) == (0, 4)
    assert onboarding.progression(3) == (3, 4)
    assert onboarding.progression(onboarding.FIN) == (4, 4)       # la fin vaut 100 %
    assert onboarding.libelle(0) == "Introduction"
    assert onboarding.libelle(1) == "Étape 1 sur 4 : Choisir un actif"
    assert onboarding.libelle(4) == "Étape 4 sur 4 : Essayer un réglage"
    assert onboarding.libelle(onboarding.FIN) == "Terminé"


def test_phrase_resultat_calculee_a_partir_des_metriques():
    p = onboarding.phrase_resultat("SPY", {"rendement_total": 0.841, "max_drawdown": -0.105},
                                   {"rendement_total": 1.847, "max_drawdown": -0.245})
    assert "SPY" in p and fmt.pct(0.841) in p and fmt.pct(1.847) in p
    assert fmt.pct(-0.105) in p and fmt.pct(-0.245) in p
    assert "n/d" in onboarding.phrase_resultat("SPY", {}, {})      # métrique inconnue : jamais un faux chiffre


@pytest.mark.parametrize("n, attendu", [(0, "Aucune transaction"), (1, "1 transaction sur"), (12, "12 transactions"),
                                        (36, "échantillon modeste")])
def test_phrase_prudence(n, attendu):
    assert attendu in onboarding.phrase_prudence(n)


def test_phrase_prudence_trop_peu_pour_conclure_sous_30():
    assert "trop peu pour conclure" in onboarding.phrase_prudence(12)
    assert "trop peu pour conclure" not in onboarding.phrase_prudence(36)


def test_phrase_effet_frais():
    assert "(il baisse)" in onboarding.phrase_effet_frais(0.841, 0.583)
    assert "(il monte)" in onboarding.phrase_effet_frais(0.1, 0.2)
    assert "multipliés par 4" in onboarding.phrase_effet_frais(None, 0.5)   # sans référence : pas de comparaison inventée


def test_l_accueil_rappelle_que_ce_n_est_pas_un_conseil():
    assert "pas un conseil en investissement" in onboarding.TEXTE_ACCUEIL


# ----------------------------------------------------------------------------- parcours dans l'interface
@pytest.fixture
def cache_synthetique(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")
    rng = np.random.default_rng(0)
    x = np.zeros(1200)
    for i in range(1, 1200):
        x[i] = x[i - 1] * 0.9 + rng.standard_normal()
    brut = pd.DataFrame({"Adj Close": 100 + x}, index=pd.bdate_range("2018-01-01", periods=1200, name="Date"))
    data.mettre_a_jour("SPY", fetch_fn=lambda t, d, f: (brut, {"currency": "USD"}))


def _cle(at, cle):
    return [b for b in at.button if b.key == cle]


def test_parcours_complet(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=90).run()
    assert not at.exception
    assert at.progress[0].text == "Introduction" and at.progress[0].value == 0
    assert "Projet éducatif" in " ".join(m.value for m in at.markdown)          # le cadrage est affiché d'emblée

    at.button(key="onb_next_0").click().run()
    assert at.progress[0].text.startswith("Étape 1 sur 4") and at.progress[0].value == 25

    at.button(key="onb_next_1").click().run()
    assert at.progress[0].text.startswith("Étape 2 sur 4")
    assert any("1 200 barres" in m.value.replace(fmt.ESPACE, " ") for m in at.markdown)   # valeur démontrée : données réelles
    assert not at.button(key="onb_next_2").disabled

    at.button(key="onb_next_2").click().run()
    assert at.progress[0].text.startswith("Étape 3 sur 4")
    assert {"Rendement net (Test)", "Perte maximale (Test)", "Transactions (Test)"} <= {m.label for m in at.metric}
    assert any("hors échantillon" in m.value for m in at.markdown)

    at.button(key="onb_next_3").click().run()
    assert at.progress[0].text.startswith("Étape 4 sur 4")
    base = at.sidebar.number_input(key="hyp_frais").value
    assert base == Params().frais_bps

    at.button(key="onb_frais").click().run()
    assert at.sidebar.number_input(key="hyp_frais").value == Params().frais_bps * 4
    assert any("avec des frais ×4" in m.value for m in at.markdown)             # l'effet est montré, pas seulement décrit

    at.button(key="onb_reset").click().run()
    assert at.sidebar.number_input(key="hyp_frais").value == Params().frais_bps  # réversible en un clic

    at.button(key="onb_next_4").click().run()
    assert at.progress[0].text == "Terminé" and at.progress[0].value == 100
    at.button(key="onb_done").click().run()
    assert at.session_state["onb_termine"] is True
    assert not at.exception
    assert not _cle(at, "onb_done") and not _cle(at, "onb_next_0")             # le bandeau a disparu


def test_passer_l_introduction_a_chaque_etape(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=90).run()
    at.button(key="onb_skip_0").click().run()
    assert at.session_state["onb_termine"] is True and not at.exception
    assert etat_nav(at) == ("Signal", "Prix")                                   # l'application complète reste accessible

    at2 = AppTest.from_file(APP, default_timeout=90).run()
    at2.button(key="onb_next_0").click().run()
    at2.button(key="onb_skip_1").click().run()
    assert at2.session_state["onb_termine"] is True


def test_rejouer_depuis_l_aide(cache_synthetique):
    at = appli("Aide et sources", termine=True).run()
    assert "onb_next_0" not in [b.key for b in at.button]                       # introduction terminée : bandeau absent
    at.button(key="btn_onb_replay").click().run()
    assert at.session_state["onb_termine"] is False
    assert at.progress[0].text == "Introduction"


def test_etape_3_mene_au_detail_du_capital(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=90).run()
    at.button(key="onb_next_0").click().run()
    at.button(key="onb_next_1").click().run()
    at.button(key="onb_next_2").click().run()
    assert at.progress[0].text.startswith("Étape 3 sur 4")
    at.button(key="onb_voir_capital").click().run()
    assert etat_nav(at) == ("Résultat", "Capital")
    assert not at.exception
    assert at.progress[0].text.startswith("Étape 3 sur 4")                      # l'introduction reste disponible


def test_fin_propose_des_boutons_vers_les_pages_utiles(cache_synthetique):
    for cle, page in (("onb_go_regimes", "Régimes"), ("onb_go_controles", "Contrôles"), ("onb_go_aide", "Aide et sources")):
        at = AppTest.from_file(APP, default_timeout=90)
        at.session_state["onb_etape"] = onboarding.FIN
        at.run()
        at.button(key=cle).click().run()
        assert etat_nav(at)[1] == page
        assert at.session_state["onb_termine"] is True                          # on ouvre la page et on quitte l'introduction
        assert not at.exception


def test_sans_donnees_pas_de_faux_resultat(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "vide")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception and at.progress[0].text == "Introduction"
    at.button(key="onb_next_0").click().run()
    at.button(key="onb_next_1").click().run()
    assert at.progress[0].text.startswith("Étape 2 sur 4")
    assert at.button(key="onb_next_2").disabled                                 # on ne peut pas continuer sans données
    assert any("Aucune donnée locale" in m.value for m in at.markdown)
    assert _cle(at, "onb_maj")                                                  # mais on peut les télécharger
    assert not at.metric                                                        # aucun résultat affiché


def test_etape_avancee_sans_donnees_revient_a_l_etape_donnees(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "vide")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["onb_etape"] = 3
    at.run()
    assert not at.exception
    assert at.progress[0].text.startswith("Étape 2 sur 4")
    assert not at.metric


def test_introduction_deja_terminee_n_apparait_pas(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["onb_termine"] = True
    at.run()
    assert not at.exception
    assert not at.progress
    assert not _cle(at, "onb_next_0")
