"""Les pires jours du marché (phase 18) : que faisait la stratégie ces jours-là ? Aucun appel à Streamlit.

On repère les `n` jours où l'actif a le plus baissé sur la période évaluée, et on regarde l'exposition réellement détenue ce jour-là (position effective,
après décalage) et le rendement net de la stratégie. Une stratégie qui achète les baisses est exposée après une chute, pas forcément pendant : le
tableau le montre sans rien supposer. C'est un constat sur des jours passés, pas un test de résistance à un krach futur.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .engine import Backtest

MIN_JOURS = 5


def pires_jours(bt: Backtest, n: int = 10) -> pd.DataFrame:
    """Tableau des `n` pires jours de l'actif (du plus mauvais au moins mauvais) : rendement de l'actif, exposition, rendement net de la stratégie."""
    df = bt.df
    if df.empty or len(df) < MIN_JOURS:
        return pd.DataFrame()
    n = int(min(max(n, 1), len(df)))
    bas = df.nsmallest(n, "ret_actif")
    return pd.DataFrame({
        "Date": bas.index, "Rendement de l'actif": bas["ret_actif"].to_numpy(),
        "Exposition": bas["exposition"].to_numpy(), "Rendement net de la stratégie": bas["ret_net"].to_numpy(),
    })


def synthese(tab: pd.DataFrame) -> dict[str, Any]:
    """Résumé des jours du tableau : jours exposés, effet cumulé (produit des 1 + rendement − 1) sur ces jours, pour la stratégie et pour l'actif."""
    if tab.empty:
        return {}
    expo = tab["Exposition"].to_numpy(dtype=float) != 0
    return {"n": len(tab), "n_exposes": int(expo.sum()),
            "effet_actif": float(np.prod(1.0 + tab["Rendement de l'actif"].to_numpy(dtype=float)) - 1.0),
            "effet_strategie": float(np.prod(1.0 + tab["Rendement net de la stratégie"].to_numpy(dtype=float)) - 1.0),
            "pire_jour_actif": float(tab["Rendement de l'actif"].min())}


__all__ = ["MIN_JOURS", "pires_jours", "synthese"]
