"""Collecte Yahoo Finance, nettoyage, cache et traçabilité (étape 2).

Garanties :
* un échec de téléchargement ne supprime JAMAIS le cache valide ;
* le statut renvoyé dit explicitement 'a_jour' / 'cache' / 'aucune' ;
* aucune heure de cotation n'est inventée : si Yahoo ne la fournit pas -> None.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Callable, Optional

import numpy as np
import pandas as pd

from . import config

# Statuts possibles de la récupération
A_JOUR, CACHE, AUCUNE = "a_jour", "cache", "aucune"


@dataclass
class Resultat:
    ticker: str
    statut: str                         # a_jour | cache | aucune
    prix: Optional[pd.Series] = None    # série nettoyée "Adj Close", index = dates (naïves, jour de bourse local)
    erreur: Optional[str] = None
    meta: dict = field(default_factory=dict)
    nettoyage: dict = field(default_factory=dict)
    erreur_clair: Optional[str] = None   # message lisible pour l'interface ; `erreur` = détail technique brut


# ----------------------------------------------------------------------------------------
# Téléchargement brut
# ----------------------------------------------------------------------------------------
def telecharger_yahoo(ticker: str, debut: str, fin: Optional[str] = None) -> tuple[pd.DataFrame, dict]:
    """Télécharge les barres quotidiennes NON ajustées + colonne 'Adj Close' (auto_adjust=False).

    Retourne (DataFrame brut, métadonnées Yahoo). Lève une exception en cas d'échec.
    """
    import yfinance as yf  # import local : les tests n'en ont pas besoin

    t = yf.Ticker(ticker)
    df = t.history(start=debut, end=fin, interval=config.FREQUENCE, auto_adjust=False, actions=False)
    try:
        meta = dict(t.history_metadata or {})
    except Exception:  # métadonnées facultatives
        meta = {}
    return df, meta


def _extraire_meta(meta: dict) -> dict:
    """Ne retient que ce que Yahoo fournit réellement ; sinon None (jamais déduit)."""
    rmt = meta.get("regularMarketTime")
    tz = meta.get("exchangeTimezoneName")
    heure = None
    if rmt is not None:
        try:
            ts = pd.Timestamp(rmt)
            if ts.tzinfo is None:  # epoch -> UTC
                ts = pd.Timestamp(rmt, unit="s", tz="UTC") if isinstance(rmt, (int, float)) else ts.tz_localize("UTC")
            heure = ts.tz_convert("UTC").isoformat()
        except Exception:
            heure = None
    return {
        "devise": meta.get("currency"),
        "fuseau_bourse": tz,
        "derniere_cotation_utc": heure,  # None => "heure de cotation non disponible"
    }


# ----------------------------------------------------------------------------------------
# Nettoyage
# ----------------------------------------------------------------------------------------
def nettoyer(df: pd.DataFrame, colonne: str = config.SERIE_PRIX) -> tuple[pd.Series, dict]:
    """Nettoie et renvoie (série de prix, rapport).

    Étapes documentées : index en dates naïves (jour de bourse local, sans heure) ->
    tri chronologique -> doublons (on garde la DERNIÈRE observation) -> valeurs manquantes /
    non finies / <= 0 supprimées (pas d'interpolation : un prix inventé fausserait les rendements).
    Les sauts extrêmes (> 40 % en un jour) sont SIGNALÉS mais non supprimés.
    """
    rapport = {"lignes_brutes": int(len(df)), "doublons": 0, "invalides": 0, "sauts_extremes": 0}
    if df is None or df.empty or colonne not in df.columns:
        rapport["lignes_nettes"] = 0
        return pd.Series(dtype=float, name=colonne), rapport

    s = df[colonne].copy()
    idx = pd.to_datetime(s.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)  # garde la date locale de la bourse (minuit local)
    s.index = idx.normalize()
    s = s.sort_index()
    rapport["doublons"] = int(s.index.duplicated(keep="last").sum())
    s = s[~s.index.duplicated(keep="last")]
    s = pd.to_numeric(s, errors="coerce")
    invalide = ~np.isfinite(s) | (s <= 0)  # NaN, ±inf ou prix non positif
    rapport["invalides"] = int(invalide.sum())
    s = s[~invalide].astype(float)
    s.name = colonne
    s.index.name = "Date"
    rapport["sauts_extremes"] = int((s.pct_change().abs() > 0.40).sum())
    rapport["lignes_nettes"] = int(len(s))
    return s, rapport


# ----------------------------------------------------------------------------------------
# Cache et trace
# ----------------------------------------------------------------------------------------
def _chemins(ticker: str):
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return config.CACHE_DIR / f"{ticker}.csv", config.CACHE_DIR / f"{ticker}.json"


def lire_cache(ticker: str) -> tuple[Optional[pd.Series], dict]:
    p_csv, p_json = _chemins(ticker)
    if not p_csv.exists():
        return None, {}
    s = pd.read_csv(p_csv, index_col=0, parse_dates=True).iloc[:, 0]
    s.name = config.SERIE_PRIX
    meta = json.loads(p_json.read_text(encoding="utf-8")) if p_json.exists() else {}
    return s, meta


def _ecrire_cache(ticker: str, s: pd.Series, meta: dict) -> None:
    p_csv, p_json = _chemins(ticker)
    # écriture atomique : on n'écrase le cache qu'une fois le nouveau fichier complet
    tmp = p_csv.with_suffix(".tmp")
    s.to_csv(tmp, header=True)
    tmp.replace(p_csv)
    p_json.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def ecrire_trace(ligne: dict) -> None:
    config.TRACE_FILE.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([ligne])
    df.to_csv(config.TRACE_FILE, mode="a", header=not config.TRACE_FILE.exists(), index=False)


def lire_trace() -> pd.DataFrame:
    if not config.TRACE_FILE.exists():
        return pd.DataFrame()
    return pd.read_csv(config.TRACE_FILE)


# ----------------------------------------------------------------------------------------
# Mise à jour (point d'entrée)
# ----------------------------------------------------------------------------------------
def expliquer_erreur(exc: Exception) -> str:
    """Traduit une exception de téléchargement en une phrase compréhensible (le détail brut reste dans le journal)."""
    nom, msg = type(exc).__name__, str(exc)
    if isinstance(exc, (ConnectionError, TimeoutError, OSError)) or any(k in nom for k in ("Timeout", "Connection", "URLError")):
        return "Connexion à Yahoo Finance impossible (réseau coupé ou service indisponible)."
    if "0 ligne" in msg:
        return "Yahoo Finance n'a renvoyé aucune donnée exploitable pour cet actif."
    if "Devise inattendue" in msg:
        return "Yahoo Finance renvoie une devise différente de l'USD : ces données sont refusées pour ne pas mélanger des conventions."
    return "Le téléchargement a échoué pour une raison inattendue."


def mettre_a_jour(ticker: str, debut: str = config.DEBUT_DEFAUT, fin: Optional[str] = None,
                  fetch_fn: Callable = telecharger_yahoo) -> Resultat:
    """Tente un téléchargement ; en cas d'échec ou de données inexploitables, retombe sur le cache."""
    maintenant = datetime.now(timezone.utc).isoformat(timespec="seconds")
    erreur, clair = None, None
    try:
        brut, meta_brute = fetch_fn(ticker, debut, fin)
        s, rap = nettoyer(brut)
        if s.empty:
            raise ValueError("Yahoo Finance a renvoyé 0 ligne exploitable")
        devise = _extraire_meta(meta_brute)
        if devise["devise"] and devise["devise"] != config.DEVISE_ATTENDUE:
            raise ValueError(f"Devise inattendue : {devise['devise']} (attendu {config.DEVISE_ATTENDUE}) ; "
                             "séries de conventions différentes non mélangées")
        meta = {**devise, "recuperation_utc": maintenant, "derniere_barre": str(s.index[-1].date()),
                "debut": debut, "fin": fin, "frequence": config.FREQUENCE, "serie": config.SERIE_PRIX,
                "ajustement": "auto_adjust=False ; colonne 'Adj Close' (dividendes + splits)"}
        _ecrire_cache(ticker, s, meta)
        ecrire_trace(_trace(ticker, meta, len(s), A_JOUR, None, maintenant))
        return Resultat(ticker, A_JOUR, s, None, meta, rap)
    except Exception as e:  # noqa: BLE001 - toute erreur doit être visible, pas fatale
        erreur = f"{type(e).__name__}: {e}"
        clair = expliquer_erreur(e)

    s, meta = lire_cache(ticker)  # le cache n'a pas été touché
    if s is not None and not s.empty:
        ecrire_trace(_trace(ticker, meta, len(s), CACHE, erreur, maintenant))
        return Resultat(ticker, CACHE, s, erreur, meta, erreur_clair=clair)
    ecrire_trace(_trace(ticker, {"debut": debut, "fin": fin}, 0, AUCUNE, erreur, maintenant))
    return Resultat(ticker, AUCUNE, None, erreur, {}, erreur_clair=clair)


# ----------------------------------------------------------------------------------------
# Prix d'ouverture (phase 2 : exécution à l'ouverture de la barre suivante)
# ----------------------------------------------------------------------------------------
def _chemins_ouverture(ticker: str):
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return config.CACHE_DIR / f"{ticker}_open.csv", config.CACHE_DIR / f"{ticker}_open.json"


def lire_ouvertures(ticker: str) -> tuple[Optional[pd.Series], dict]:
    """Ouvertures ajustées en cache (None si absentes). Mêmes dates et même échelle que la série `Adj Close` du cache."""
    p_csv, p_json = _chemins_ouverture(ticker)
    if not p_csv.exists():
        return None, {}
    s = pd.read_csv(p_csv, index_col=0, parse_dates=True).iloc[:, 0]
    s.name = "Open_aj"
    meta = json.loads(p_json.read_text(encoding="utf-8")) if p_json.exists() else {}
    return s, meta


def construire_ouvertures(brut: pd.DataFrame, prix: pd.Series) -> tuple[pd.Series, dict]:
    """Ouverture ajustée = `Adj Close` du cache × (Open / Close du MÊME jour, données brutes Yahoo).

    Le rapport Open/Close d'un même jour ne dépend pas des ajustements ultérieurs (dividendes, splits) : on l'applique au prix ajusté déjà
    en cache, qui reste ainsi la seule référence d'échelle. Les jours sans Open ou Close valides (NaN, ≤ 0) sont ABSENTS du résultat
    (jamais inventés) ; ils sont comptés dans le rapport, ainsi que les rapports extrêmes (> 20 % d'écart intrajournalier), signalés non supprimés.
    """
    rap = {"jours_cache": int(len(prix)), "jours_ouverture": 0, "jours_sans_ouverture": 0, "rapports_extremes": 0}
    if brut is None or brut.empty or not {"Open", "Close"} <= set(brut.columns):
        rap["jours_sans_ouverture"] = rap["jours_cache"]
        return pd.Series(dtype=float, name="Open_aj"), rap
    idx = pd.to_datetime(brut.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    o = pd.to_numeric(pd.Series(brut["Open"].to_numpy(), index=idx.normalize()), errors="coerce")
    c = pd.to_numeric(pd.Series(brut["Close"].to_numpy(), index=idx.normalize()), errors="coerce")
    o, c = o[~o.index.duplicated(keep="last")], c[~c.index.duplicated(keep="last")]
    ratio = (o / c).reindex(prix.index)
    valide = np.isfinite(ratio) & (ratio > 0) & np.isfinite(o.reindex(prix.index)) & (o.reindex(prix.index) > 0)
    rap["rapports_extremes"] = int(((ratio[valide] - 1).abs() > 0.20).sum())
    res = (prix * ratio)[valide].astype(float)
    res.name, res.index.name = "Open_aj", "Date"
    rap["jours_ouverture"] = int(len(res))
    rap["jours_sans_ouverture"] = int(len(prix) - len(res))
    return res, rap


def collecter_ouvertures(ticker: str, debut: str = config.DEBUT_DEFAUT, fin: Optional[str] = None,
                         fetch_fn: Callable = telecharger_yahoo) -> dict:
    """Télécharge les barres brutes et enregistre les ouvertures ajustées, SANS toucher au cache des prix.

    Le cache des prix (`Adj Close`) doit exister : il fixe les dates et l'échelle. Renvoie un dictionnaire de statut (jamais d'exception).
    Une ligne est ajoutée au journal de traçabilité (actif « TICKER (ouvertures) »).
    """
    maintenant = datetime.now(timezone.utc).isoformat(timespec="seconds")
    prix, meta_prix = lire_cache(ticker)
    if prix is None or prix.empty:
        return {"statut": AUCUNE, "erreur": "Le cache des prix de cet actif est absent : téléchargez d'abord les prix.", "rapport": {}}
    try:
        brut, _ = fetch_fn(ticker, debut, fin)
        ouv, rap = construire_ouvertures(brut, prix)
        if ouv.empty:
            raise ValueError("Yahoo Finance a renvoyé 0 ligne d'ouverture exploitable")
        p_csv, p_json = _chemins_ouverture(ticker)
        tmp = p_csv.with_suffix(".tmp")
        ouv.to_csv(tmp, header=True)
        tmp.replace(p_csv)
        meta = {"recuperation_utc": maintenant, "derniere_barre": str(ouv.index[-1].date()), "rapport": rap,
                "methode": "Adj Close du cache × (Open / Close du même jour, données brutes Yahoo)"}
        p_json.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        ecrire_trace({"actif": f"{ticker} (ouvertures)", "debut": debut, "fin": fin, "frequence": config.FREQUENCE,
                      "nb_lignes": len(ouv), "derniere_barre": meta["derniere_barre"], "devise": meta_prix.get("devise"),
                      "tentative_utc": maintenant, "recuperation_donnees_utc": maintenant, "statut": A_JOUR, "erreur": None})
        return {"statut": A_JOUR, "erreur": None, "rapport": rap}
    except Exception as e:  # noqa: BLE001 - visible, pas fatal ; le cache des ouvertures éventuel n'est pas touché
        erreur = f"{type(e).__name__}: {e}"
        ecrire_trace({"actif": f"{ticker} (ouvertures)", "debut": debut, "fin": fin, "frequence": config.FREQUENCE, "nb_lignes": 0,
                      "derniere_barre": None, "devise": meta_prix.get("devise"), "tentative_utc": maintenant,
                      "recuperation_donnees_utc": None, "statut": AUCUNE, "erreur": erreur})
        return {"statut": AUCUNE, "erreur": expliquer_erreur(e), "erreur_brute": erreur, "rapport": {}}


def _trace(ticker, meta, n, statut, erreur, maintenant) -> dict:
    return {"actif": ticker, "debut": meta.get("debut"), "fin": meta.get("fin"),
            "frequence": config.FREQUENCE, "nb_lignes": n, "derniere_barre": meta.get("derniere_barre"),
            "devise": meta.get("devise"), "tentative_utc": maintenant,
            "recuperation_donnees_utc": meta.get("recuperation_utc"),
            "statut": statut, "erreur": erreur}
