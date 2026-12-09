"""Analyse conditionnelle par régime de marché (onglet « Régimes »).

Deux axes, tous deux CAUSAUX et sans unité de mesure externe :
* volatilité : écart-type des rendements sur `fen_vol` barres, comparé à sa médiane EXPANSIVE
  (uniquement les observations passées, min. 60). Haute si au-dessus, basse sinon ;
* tendance : |prix / moyenne mobile(fen_tend) − 1| > `seuil_tend` => « tendance », sinon « range ».

Convention d'alignement : le régime observé à la clôture de t-1 est associé au rendement de t.
Ces seuils sont des HYPOTHÈSES SAISIES, non justifiées statistiquement.
"""
from __future__ import annotations

from typing import Any, cast

import numpy as np
import pandas as pd

from .engine import Backtest

MIN_EXPOSES_FIABLE = 30  # en dessous, les statistiques d'un régime sont jugées trop fragiles


def classer_regimes(prix: pd.Series, fen_vol: int = 20, fen_tend: int = 100, seuil_tend: float = 0.05) -> pd.DataFrame:
    """Régime connu à la clôture de chaque barre (NaN tant que les fenêtres ne sont pas remplies)."""
    r = prix.pct_change()
    vol = r.rolling(fen_vol, min_periods=fen_vol).std()
    med = vol.expanding(min_periods=60).median()
    haute = (vol > med).where(med.notna())
    ma = prix.rolling(fen_tend, min_periods=fen_tend).mean()
    tend = ((prix / ma - 1).abs() > seuil_tend).where(ma.notna())
    ok = haute.notna() & tend.notna()
    etiq = pd.Series(np.nan, index=prix.index, dtype=object)
    etiq[ok] = (np.where(haute[ok].astype(bool), "vol. haute", "vol. basse") + " / "
                + np.where(tend[ok].astype(bool), "tendance", "range"))
    return pd.DataFrame({"vol_haute": haute, "tendance": tend, "regime": etiq})


def performance_par_regime(bt: Backtest, regimes: pd.DataFrame) -> pd.DataFrame:
    """Jours, jours exposés et rendement net par régime (régime de la veille). Vide si rien d'exploitable."""
    cols = ["regime", "jours", "jours_exposes", "rendement_net_cumule", "rendement_net_moyen_jour_expose",
            "fiable"]
    df = bt.df
    if df.empty:
        return pd.DataFrame(columns=cols)
    reg = regimes["regime"].shift(1).reindex(df.index)
    d = df.assign(regime=reg).dropna(subset=["regime"])
    if d.empty:
        return pd.DataFrame(columns=cols)
    lignes = []
    for nom, g in d.groupby("regime"):
        exp = g[g["exposition"] != 0]
        lignes.append({
            "regime": nom, "jours": int(len(g)), "jours_exposes": int(len(exp)),
            "rendement_net_cumule": float(cast(float, (1 + g["ret_net"]).prod()) - 1),
            "rendement_net_moyen_jour_expose": float(exp["ret_net"].mean()) if len(exp) else float("nan"),
            "fiable": bool(len(exp) >= MIN_EXPOSES_FIABLE),
        })
    return pd.DataFrame(lignes, columns=cols).sort_values("regime").reset_index(drop=True)


def transactions_par_regime(bt: Backtest, regimes: pd.DataFrame, prix: pd.Series) -> pd.DataFrame:
    """Transactions regroupées selon le régime observé à la barre du signal (barre précédant l'entrée)."""
    cols = ["regime", "transactions", "taux_gain", "resultat_net_total"]
    tr = bt.trades
    if tr.empty:
        return pd.DataFrame(columns=cols)
    lag = bt.params.decalage
    reg_signal: list[Any] = []
    for d in tr["date_entree"]:
        k = cast(int, prix.index.get_loc(d)) - lag
        reg_signal.append(regimes["regime"].iloc[k] if k >= 0 else np.nan)
    t = tr.assign(regime=reg_signal).dropna(subset=["regime"])
    if t.empty:
        return pd.DataFrame(columns=cols)
    out = t.groupby("regime").agg(transactions=("resultat_net", "size"),
                                  taux_gain=("resultat_net", lambda s: float((s > 0).mean())),
                                  resultat_net_total=("resultat_net", "sum")).reset_index()
    return out[cols]
