"""Portefeuille multi-actifs (phase 8) : que donne la stratégie quand on la fait tourner sur plusieurs actifs à la fois ? Aucun appel à Streamlit.

Construction (hypothèses explicites, aucune n'est optimisée) :
* chaque actif est testé SEUL par `engine.backtest`, avec les mêmes hypothèses, sur la MÊME période Test (calculée sur les dates communes à tous les actifs) ;
* le portefeuille alloue le même capital à chaque actif et le rééquilibre chaque jour : son rendement du jour est la MOYENNE des rendements nets des actifs ;
* la référence est le même mélange en achat-conservation (rendement moyen des actifs, même rééquilibrage quotidien) ;
* aucun coût de rééquilibrage du portefeuille n'est ajouté (les coûts de la stratégie sont déjà dans chaque rendement net) : c'est une simplification.
Les actifs d'un même marché sont corrélés : la diversification mesurée ici est celle de ces cinq ETF, pas une propriété générale.
"""
from __future__ import annotations

import math

import pandas as pd

from . import config
from .config import Params
from .engine import backtest, drawdown
from .metrics import dates_separation


def _mesures(ret: pd.Series, p: Params) -> dict[str, float]:
    """Rendement total, annualisé, volatilité, Sharpe et perte maximale d'une série de rendements quotidiens (NaN si incalculable)."""
    nan = float("nan")
    n = len(ret)
    capital = (1.0 + ret).cumprod()
    out = {"Rendement net": float(capital.iloc[-1] - 1.0) if n else nan, "Rendement annualisé": nan, "Volatilité": nan, "Sharpe": nan,
           "Perte maximale": float(drawdown(capital).min()) if n else nan}
    if n >= 2 and capital.iloc[-1] > 0:
        out["Rendement annualisé"] = float(capital.iloc[-1] ** (config.PERIODES_ANNEE / n) - 1.0)
    sd = ret.std(ddof=1) if n >= 2 else nan
    if sd and sd > 0:
        out["Volatilité"] = float(sd * math.sqrt(config.PERIODES_ANNEE))
        rf_j = (1 + p.taux_sans_risque) ** (1 / config.PERIODES_ANNEE) - 1
        out["Sharpe"] = float((ret.mean() - rf_j) / sd * math.sqrt(config.PERIODES_ANNEE))
    return out


def construire(series: dict[str, pd.Series], p: Params) -> dict | None:
    """Portefeuille équipondéré de la stratégie sur la période Test commune. Renvoie None s'il y a moins de deux actifs ou un historique trop court."""
    if len(series) < 2:
        return None
    index = None
    for s in series.values():
        index = s.index if index is None else index.intersection(s.index)
    assert index is not None
    if len(index) < p.fenetre + 50:
        return None
    communes = {t: s.loc[index] for t, s in series.items()}
    try:
        d = dates_separation(index, p.part_reglage)
    except ValueError:
        return None
    rets, bh = {}, {}
    for t, s in communes.items():
        bt = backtest(s, p, debut=d["debut_test"], fin=d["fin_test"])
        if bt.df.empty:
            return None
        rets[t] = bt.df["ret_net"]
        bh[t] = s.pct_change().loc[rets[t].index].fillna(0.0)
    strat = pd.DataFrame(rets)
    achat = pd.DataFrame(bh)
    port, ref = strat.mean(axis=1), achat.mean(axis=1)
    lignes = [{"Ligne": "Portefeuille de la stratégie", **_mesures(port, p)}, {"Ligne": "Portefeuille achat-conservation", **_mesures(ref, p)}]
    lignes += [{"Ligne": f"{t} seul (stratégie)", **_mesures(strat[t], p)} for t in strat.columns]
    expose = pd.DataFrame({t: (backtest(communes[t], p, debut=d["debut_test"], fin=d["fin_test"]).df["exposition"] != 0) for t in strat.columns})
    capital = pd.DataFrame({"Portefeuille de la stratégie": p.capital * (1 + port).cumprod(),
                            "Portefeuille achat-conservation": p.capital * (1 + ref).cumprod()})
    corr = strat.corr()
    n = len(corr)
    corr_moy = float((corr.to_numpy().sum() - n) / (n * (n - 1))) if n > 1 else float("nan")
    return {"tableau": pd.DataFrame(lignes), "capital": capital, "correlation": corr, "correlation_moyenne": corr_moy,
            "rendements": strat, "jours": int(len(port)), "debut": port.index[0], "fin": port.index[-1], "actifs": list(strat.columns),
            "actifs_exposes_moyen": float(expose.sum(axis=1).mean()), "jours_au_moins_un_expose": float((expose.sum(axis=1) > 0).mean()),
            "jours_tous_exposes": float((expose.sum(axis=1) == len(expose.columns)).mean())}


__all__ = ["construire"]
