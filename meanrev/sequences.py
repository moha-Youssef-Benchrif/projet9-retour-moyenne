"""Ordre des transactions (phase 17) : et si les mêmes transactions étaient arrivées dans un autre ordre ? Aucun appel à Streamlit.

Le rendement total ne change pas quand on permute les transactions (le produit des (1 + rendement) est commutatif ; la taille de chaque
transaction est proportionnelle au capital). Ce qui change, c'est le CHEMIN : la perte maximale et la pire série de transactions perdantes.
On mesure donc à quel point la perte maximale observée dépend de la chance de l'ordre. Courbe construite à la clôture des transactions
seulement : elle ignore les mouvements pendant la détention, donc ses pertes sont plus faibles que la perte maximale journalière.
Graine fixe : résultat reproductible. Il faut au moins `MIN_TRANSACTIONS` transactions clôturées, sinon `None` (aucun chiffre inventé).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

MIN_TRANSACTIONS = 10


@dataclass(frozen=True)
class ResultatOrdre:
    n_transactions: int
    rendement_total: float
    perte_observee: float                 # perte maximale à la clôture des transactions, ordre réel (≤ 0)
    pertes: np.ndarray                    # pertes maximales des tirages (≤ 0)
    perte_quantiles: tuple[float, float, float]   # 5 %, 50 %, 95 % des tirages (le 5 % est le plus sévère)
    part_plus_severe: float               # part des tirages dont la perte est strictement plus profonde que l'observée
    serie_observee: int                   # plus longue série de transactions perdantes consécutives, ordre réel
    serie_quantiles: tuple[float, float, float]   # médiane, 95 % et maximum des tirages


def _perte_max(r: np.ndarray) -> np.ndarray:
    """Perte maximale (≤ 0) pour chaque ligne de `r` (tirages × transactions), courbe de capital à la clôture des transactions."""
    cap = np.cumprod(1.0 + r, axis=1)
    pic = np.maximum.accumulate(np.concatenate([np.ones((r.shape[0], 1)), cap], axis=1), axis=1)[:, 1:]
    return (cap / pic - 1.0).min(axis=1)


def _serie_max(r: np.ndarray) -> np.ndarray:
    """Plus longue série de rendements strictement négatifs consécutifs pour chaque ligne."""
    perte = r < 0
    cour = np.zeros(r.shape[0], dtype=int)
    best = np.zeros(r.shape[0], dtype=int)
    for j in range(r.shape[1]):
        cour = np.where(perte[:, j], cour + 1, 0)
        best = np.maximum(best, cour)
    return best


def melanger_transactions(trades: pd.DataFrame, n_tirages: int = 2000, graine: int = 0) -> ResultatOrdre | None:
    """Permute au hasard l'ordre des transactions clôturées et mesure la perte maximale et la pire série perdante."""
    if trades is None or trades.empty:
        return None
    r = trades.loc[trades["statut"] == "clôturée", "rendement_net"].to_numpy(dtype=float)
    r = r[~np.isnan(r)]
    if len(r) < MIN_TRANSACTIONS:
        return None
    rng = np.random.default_rng(graine)
    tirages = np.array([rng.permutation(r) for _ in range(n_tirages)])
    obs_perte = float(_perte_max(r[None, :])[0])
    pertes = _perte_max(tirages)
    series = _serie_max(tirages)
    q = (5, 50, 95)
    return ResultatOrdre(
        n_transactions=len(r), rendement_total=float(np.prod(1.0 + r) - 1.0), perte_observee=obs_perte, pertes=pertes,
        perte_quantiles=tuple(float(np.percentile(pertes, x)) for x in q),   # type: ignore[arg-type]
        part_plus_severe=float((pertes < obs_perte - 1e-12).mean()),
        serie_observee=int(_serie_max(r[None, :])[0]),
        serie_quantiles=tuple(float(np.percentile(series, x)) for x in (50, 95, 100)),   # type: ignore[arg-type]
    )


__all__ = ["MIN_TRANSACTIONS", "ResultatOrdre", "melanger_transactions"]
