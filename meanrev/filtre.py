"""Filtre de tendance sur les entrées (phase 14) : n'acheter une baisse que si la tendance de fond est haussière. Aucun appel à Streamlit.

Question posée : éviter d'acheter « un couteau qui tombe » (une baisse dans une tendance baissière durable) améliore-t-il les résultats ?
La tendance du jour t compare le prix de clôture à sa moyenne mobile simple sur `fen` jours (valeur du jour incluse, donc CAUSALE) :
+1 si prix > moyenne, −1 si prix < moyenne, 0 si la moyenne n'est pas calculable (échauffement). Le moteur ne s'en sert que pour les entrées ;
les sorties, stops, durée maximale, décalage et coûts restent identiques. Rien n'est réglé sur le Test : les fenêtres comparées sont fixées d'avance.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Params
from .engine import backtest
from .metrics import dates_separation, metriques
from .statistiques import entrees_au_hasard

FENETRES_TENDANCE = (50, 100, 200)   # jours de bourse, fixées d'avance (trois ordres de grandeur usuels, non optimisées)


def tendance(prix: pd.Series, fen: int) -> pd.Series:
    """+1 / −1 / 0 (inconnue pendant l'échauffement) ; la valeur du jour n'utilise que les prix jusqu'à ce jour."""
    if fen < 2:
        raise ValueError("La fenêtre de tendance doit être d'au moins 2 jours.")
    moy = prix.rolling(fen, min_periods=fen).mean()
    s = pd.Series(np.sign(prix - moy), index=prix.index).fillna(0.0)
    return s.astype(int)


def comparer_filtres(prix: pd.Series, p: Params, fenetres: tuple[int, ...] = FENETRES_TENDANCE, n_tirages: int = 500, graine: int = 0) -> pd.DataFrame:
    """Réglage et Test sans filtre puis avec chaque fenêtre, mêmes hypothèses et mêmes dates. La valeur p (entrées au hasard) porte sur le Test."""
    d = dates_separation(prix.index, p.part_reglage)
    variantes: list[tuple[str, pd.Series | None]] = [("Sans filtre (base)", None)]
    variantes += [(f"Tendance {f} jours", tendance(prix, f)) for f in fenetres]
    lignes = []
    for libelle, tend in variantes:
        for periode, (a, b) in (("Réglage", (d["debut_reglage"], d["fin_reglage"])), ("Test", (d["debut_test"], d["fin_test"]))):
            bt = backtest(prix, p, debut=a, fin=b, tendance=tend)
            m = metriques(bt)
            h = entrees_au_hasard(bt, n_tirages=n_tirages, graine=graine) if periode == "Test" else None
            lignes.append({"Filtre": libelle, "Période": periode, "Rendement net": m["rendement_total"], "Sharpe": m["sharpe"],
                           "Perte maximale": m["max_drawdown"], "Transactions": m["nb_transactions"], "Taux de gain": m["taux_gain"],
                           "Temps exposé": m["exposition_temps"], "Valeur p (hasard)": h.p_rendement if h is not None else float("nan")})
    return pd.DataFrame(lignes)


__all__ = ["FENETRES_TENDANCE", "comparer_filtres", "tendance"]
