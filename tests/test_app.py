"""Test de l'interface avec AppTest : l'app démarre, affiche l'état du cache sans le présenter comme à jour."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from aides_nav import appli, etat_nav
from streamlit.testing.v1 import AppTest

from meanrev import aide, config, data

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def cache_synthetique(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")
    rng = np.random.default_rng(0)
    x = np.zeros(1200)
    for i in range(1, 1200):
        x[i] = x[i - 1] * 0.9 + rng.standard_normal()
    idx = pd.bdate_range("2018-01-01", periods=1200, name="Date")
    brut = pd.DataFrame({"Adj Close": 100 + x}, index=idx)
    data.mettre_a_jour("SPY", fetch_fn=lambda t, d, f: (brut, {"currency": "USD"}))
    return tmp_path


def test_app_sans_donnees(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "vide")
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert any("Aucune donnée locale" in i.value for i in at.info)


def test_app_depuis_le_cache_ne_pretend_pas_etre_a_jour(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert not at.success                                   # jamais « à jour » sans mise à jour réussie
    assert any("CACHE" in w.value for w in at.warning)
    assert any("Séparation chronologique" in i.value for i in at.info)


def test_pages_regimes_controles_aide_accessibles_par_lien_direct(cache_synthetique):
    for page in ("Régimes", "Contrôles", "Aide et sources"):
        at = appli(page).run()
        assert not at.exception, page
        assert etat_nav(at)[1] == page


def test_regimes_affiche_tableau_et_reagit_aux_curseurs(cache_synthetique):
    at = appli("Régimes").run()
    assert not at.exception
    assert any(df.value is not None and "Jours exposés" in df.value.columns for df in at.dataframe)
    at.slider(key="reg_st").set_value(10).run()
    assert not at.exception


def test_controles_non_executes_puis_executes_au_clic(cache_synthetique):
    at = appli("Contrôles").run()
    assert any("Non exécuté" in i.value for i in at.info)          # rien n'est présenté comme vérifié
    at.button(key="btn_ctrl").click().run()
    assert not at.exception
    msgs = [s.value for s in at.success]
    assert any("0 en échec" in m for m in msgs), msgs
    assert not at.error


def test_controles_signalent_des_resultats_obsoletes_apres_modification(cache_synthetique):
    at = appli("Contrôles").run()
    at.button(key="btn_ctrl").click().run()
    at.sidebar.slider(key="hyp_fenetre").set_value(30).run()       # fenêtre glissante (hypothèse) modifiée
    assert etat_nav(at)[1] == "Contrôles"                          # la page reste ouverte après le changement
    assert any("obsolètes" in w.value for w in at.warning)


def test_aide_contient_glossaire_limites_et_sources(cache_synthetique):
    at = appli("Aide et sources").run()
    assert not at.exception
    assert len(at.expander) >= 25                                   # un expander par terme du glossaire
    at.text_input(key="gloss_q").set_value("drawdown").run()
    assert not at.exception
    termes = {g[0] for g in aide.GLOSSAIRE}
    assert 1 <= len([e for e in at.expander if e.label in termes]) <= 3   # seuls les termes filtrés restent
