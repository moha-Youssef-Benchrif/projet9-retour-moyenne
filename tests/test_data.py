"""Tests de la collecte, du nettoyage, du cache et de la traçabilité (étape 2). Réseau simulé."""
import numpy as np
import pandas as pd
import pytest

from meanrev import config, data


@pytest.fixture(autouse=True)
def tmp_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "TRACE_FILE", tmp_path / "trace.csv")


def brut(n=30, tz="America/New_York"):
    idx = pd.date_range("2024-01-02", periods=n, freq="B", tz=tz)
    return pd.DataFrame({"Adj Close": np.linspace(100, 110, n), "Close": np.linspace(101, 111, n)}, index=idx)


def fetch_ok(t, d, f):
    return brut(), {"currency": "USD", "exchangeTimezoneName": "America/New_York"}


def fetch_ko(t, d, f):
    raise ConnectionError("réseau coupé")


def test_nettoyage_tri_doublons_invalides():
    df = brut(10)
    df = pd.concat([df.iloc[5:], df.iloc[:5], df.iloc[[2]]])  # désordre + doublon
    df.iloc[3, 0] = np.nan
    df.iloc[4, 0] = -1.0
    s, rap = data.nettoyer(df)
    assert s.index.is_monotonic_increasing and not s.index.duplicated().any()
    assert rap["doublons"] == 1 and rap["invalides"] == 2
    assert (s > 0).all() and s.index.tz is None
    assert s.name == "Adj Close"  # série ajustée, pas la colonne 'Close'


def test_nettoyage_donnees_vides():
    s, rap = data.nettoyer(pd.DataFrame())
    assert s.empty and rap["lignes_nettes"] == 0


def test_mise_a_jour_ok_ecrit_cache_et_trace():
    r = data.mettre_a_jour("SPY", fetch_fn=fetch_ok)
    assert r.statut == data.A_JOUR and r.erreur is None
    assert r.meta["devise"] == "USD" and r.meta["derniere_barre"] == str(r.prix.index[-1].date())
    tr = data.lire_trace()
    assert len(tr) == 1 and tr.loc[0, "statut"] == "a_jour" and tr.loc[0, "nb_lignes"] == len(r.prix)


def test_echec_conserve_le_cache_et_le_signale():
    ok = data.mettre_a_jour("SPY", fetch_fn=fetch_ok)
    ko = data.mettre_a_jour("SPY", fetch_fn=fetch_ko)
    assert ko.statut == data.CACHE  # jamais présenté comme à jour
    assert "réseau coupé" in ko.erreur
    np.testing.assert_allclose(ko.prix.to_numpy(), ok.prix.to_numpy())
    assert data.lire_cache("SPY")[0] is not None
    tr = data.lire_trace()
    assert list(tr["statut"]) == ["a_jour", "cache"] and isinstance(tr.loc[1, "erreur"], str)


def test_echec_sans_cache():
    r = data.mettre_a_jour("QQQ", fetch_fn=fetch_ko)
    assert r.statut == data.AUCUNE and r.prix is None and r.erreur


def test_reponse_vide_ne_remplace_pas_le_cache():
    data.mettre_a_jour("SPY", fetch_fn=fetch_ok)
    r = data.mettre_a_jour("SPY", fetch_fn=lambda t, d, f: (pd.DataFrame(), {}))
    assert r.statut == data.CACHE and len(r.prix) == 30


def test_devise_inattendue_refusee():
    data.mettre_a_jour("SPY", fetch_fn=fetch_ok)
    r = data.mettre_a_jour("SPY", fetch_fn=lambda t, d, f: (brut(), {"currency": "EUR"}))
    assert r.statut == data.CACHE and "Devise" in r.erreur


def test_heure_de_cotation_non_inventee():
    assert data._extraire_meta({"currency": "USD"})["derniere_cotation_utc"] is None
    m = data._extraire_meta({"regularMarketTime": 1_700_000_000, "exchangeTimezoneName": "America/New_York"})
    assert m["derniere_cotation_utc"].startswith("2023-11-14T22:13:20")
