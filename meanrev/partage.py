"""Partage et export : lien d'un scénario, fichiers CSV et fiche PDF d'une page. Aucun appel à Streamlit.

Le lien reprend EXACTEMENT les clés de widgets de la barre latérale (`bind="query-params"`) : l'ouvrir restaure les hypothèses.
Seules les valeurs qui diffèrent des valeurs par défaut sont écrites, pour garder un lien court.
"""
from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

import pandas as pd

from .config import Params

# champ de Params -> clé du widget de la barre latérale (et nom du paramètre d'URL)
CLES_URL = {
    "mode": "hyp_mode", "fenetre": "hyp_fenetre", "seuil_entree": "hyp_entree", "seuil_sortie": "hyp_sortie", "stop_z": "hyp_stop_z",
    "stop_perte_pct": "hyp_stop_perte", "duree_max": "hyp_duree", "frais_bps": "hyp_frais", "slippage_bps": "hyp_slip",
    "capital": "hyp_capital", "levier": "hyp_levier", "part_reglage": "hyp_part", "taux_sans_risque": "hyp_rf", "decalage": "hyp_decalage",
}


def libelle_mode(m: str) -> str:
    """Libellé affiché pour la stratégie ; c'est aussi la valeur écrite dans l'URL (Streamlit y écrit le libellé formaté, pas la valeur brute)."""
    return "Long seulement" if m == "long_only" else "Long/short"


def libelle_decalage(x: int) -> str:
    """Libellé affiché pour le décalage d'exécution ; même remarque que `libelle_mode`."""
    return f"{x} barre" + ("" if x == 1 else "s (sensibilité)")


def valeur_widget(champ: str, valeur: Any) -> Any:
    """Valeur telle que la barre latérale la saisit (le stop de perte se saisit en pourcentage entier, pas en fraction)."""
    if champ == "stop_perte_pct":
        return round(valeur * 100)
    if champ == "mode":
        return libelle_mode(valeur)
    if champ == "decalage":
        return libelle_decalage(valeur)
    return valeur


def _texte(v: object) -> str:
    return f"{v:g}" if isinstance(v, float) else str(v)


def parametres_url(p: Params, ticker: str | None = None, defauts: Params | None = None, ticker_defaut: str = "SPY",
                   groupe: str | None = None, page: str | None = None) -> dict[str, str]:
    """Paramètres d'URL d'un scénario : uniquement ce qui diffère des valeurs par défaut (plus la page ouverte si elle est fournie)."""
    d = defauts or Params()
    out: dict[str, str] = {}
    if groupe and page:
        out["nav_groupe"], out["nav_page"] = groupe, page
    if ticker and ticker != ticker_defaut:
        out["ticker"] = ticker
    for champ, cle in CLES_URL.items():
        v, v0 = valeur_widget(champ, getattr(p, champ)), valeur_widget(champ, getattr(d, champ))
        if v != v0:
            out[cle] = _texte(v)
    return out


def lien(base: str, p: Params, ticker: str | None = None, *, defauts: Params | None = None, ticker_defaut: str = "SPY",
         groupe: str | None = None, page: str | None = None) -> str:
    """Lien complet : `base` (adresse de l'application, sans paramètres) puis les paramètres du scénario."""
    base = (base or "").split("?")[0]
    q = parametres_url(p, ticker, defauts, ticker_defaut, groupe, page)
    return base + ("?" + urlencode(q) if q else "")


# ---------------------------------------------------------------------------------------------------- CSV
def csv_octets(df: pd.DataFrame) -> bytes:
    """CSV pour Excel en français : séparateur « ; », virgule décimale, dates AAAA-MM-JJ, UTF-8 avec marque BOM.

    Les rendements restent des FRACTIONS (0,05 = 5 %) : aucune mise en forme n'est ajoutée, pour que le fichier reste exploitable.
    """
    texte = df.to_csv(sep=";", decimal=",", index=False, date_format="%Y-%m-%d", float_format="%.10g")
    return ("﻿" + texte).encode("utf-8")


def csv_transactions(tr: pd.DataFrame) -> bytes:
    cols = {"sens": "Sens", "date_entree": "Entrée", "date_sortie": "Sortie", "prix_entree": "Prix réf. entrée", "prix_sortie": "Prix réf. sortie",
            "jours": "Jours", "rendement_brut": "Rendement brut", "rendement_net": "Rendement net", "resultat_net": "Résultat net (USD)",
            "raison_sortie": "Raison de sortie", "statut": "Statut"}
    t = tr.rename(columns=cols)
    return csv_octets(t[[c for c in cols.values() if c in t.columns]])


def tableau_metriques(m_r: dict, m_t: dict, ref_r: dict, ref_t: dict) -> pd.DataFrame:
    """Métriques en valeurs numériques brutes (une ligne par mesure) : Réglage, Test et références achat-conservation."""
    mesures = [("Jours", "jours"), ("Transactions", "nb_transactions"), ("Rendement net", "rendement_total"), ("Rendement brut", "rendement_brut_total"),
               ("Rendement annualisé", "rendement_annualise"), ("Volatilité annualisée", "volatilite_annualisee"), ("Sharpe", "sharpe"),
               ("Perte maximale", "max_drawdown"), ("Taux de gain", "taux_gain"), ("Temps exposé", "exposition_temps")]
    lignes = []
    for libelle, cle in mesures:
        ref = cle in ("rendement_total", "sharpe", "max_drawdown")
        lignes.append({"Mesure": libelle, "Réglage": m_r[cle], "Test (hors échantillon)": m_t[cle],
                       "Réf. Réglage": ref_r[cle] if ref else None, "Réf. Test": ref_t[cle] if ref else None})
    return pd.DataFrame(lignes)


def csv_hypotheses(tab: pd.DataFrame) -> bytes:
    return csv_octets(tab)
