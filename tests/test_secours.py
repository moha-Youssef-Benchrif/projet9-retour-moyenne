"""Source de secours (Stooq) : n'intervient que sans cache Yahoo, ne se mélange jamais à la série ajustée, laisse une trace. Réseau simulé."""
import io

import numpy as np
import pandas as pd
import pytest
from aides_nav import appli

from meanrev import config, data

CSV_STOOQ = "Date,Open,High,Low,Close,Volume\n" + "\n".join(
    f"{d.date()},{100 + i},{101 + i},{99 + i},{100.5 + i},1000" for i, d in enumerate(pd.bdate_range("2024-01-02", periods=30))) + "\n"
PAGE_VERIFICATION = "<!DOCTYPE html><html><body><noscript>This site requires JavaScript to verify your browser.</noscript></body></html>"


class Reponse(io.BytesIO):
    """Réponse HTTP minimale : un tampon utilisable avec `with`."""


def ouvrir_csv(texte):
    return lambda requete, timeout=None: Reponse(texte.encode("utf-8"))


def brut_yahoo(n=30):
    idx = pd.date_range("2024-01-02", periods=n, freq="B", tz="America/New_York")
    return pd.DataFrame({"Adj Close": np.linspace(100, 110, n), "Close": np.linspace(101, 111, n)}, index=idx)


def yahoo_ok(t, d, f):
    return brut_yahoo(), {"currency": "USD"}


def yahoo_ko(t, d, f):
    raise ConnectionError("réseau coupé")


def stooq_ok(t, d, f):
    return data.telecharger_stooq(t, d, f, ouvrir=ouvrir_csv(CSV_STOOQ))


@pytest.fixture(autouse=True)
def tmp_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")


# ----------------------------------------------------------------------------- téléchargement Stooq
def test_stooq_lit_le_csv_et_n_invente_aucune_metadonnee():
    df, meta = data.telecharger_stooq("SPY", "2024-01-01", ouvrir=ouvrir_csv(CSV_STOOQ))
    assert list(df.columns)[:5] == ["Open", "High", "Low", "Close", "Volume"] and len(df) == 30
    assert meta == {}                                                          # ni devise ni heure de cotation déduites


def test_stooq_adresse_et_identifiant_generiques():
    vues = []

    def ouvrir(requete, timeout=None):
        vues.append(requete)
        return Reponse(CSV_STOOQ.encode())
    data.telecharger_stooq("QQQ", "2005-01-01", "2024-02-01", ouvrir=ouvrir)
    url = vues[0].full_url
    assert "s=qqq.us" in url and "d1=20050101" in url and "d2=20240201" in url
    assert vues[0].get_header("User-agent") == "meanrev-educatif/1.0"          # aucune donnée personnelle dans l'en-tête


def test_stooq_page_de_verification_n_est_pas_contournee():
    with pytest.raises(ValueError, match="CSV"):
        data.telecharger_stooq("SPY", "2024-01-01", ouvrir=ouvrir_csv(PAGE_VERIFICATION))


# ----------------------------------------------------------------------------- logique de repli
def test_yahoo_en_echec_sans_cache_bascule_sur_le_secours_et_le_dit():
    r = data.mettre_a_jour("SPY", fetch_fn=yahoo_ko, secours_fn=stooq_ok)
    assert r.statut == data.SECOURS and r.source == data.SOURCE_STOOQ
    assert r.prix.name == config.SERIE_PRIX and len(r.prix) == 30
    assert r.meta["devise"] is None and "NON ajusté" in r.meta["ajustement"]
    assert "ConnectionError" in r.erreur                                        # l'échec de Yahoo reste visible
    trace = data.lire_trace().iloc[-1]
    assert trace["statut"] == data.SECOURS and "Yahoo" in trace["erreur"]
    s, meta = data.lire_cache("SPY")                                           # relu plus tard, la source reste identifiable
    assert data.source_de(meta) == data.SOURCE_STOOQ and len(s) == 30


