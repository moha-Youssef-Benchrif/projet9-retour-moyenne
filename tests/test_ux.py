"""Tests des corrections issues de l'audit UX : formats français, messages d'erreur lisibles, réinitialisation."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from meanrev import config, data, fmt
from meanrev.config import Params

APP = str(Path(__file__).resolve().parent.parent / "app.py")
E = fmt.ESPACE


# ----------------------------------------------------------------------------- formats
def test_formats_francais():
    assert fmt.entier(5513) == f"5{E}513"
    assert fmt.nombre(1234.5) == f"1{E}234,50"
    assert fmt.nombre(0.8646, 2) == "0,86"
    assert fmt.pct(0.725) == f"72,5{E}%"
    assert fmt.pct(-0.0732, 1) == f"-7,3{E}%"


def test_valeurs_inconnues_donnent_nd():
    for f in (fmt.entier, fmt.nombre, fmt.pct):
        assert f(None) == "n/d" and f(float("nan")) == "n/d"
    assert fmt.pct(np.float64("nan")) == "n/d"


def test_resume_nettoyage_en_phrase():
    p = fmt.resume_nettoyage({"lignes_brutes": 5513, "doublons": 0, "invalides": 0, "sauts_extremes": 0, "lignes_nettes": 5513})
    assert "{" not in p and "lignes_brutes" not in p
    assert f"5{E}513 lignes reçues" in p and "0 doublon supprimé" in p and f"5{E}513 lignes retenues" in p
    p2 = fmt.resume_nettoyage({"lignes_brutes": 10, "doublons": 2, "invalides": 1, "sauts_extremes": 1, "lignes_nettes": 7})
    assert "2 doublons supprimés" in p2 and "1 valeur invalide retirée" in p2


# ----------------------------------------------------------------------------- erreurs lisibles
@pytest.mark.parametrize("exc, attendu", [
    (ConnectionError("boom"), "Connexion à Yahoo Finance impossible"),
    (TimeoutError("lent"), "Connexion à Yahoo Finance impossible"),
    (ValueError("Yahoo Finance a renvoyé 0 ligne exploitable"), "aucune donnée exploitable"),
    (ValueError("Devise inattendue : EUR (attendu USD)"), "devise différente de l'USD"),
    (KeyError("x"), "raison inattendue"),
])
def test_expliquer_erreur(exc, attendu):
    msg = data.expliquer_erreur(exc)
    assert attendu in msg
    assert type(exc).__name__ not in msg   # pas de nom d'exception technique dans le message affiché


def test_mettre_a_jour_conserve_le_detail_brut_et_ajoute_un_message_clair(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")

    def ko(t, d, f):
        raise ConnectionError("réseau coupé")

    r = data.mettre_a_jour("SPY", fetch_fn=ko)
    assert "ConnectionError" in r.erreur and "réseau coupé" in r.erreur      # le journal garde le détail brut
    assert r.erreur_clair and "ConnectionError" not in r.erreur_clair       # l'interface affiche une phrase


def test_messages_de_validation_lisibles():
    for p, morceau in [(Params(stop_z=1.0), "Le stop sur |z|"), (Params(seuil_sortie=2.5), "seuil d'entrée"),
                       (Params(frais_bps=-1), "ne peuvent pas être négatifs"), (Params(fenetre=1), "au moins 2 jours")]:
        with pytest.raises(AssertionError, match=morceau):
            p.valider()


# ----------------------------------------------------------------------------- interface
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


def test_bouton_de_reinitialisation_retablit_les_valeurs_par_defaut(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.slider(key="hyp_fenetre").set_value(35).run()
    at.sidebar.slider(key="hyp_entree").set_value(3.0).run()
    assert at.sidebar.slider(key="hyp_fenetre").value == 35
    at.sidebar.button(key="btn_reset").click().run()
    assert not at.exception
    assert at.sidebar.slider(key="hyp_fenetre").value == Params().fenetre
    assert at.sidebar.slider(key="hyp_entree").value == Params().seuil_entree


def test_hypothese_incoherente_message_clair_et_arret(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.slider(key="hyp_stop_z").set_value(1.0).run()   # stop inférieur au seuil d'entrée (2,0)
    assert not at.exception
    msgs = [e.value for e in at.error]
    assert any("Le stop sur |z| doit dépasser" in m and "rétablissez" in m for m in msgs), msgs
    assert "nav_groupe" not in [b.key for b in at.get("button_group")]   # le calcul est arrêté : pas de navigation


def test_banniere_erreur_claire_detail_technique_et_reessayer(cache_synthetique):
    s, meta = data.lire_cache("SPY")
    res = data.Resultat("SPY", data.CACHE, s, "ConnectionError: boom", meta,
                        erreur_clair=data.expliquer_erreur(ConnectionError("boom")))
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["resultats"] = {"SPY": res}
    at.run()
    assert not at.exception
    avert = [w.value for w in at.warning]
    assert any("CACHE" in w and "Connexion à Yahoo Finance impossible" in w for w in avert), avert
    assert not any("ConnectionError" in w for w in avert)            # le jargon n'est pas dans le bandeau
    assert any("ConnectionError: boom" in c.value for c in at.code)  # mais le détail reste disponible
    assert at.button(key="btn_retry")                                # et on peut réessayer


def test_lecture_simple_du_cache_n_affiche_pas_d_erreur(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert any("aucune mise à jour n'a été demandée" in w.value for w in at.warning)
    assert not at.error
    assert "btn_retry" not in [b.key for b in at.button]      # rien à réessayer : aucune tentative n'a échoué


def test_horodatages_et_nombre_de_barres_au_format_francais(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=60).run()
    valeurs = {m.label: m.value for m in at.metric}
    assert valeurs["Nombre de barres"] == fmt.entier(1200)
    assert "," not in valeurs["Nombre de barres"]
