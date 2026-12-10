"""Règles de signal alternatives (phase 7) : la même stratégie, un autre détecteur d'écart. Aucun appel à Streamlit.

Question posée : le z-score sur moyenne glissante apporte-t-il quelque chose par rapport à des déclencheurs plus simples ?
Chaque règle produit un SCORE causal (la valeur du jour t n'utilise que les prix jusqu'à t) avec la convention du z-score :
négatif = survendu. Le moteur (`engine.backtest(score=...)`) applique ensuite exactement les mêmes seuils, stops, durée maximale,
décalage et coûts : seule la mesure de l'écart change. Rien n'est réglé sur le Test.

Règles :
* `zscore`  : (prix − moyenne) / écart-type sur la fenêtre (règle de base du projet) ;
* `baisse`  : « acheter la baisse » naïf, rendement sur `BAISSE_JOURS` jours divisé par la volatilité quotidienne × √jours ; ne suppose aucune moyenne ;
* `mediane` : z robuste, (prix − médiane) / (1,4826 × écart absolu médian) sur la fenêtre, moins sensible aux valeurs extrêmes.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Params
from .engine import backtest, indicateurs
from .metrics import dates_separation, metriques
from .statistiques import entrees_au_hasard

BAISSE_JOURS = 5
FACTEUR_MAD = 1.4826   # rend l'écart absolu médian comparable à un écart-type pour une loi normale

REGLES: dict[str, tuple[str, str]] = {
    "zscore": ("Z-score (règle de base)", "Écart du prix à sa moyenne glissante, en écarts-types."),
    "baisse": (f"Acheter la baisse ({BAISSE_JOURS} jours)", f"Rendement des {BAISSE_JOURS} derniers jours rapporté à la volatilité ; aucune moyenne n'est utilisée."),
    "mediane": ("Z robuste (médiane)", "Écart à la médiane glissante, en écarts absolus médians : insensible aux valeurs extrêmes de la fenêtre."),
}


def score(prix: pd.Series, regle: str, fenetre: int) -> pd.Series:
    """Score causal de la règle (négatif = survendu). NaN pendant l'échauffement ou quand l'échelle est nulle : jamais de 0 trompeur."""
    if regle not in REGLES:
        raise ValueError(f"Règle inconnue : {regle}")
    if regle == "zscore":
        return indicateurs(prix, fenetre)["z"]
    if regle == "baisse":
        k = BAISSE_JOURS
        vol = prix.pct_change().rolling(fenetre, min_periods=fenetre).std(ddof=1)
        return (prix / prix.shift(k) - 1.0) / (vol.where(vol > 0) * np.sqrt(k))
    med = prix.rolling(fenetre, min_periods=fenetre).median()
    mad = (prix - med).abs().rolling(fenetre, min_periods=fenetre).median()   # écart à la médiane glissante du jour (approximation causale usuelle)
    return (prix - med) / (FACTEUR_MAD * mad.where(mad > 0))


def comparer_regles(prix: pd.Series, p: Params, n_tirages: int = 500, graine: int = 0) -> pd.DataFrame:
    """Réglage et Test pour chaque règle, mêmes hypothèses et mêmes dates. La valeur p (entrées au hasard) porte sur le Test."""
    d = dates_separation(prix.index, p.part_reglage)
    lignes = []
    for cle, (libelle, _) in REGLES.items():
        sc = score(prix, cle, p.fenetre)
        for periode, (a, b) in (("Réglage", (d["debut_reglage"], d["fin_reglage"])), ("Test", (d["debut_test"], d["fin_test"]))):
            bt = backtest(prix, p, debut=a, fin=b, score=sc)
            m = metriques(bt)
            h = entrees_au_hasard(bt, n_tirages=n_tirages, graine=graine) if periode == "Test" else None
            lignes.append({"Règle": libelle, "Période": periode, "Rendement net": m["rendement_total"], "Sharpe": m["sharpe"],
                           "Perte maximale": m["max_drawdown"], "Transactions": m["nb_transactions"], "Taux de gain": m["taux_gain"],
                           "Temps exposé": m["exposition_temps"], "Valeur p (hasard)": h.p_rendement if h is not None else float("nan")})
    return pd.DataFrame(lignes)


__all__ = ["BAISSE_JOURS", "REGLES", "comparer_regles", "score"]