def test_un_cache_yahoo_coherent_n_est_jamais_remplace_par_le_secours():
    data.mettre_a_jour("SPY", fetch_fn=yahoo_ok, secours_fn=None)
    appels = []
    r = data.mettre_a_jour("SPY", fetch_fn=yahoo_ko, secours_fn=lambda *a: appels.append(1))
    assert appels == []                                                         # le secours n'est même pas tenté
    assert r.statut == data.CACHE and r.source == data.SOURCE_YAHOO
    assert data.source_de(data.lire_cache("SPY")[1]) == data.SOURCE_YAHOO


def test_secours_en_echec_garde_les_deux_erreurs_et_le_statut_aucune():
    def stooq_ko(t, d, f):
        return data.telecharger_stooq(t, d, f, ouvrir=ouvrir_csv(PAGE_VERIFICATION))
    r = data.mettre_a_jour("SPY", fetch_fn=yahoo_ko, secours_fn=stooq_ko)
    assert r.statut == data.AUCUNE and r.prix is None
    assert "Yahoo" in r.erreur and "Stooq" in r.erreur
    assert "Stooq" in r.erreur_clair and "Yahoo" in r.erreur_clair
    assert data.lire_trace().iloc[-1]["statut"] == data.AUCUNE


def test_un_telechargement_yahoo_reussi_remplace_le_cache_de_secours():
    data.mettre_a_jour("SPY", fetch_fn=yahoo_ko, secours_fn=stooq_ok)
    r = data.mettre_a_jour("SPY", fetch_fn=yahoo_ok, secours_fn=stooq_ok)
    assert r.statut == data.A_JOUR and r.source == data.SOURCE_YAHOO
    assert data.source_de(data.lire_cache("SPY")[1]) == data.SOURCE_YAHOO


def test_ancien_cache_de_secours_et_deux_echecs_reste_lisible_en_cache():
    data.mettre_a_jour("SPY", fetch_fn=yahoo_ko, secours_fn=stooq_ok)

    def stooq_ko(t, d, f):
        raise ConnectionError("Stooq coupé")
    r = data.mettre_a_jour("SPY", fetch_fn=yahoo_ko, secours_fn=stooq_ko)
    assert r.statut == data.CACHE and r.source == data.SOURCE_STOOQ and "Stooq" in r.erreur


def test_secours_automatique_jamais_utilise_avec_un_telechargement_injecte(monkeypatch):
    def interdit(*a, **k):
        raise AssertionError("aucun accès réseau attendu dans les tests")
    monkeypatch.setattr(data, "telecharger_stooq", interdit)
    r = data.mettre_a_jour("SPY", fetch_fn=yahoo_ko)                            # secours_fn="auto" : ignoré car fetch_fn est injecté
    assert r.statut == data.AUCUNE


def test_les_caches_anterieurs_sans_champ_source_sont_consideres_yahoo():
    assert data.source_de({}) == data.SOURCE_YAHOO and data.source_de({"source": None}) == data.SOURCE_YAHOO


# ----------------------------------------------------------------------------- interface
def test_l_interface_avertit_quand_les_donnees_viennent_du_secours(cache_synthetique):
    s, meta = data.lire_cache("SPY")
    data._ecrire_cache("SPY", s, {**meta, "source": data.SOURCE_STOOQ, "devise": None})
    at = appli("Prix", termine=True).run()
    assert not at.exception
    assert any("SECOURS" in w.value and "dividendes" in w.value for w in at.warning)
    assert not at.success                                                       # jamais présenté comme « à jour »


# ----------------------------------------------------------------------------- suite pytest absente (image d'exécution)
def test_le_bouton_pytest_est_remplace_par_une_explication_sans_la_suite(cache_synthetique, monkeypatch):
    from meanrev import controles
    monkeypatch.setattr(controles, "suite_disponible", lambda: False)
    at = appli("Contrôles", termine=True).run()
    assert not at.exception
    assert "btn_pytest" not in [b.key for b in at.button]
    assert any("n'est pas installée" in i.value for i in at.info)


def test_la_suite_est_disponible_dans_le_depot():
    from meanrev import controles
    assert controles.suite_disponible()
