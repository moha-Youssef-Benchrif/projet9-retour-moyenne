"""Métriques, séparation Réglage/Test, référence simple et optimisation sur le Réglage (étape 4)."""
from __future__ import annotations

import itertools
import math

import numpy as np
import pandas as pd

from . import config
from .config import Params
from .engine import Backtest, backtest, drawdown

NAN = float("nan")


def metriques(bt: Backtest) -> dict:
    """Métriques sur la période du backtest. NaN = impossible à calculer (jamais 0 trompeur)."""
    df, p, tr = bt.df, bt.params, bt.trades
    n = len(df)
    m = {"jours": n, "rendement_total": NAN, "rendement_annualise": NAN, "volatilite_annualisee": NAN,
         "sharpe": NAN, "max_drawdown": NAN, "nb_transactions": int(len(tr)), "taux_gain": NAN,
         "resultat_moyen_par_trade": NAN, "exposition_temps": NAN, "couts_totaux_usd": NAN,
         "rendement_brut_total": NAN}
    if n < 2:
        return m
    net = df["ret_net"]
    m["rendement_total"] = float(df["capital"].iloc[-1] / p.capital - 1)
    m["rendement_brut_total"] = float(df["capital_brut"].iloc[-1] / p.capital - 1)
    growth = df["capital"].iloc[-1] / p.capital
    if growth > 0:
        m["rendement_annualise"] = float(growth ** (config.PERIODES_ANNEE / n) - 1)
    sd = net.std(ddof=1)
    if sd > 0:
        m["volatilite_annualisee"] = float(sd * math.sqrt(config.PERIODES_ANNEE))
        rf_j = (1 + p.taux_sans_risque) ** (1 / config.PERIODES_ANNEE) - 1
        m["sharpe"] = float((net.mean() - rf_j) / sd * math.sqrt(config.PERIODES_ANNEE))
    m["max_drawdown"] = float(drawdown(df["capital"]).min())
    m["exposition_temps"] = float((df["exposition"] != 0).mean())
    m["couts_totaux_usd"] = float(((df["cout"] + df["cout_emprunt"]) * df["capital"].shift(1).fillna(p.capital)).sum())
    if len(tr):
        m["taux_gain"] = float((tr["resultat_net"] > 0).mean())
        m["resultat_moyen_par_trade"] = float(tr["resultat_net"].mean())
    return m


def dates_separation(index: pd.Index, part_reglage: float) -> dict:
    """Découpage CHRONOLOGIQUE (jamais aléatoire). Le Test commence à la barre suivant le Réglage."""
    n = len(index)
    k = int(n * part_reglage)
    if k < 2 or k >= n:
        raise ValueError("Historique trop court pour séparer Réglage et Test")
    return {"debut_reglage": index[0], "fin_reglage": index[k - 1], "debut_test": index[k], "fin_test": index[-1]}


def evaluer_reglage_test(prix: pd.Series, p: Params) -> dict:
    """Backtests Réglage et Test. Le Test est initialisé avec les données antérieures (fenêtres) sans
    compter leurs rendements ni ouvrir de position avant `debut_test`."""
    d = dates_separation(prix.index, p.part_reglage)
    reglage = backtest(prix, p, debut=d["debut_reglage"], fin=d["fin_reglage"])
    test = backtest(prix, p, debut=d["debut_test"], fin=d["fin_test"])
    return {"dates": d, "reglage": reglage, "test": test,
            "m_reglage": metriques(reglage), "m_test": metriques(test)}


def reference_achat_conserve(prix: pd.Series, p: Params, debut: pd.Timestamp | str, fin: pd.Timestamp | str) -> dict:
    """Stratégie de référence : acheter à `debut` et conserver (un seul coût d'entrée, exposition 1x)."""
    s = prix[(prix.index >= pd.Timestamp(debut)) & (prix.index <= pd.Timestamp(fin))]
    if len(s) < 2:
        return {"rendement_total": NAN, "max_drawdown": NAN, "sharpe": NAN}
    r = s.pct_change().fillna(0.0)
    r.iloc[0] = -(p.frais_bps + p.slippage_bps) / 1e4
    cap = p.capital * (1 + r).cumprod()
    sd = r.std(ddof=1)
    rf_j = (1 + p.taux_sans_risque) ** (1 / config.PERIODES_ANNEE) - 1
    return {"rendement_total": float(cap.iloc[-1] / p.capital - 1), "max_drawdown": float(drawdown(cap).min()),
            "sharpe": float((r.mean() - rf_j) / sd * math.sqrt(config.PERIODES_ANNEE)) if sd > 0 else NAN,
            "capital": cap}


GRILLE_DEFAUT = {"fenetre": [10, 20, 40], "seuil_entree": [1.5, 2.0, 2.5], "seuil_sortie": [0.0, 0.5]}


def optimiser_sur_reglage(prix: pd.Series, p: Params, grille: dict | None = None, min_trades: int = 10) -> pd.DataFrame:
    """Grille de paramètres évaluée UNIQUEMENT sur la période Réglage.

    Critère fixé à l'avance : Sharpe net sur le Réglage, avec au moins `min_trades` transactions.
    La fonction coupe elle-même les données à `fin_reglage` : le Test lui est inaccessible.
    """
    grille = grille or GRILLE_DEFAUT
    d = dates_separation(prix.index, p.part_reglage)
    vu = prix[prix.index <= d["fin_reglage"]]
    lignes = []
    for valeurs in itertools.product(*grille.values()):
        kw = dict(zip(grille.keys(), valeurs, strict=True))
        try:
            q = Params(**{**p.dict(), **kw})
            q.valider()
        except AssertionError:
            continue
        m = metriques(backtest(vu, q))
        ok = m["nb_transactions"] >= min_trades and not np.isnan(m["sharpe"])
        lignes.append({**kw, "sharpe_reglage": m["sharpe"], "nb_transactions": m["nb_transactions"],
                       "rendement_reglage": m["rendement_total"], "eligible": ok})
    out = pd.DataFrame(lignes)
    if out.empty:
        return out
    return out.sort_values(["eligible", "sharpe_reglage"], ascending=[False, False]).reset_index(drop=True)
