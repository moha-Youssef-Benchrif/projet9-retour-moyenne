"""Règles de sortie (phase 15) : que valent la durée maximale et les stops ? Aucun appel à Streamlit.

Question posée : les garde-fous de sortie (durée maximale, stop de perte, stop sur z) changent-ils beaucoup le résultat ? Chaque variante ne modifie
QU'UN réglage de sortie par rapport aux réglages de la barre latérale ; entrées, décalage et coûts sont identiques. Les variantes sont fixées d'avance
(aucune grille optimisée) et le Test ne sert à en choisir aucune.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pandas as pd

from .config import Params
from .engine import backtest
from .metrics import dates_separation, metriques
from .statistiques import entrees_au_hasard

VARIANTES: tuple[tuple[str, dict[str, Any]], ...] = (
    ("Réglages actuels", {}),
    ("Sans durée maximale", {"duree_max": 0}),
    ("Durée maximale 10 jours", {"duree_max": 10}),
    ("Durée maximale 40 jours", {"duree_max": 40}),
    ("Sans stop de perte", {"stop_perte_pct": 0.0}),
    ("Sans stop sur z", {"stop_z": 0.0}),
    ("Aucun garde-fou (ni durée, ni stop)", {"duree_max": 0, "stop_perte_pct": 0.0, "stop_z": 0.0}),
)


def _part_retour(bt: Any) -> float:
    tr = bt.trades
    cl = tr[tr["statut"] == "clôturée"] if not tr.empty else tr
    return float("nan") if cl.empty else float((cl["raison_sortie"] == "retour à la moyenne").mean())


def comparer_sorties(prix: pd.Series, p: Params, n_tirages: int = 500, graine: int = 0) -> pd.DataFrame:
    """Réglage et Test pour chaque variante de sortie. La valeur p (entrées au hasard) porte sur le Test."""
    d = dates_separation(prix.index, p.part_reglage)
    lignes = []
    for libelle, modif in VARIANTES:
        q = replace(p, **modif)
        for periode, (a, b) in (("Réglage", (d["debut_reglage"], d["fin_reglage"])), ("Test", (d["debut_test"], d["fin_test"]))):
            bt = backtest(prix, q, debut=a, fin=b)
            m = metriques(bt)
            h = entrees_au_hasard(bt, n_tirages=n_tirages, graine=graine) if periode == "Test" else None
            lignes.append({"Variante": libelle, "Période": periode, "Rendement net": m["rendement_total"], "Sharpe": m["sharpe"],
                           "Perte maximale": m["max_drawdown"], "Transactions": m["nb_transactions"], "Taux de gain": m["taux_gain"],
                           "Sorties par retour à la moyenne": _part_retour(bt),
                           "Valeur p (hasard)": h.p_rendement if h is not None else float("nan")})
    return pd.DataFrame(lignes)


__all__ = ["VARIANTES", "comparer_sorties"]
