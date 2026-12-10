"""Sensibilité à la coupure Réglage / Test (phase 16). Aucun appel à Streamlit.

Question posée : le résultat du Test dépend-il de la date à laquelle on décide que le Test commence ? Les réglages (seuils, fenêtre, stops, coûts)
sont ceux de la barre latérale et ne bougent pas : seule la date de coupure change, donc la période qu'on appelle « Test ». Les parts testées
sont fixées d'avance. Les Tests de parts différentes se chevauchent (le Test à 50 % contient celui à 80 %) : ce ne sont pas des preuves indépendantes.
"""
from __future__ import annotations

from dataclasses import replace

import pandas as pd

from .config import Params
from .engine import backtest
from .metrics import dates_separation, metriques, reference_achat_conserve
from .statistiques import entrees_au_hasard

PARTS = (0.5, 0.6, 0.7, 0.8)   # parts de Réglage fixées d'avance


def comparer_coupures(prix: pd.Series, p: Params, parts: tuple[float, ...] = PARTS, n_tirages: int = 500, graine: int = 0) -> pd.DataFrame:
    """Une ligne par part de Réglage : le Test commençant à la date de coupure correspondante, stratégie et achat-conservation."""
    lignes = []
    for part in parts:
        q = replace(p, part_reglage=part)
        d = dates_separation(prix.index, part)
        bt = backtest(prix, q, debut=d["debut_test"], fin=d["fin_test"])
        m = metriques(bt)
        ref = reference_achat_conserve(prix, q, d["debut_test"], d["fin_test"])
        h = entrees_au_hasard(bt, n_tirages=n_tirages, graine=graine)
        lignes.append({"Part Réglage": part, "Début du Test": d["debut_test"], "Rendement net": m["rendement_total"],
                       "Achat-conservation": ref["rendement_total"], "Sharpe": m["sharpe"], "Perte maximale": m["max_drawdown"],
                       "Transactions": m["nb_transactions"], "Valeur p (hasard)": h.p_rendement if h is not None else float("nan")})
    return pd.DataFrame(lignes)


__all__ = ["PARTS", "comparer_coupures"]
