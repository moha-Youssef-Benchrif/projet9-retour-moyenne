"""Coût d'exécution qui dépend de la volatilité (phase 9). Aucun appel à Streamlit.

Le modèle de base applique un coût FIXE par unité échangée (frais + slippage en points de base). Or le coût réel d'un ordre monte quand le marché s'agite :
c'est justement quand le z-score est extrême que la volatilité est élevée. Ce module ajoute un coût variable :

    coût du jour t (bps par unité échangée) = frais + slippage de base + facteur × volatilité quotidienne connue à t−1 (en bps)

La volatilité est l'écart-type des rendements quotidiens sur `config.VOL_FENETRE` jours, décalé d'une barre : un ordre passé à t n'utilise que ce qui est connu à t−1.
Le FACTEUR est un scénario, jamais une mesure : aucune donnée d'écart acheteur-vendeur ou de carnet d'ordres n'est dans le projet. Les positions ne changent pas
(elles ne dépendent pas du coût) : seul le prix payé à chaque échange change, comme dans `robustesse.courbe_cout`. Avec un facteur 0, on retrouve exactement le résultat de base.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from . import config
from .engine import Backtest
from .portefeuille import mesures

FACTEURS = (0.0, 0.02, 0.05, 0.10, 0.20)


def volatilite_connue(prix: pd.Series) -> pd.Series:
    """Volatilité quotidienne glissante, décalée d'une barre (connue à la clôture précédente). NaN pendant l'échauffement."""
    return prix.pct_change().rolling(config.VOL_FENETRE, min_periods=config.VOL_FENETRE).std(ddof=1).shift(1)


def net_cout_variable(bt: Backtest, prix: pd.Series, facteur: float) -> tuple[pd.Series, float]:
    """Rendement net quotidien avec coût variable, et coût moyen payé par unité échangée (bps). Volatilité indisponible : supplément nul (compté par l'appelant)."""
    p = bt.params
    d = bt.df
    sigma = volatilite_connue(prix).reindex(d.index)
    supplement_bps = (facteur * sigma * 1e4).fillna(0.0)
    cout_bps = p.frais_bps + p.slippage_bps + supplement_bps
    net = (d["ret_brut"] - d["turnover"] * cout_bps / 1e4 - d["cout_emprunt"]).clip(lower=-1.0)
    echange = float(d["turnover"].sum())
    moyen = float((d["turnover"] * cout_bps).sum() / echange) if echange > 0 else float("nan")
    return net, moyen


def comparer_facteurs(bt: Backtest, prix: pd.Series, facteurs: Sequence[float] = FACTEURS) -> pd.DataFrame:
    """Une ligne par facteur : coût moyen payé, rendement net, Sharpe, perte maximale sur la période de `bt`. Vide si le backtest est vide."""
    if bt.df.empty:
        return pd.DataFrame(columns=["Facteur de volatilité", "Coût moyen (bps)", "Rendement net", "Sharpe", "Perte maximale"])
    lignes = []
    for f in facteurs:
        net, moyen = net_cout_variable(bt, prix, float(f))
        m = mesures(net, bt.params)
        lignes.append({"Facteur de volatilité": float(f), "Coût moyen (bps)": moyen, "Rendement net": m["Rendement net"],
                       "Sharpe": m["Sharpe"], "Perte maximale": m["Perte maximale"]})
    return pd.DataFrame(lignes)


def volatilite_aux_echanges(bt: Backtest, prix: pd.Series) -> dict[str, float]:
    """Volatilité quotidienne (en %) les jours d'échange, comparée à celle de tous les jours du Test : les ordres tombent-ils dans les périodes agitées ?"""
    sigma = volatilite_connue(prix).reindex(bt.df.index)
    jours = bt.df["turnover"] > 0
    if not jours.any() or sigma.dropna().empty:
        return {"aux_echanges": float("nan"), "tous_jours": float("nan")}
    return {"aux_echanges": float(np.nanmean(sigma[jours]) * 100), "tous_jours": float(sigma.mean() * 100)}


__all__ = ["FACTEURS", "comparer_facteurs", "net_cout_variable", "volatilite_aux_echanges", "volatilite_connue"]
