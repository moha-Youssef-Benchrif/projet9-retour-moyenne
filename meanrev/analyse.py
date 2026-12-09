"""Explorer les résultats (phase 4) : rendements mensuels, Sharpe glissant, pires pertes, zoom sur une transaction,
comparaison de deux jeux d'hypothèses. Calculs seulement : aucun appel à Streamlit ni à Plotly.

Tout part de séries déjà produites par le moteur (`Backtest.df`, `Backtest.trades`) : ce module ne rejoue aucune stratégie, sauf
`comparer_scenarios`, qui appelle le même code que la page Réglage vs Test avec un second jeu d'hypothèses.
"""
from __future__ import annotations

import math
from typing import Any, cast

import numpy as np
import pandas as pd

from . import config
from .config import Params
from .metrics import evaluer_reglage_test, reference_achat_conserve

NAN = float("nan")
FENETRE_SHARPE = 252        # un an de bourse
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


# ---------------------------------------------------------------------------------------------------- rendements mensuels
def rendements_mensuels(ret: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rendement net composé par mois civil. Renvoie (rendements, jours) : lignes = années, colonnes = 1..12 plus « Année ».

    `jours` donne le nombre de barres de chaque case : un mois d'extrémité de la série est partiel et doit se lire comme tel.
    Une case sans aucune barre vaut NaN (jamais 0).
    """
    ret = ret.dropna()
    if ret.empty:
        return pd.DataFrame(), pd.DataFrame()
    idx = pd.DatetimeIndex(ret.index)
    cles = [idx.year, idx.month]
    rend = ((1.0 + ret).groupby(cles).prod() - 1.0).unstack().reindex(columns=range(1, 13))
    jours = ret.groupby(cles).size().unstack().reindex(columns=range(1, 13))
    annee = (1.0 + ret).groupby(idx.year).prod() - 1.0
    rend["Année"] = annee
    jours["Année"] = ret.groupby(idx.year).size()
    return rend, jours


# ---------------------------------------------------------------------------------------------------- Sharpe glissant
def sharpe_glissant(ret: pd.Series, taux_sans_risque: float, fenetre: int = FENETRE_SHARPE) -> pd.Series:
    """Sharpe annualisé sur `fenetre` barres glissantes (même formule que `metrics.metriques`).

    NaN tant que la fenêtre n'est pas pleine et quand l'écart-type est nul (jamais 0 par défaut).
    """
    ret = ret.dropna()
    rf_j = (1 + taux_sans_risque) ** (1 / config.PERIODES_ANNEE) - 1
    moy = ret.rolling(fenetre, min_periods=fenetre).mean()
    sd = ret.rolling(fenetre, min_periods=fenetre).std(ddof=1)
    s = (moy - rf_j) / sd.where(sd > 0) * math.sqrt(config.PERIODES_ANNEE)
    return s.rename("sharpe_glissant")


# ---------------------------------------------------------------------------------------------------- pires pertes
COLONNES_DRAWDOWN = ["Rang", "Plus haut", "Creux", "Reprise", "Profondeur", "Baisse (jours)", "Reprise (jours)", "Durée totale (jours)"]


def pires_drawdowns(capital: pd.Series, n: int = 5) -> pd.DataFrame:
    """Les `n` pires épisodes de perte d'une courbe de capital, du plus profond au moins profond.

    Un épisode va d'un plus haut jusqu'au retour à ce niveau (ou jusqu'à la fin de la série s'il n'est pas revenu :
    « Reprise » vaut alors NaT). Durées en barres de bourse. La profondeur est négative (−0,12 = −12 %).
    """
    cap = capital.dropna()
    vide = pd.DataFrame(columns=COLONNES_DRAWDOWN)
    if len(cap) < 2:
        return vide
    v, idx = cap.to_numpy(), cap.index
    pic = np.maximum.accumulate(v)
    sous_l_eau = v < pic
    episodes, i, n_barres = [], 0, len(v)
    while i < n_barres:
        if not sous_l_eau[i]:
            i += 1
            continue
        debut = i - 1 if i > 0 else 0               # dernier plus haut avant la baisse
        j = i
        while j < n_barres and sous_l_eau[j]:
            j += 1
        fin_baisse = j - 1                          # dernière barre sous le plus haut
        reprise = j if j < n_barres else None
        seg = v[debut:fin_baisse + 1] / pic[debut] - 1.0
        k = debut + int(np.argmin(seg))
        episodes.append({
            "Plus haut": idx[debut], "Creux": idx[k], "Reprise": idx[reprise] if reprise is not None else pd.NaT,
            "Profondeur": float(v[k] / pic[debut] - 1.0), "Baisse (jours)": int(k - debut),
            "Reprise (jours)": int(reprise - k) if reprise is not None else NAN,
            "Durée totale (jours)": int((reprise if reprise is not None else n_barres - 1) - debut),
        })
        i = j
    if not episodes:
        return vide
    out = pd.DataFrame(episodes).sort_values("Profondeur").head(n).reset_index(drop=True)
    out.insert(0, "Rang", range(1, len(out) + 1))
    return out[COLONNES_DRAWDOWN]


# ---------------------------------------------------------------------------------------------------- zoom sur une transaction
def fenetre_transaction(df: pd.DataFrame, trade: pd.Series, marge: int = 20) -> pd.DataFrame:
    """Barres de `df` autour d'une transaction : `marge` barres avant l'entrée, `marge` après la sortie.

    Une transaction ouverte (sortie NaT) va jusqu'à la dernière barre. Renvoie un DataFrame vide si l'entrée est hors de `df`.
    """
    if df.empty or trade is None:
        return df.iloc[0:0]
    entree = pd.Timestamp(trade["date_entree"])
    if entree not in df.index:
        return df.iloc[0:0]
    a = cast(int, df.index.get_loc(entree))   # index de dates uniques : un entier
    sortie = trade["date_sortie"]
    b = cast(int, df.index.get_loc(pd.Timestamp(sortie))) if pd.notna(sortie) and pd.Timestamp(sortie) in df.index else len(df) - 1
    return df.iloc[max(0, a - marge): min(len(df), b + marge + 1)]


# ---------------------------------------------------------------------------------------------------- deux jeux d'hypothèses
LIBELLES_PARAMS = {
    "fenetre": "Fenêtre glissante", "seuil_entree": "Seuil d'entrée", "seuil_sortie": "Seuil de sortie", "stop_z": "Stop sur |z|",
    "stop_perte_pct": "Stop de perte", "duree_max": "Durée maximale", "mode": "Stratégie", "frais_bps": "Frais (bps)",
    "slippage_bps": "Slippage (bps)", "capital": "Capital initial", "levier": "Levier", "part_reglage": "Part Réglage",
    "taux_sans_risque": "Taux sans risque", "decalage": "Décalage d'exécution", "execution": "Exécution",
    "cout_emprunt_pct": "Coût d'emprunt (%)", "cible_vol_pct": "Cible de volatilité (%)",
}


def ecarts_hypotheses(pa: Params, pb: Params) -> list[tuple[str, object, object]]:
    """Hypothèses qui diffèrent entre A et B : [(libellé, valeur A, valeur B), …] dans l'ordre des paramètres."""
    da, db = pa.dict(), pb.dict()
    return [(LIBELLES_PARAMS.get(k, k), da[k], db[k]) for k in da if da[k] != db[k]]


# (clé de métrique, libellé, nature) : « pct » = fraction (l'écart se lit en points), « nombre » = grandeur sans unité, « entier » = comptage
MESURES_SCENARIOS = [
    ("rendement_total", "Rendement net", "pct"), ("sharpe", "Sharpe", "nombre"), ("max_drawdown", "Perte maximale", "pct"),
    ("volatilite_annualisee", "Volatilité annualisée", "pct"), ("nb_transactions", "Transactions", "entier"),
    ("taux_gain", "Taux de gain", "pct"), ("exposition_temps", "Temps exposé", "pct"),
]


def _diff(a: float | None, b: float | None) -> float:
    return NAN if (a is None or b is None or a != a or b != b) else float(b - a)


def comparer_scenarios(prix: pd.Series, pa: Params, pb: Params) -> dict:
    """A et B évalués de la même façon (Réglage puis Test) : même série, mêmes dates de séparation si `part_reglage` est identique.

    Renvoie {"lignes": [...], "ev_a", "ev_b", "ref_test", "memes_dates"}. Chaque ligne : clé, libellé, nature, puis
    `a_reglage`, `b_reglage`, `ecart_reglage`, `a_test`, `b_test`, `ecart_test` (écart = B − A ; NaN si une valeur manque).
    """
    ev_a, ev_b = evaluer_reglage_test(prix, pa), evaluer_reglage_test(prix, pb)
    lignes = []
    for cle, libelle, nature in MESURES_SCENARIOS:
        ligne: dict[str, Any] = {"cle": cle, "libelle": libelle, "nature": nature}
        for periode, mk in (("reglage", "m_reglage"), ("test", "m_test")):
            a, b = ev_a[mk][cle], ev_b[mk][cle]
            ligne.update({f"a_{periode}": a, f"b_{periode}": b, f"ecart_{periode}": _diff(a, b)})
        lignes.append(ligne)
    d = ev_a["dates"]
    ref = reference_achat_conserve(prix, pa, d["debut_test"], d["fin_test"])
    return {"lignes": lignes, "ev_a": ev_a, "ev_b": ev_b, "ref_test": ref, "memes_dates": ev_a["dates"] == ev_b["dates"]}
