"""Outils de significativité (phase 1 du plan d'amélioration) : la stratégie fait-elle mieux que le hasard ?

Quatre outils, tous sans Streamlit et reproductibles (graine fixe) :

1. `entrees_au_hasard`      : baseline Monte Carlo « mêmes durées d'exposition, dates au hasard, mêmes coûts ».
2. `bootstrap_blocs`        : intervalle d'incertitude du rendement et du Sharpe par bootstrap par blocs.
3. `walk_forward`           : validation par fenêtres glissantes (réglage sur 5 ans, évaluation sur l'année suivante).
4. `reference_exposition_egale` : achat-conservation réduit à la même part de temps investi.

Ce que ces outils NE font PAS : ils ne prouvent pas qu'une stratégie « marche » et ne disent rien de l'avenir. Ils mesurent si
un résultat historique est distinguable de ce que donnerait du hasard (ou d'un simple pari sur le marché), sur UN actif et UNE période.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from . import config
from .config import Params
from .engine import Backtest, backtest, drawdown
from .metrics import GRILLE_DEFAUT, metriques, reference_achat_conserve

NAN = float("nan")


# ---------------------------------------------------------------------------------------------------- briques communes
def _rf_jour(p: Params) -> float:
    return (1 + p.taux_sans_risque) ** (1 / config.PERIODES_ANNEE) - 1


def _sharpe(net: np.ndarray, p: Params) -> np.ndarray:
    """Sharpe annualisé (même formule que `metrics.metriques`), par ligne si `net` est une matrice. NaN si écart-type nul."""
    net = np.atleast_2d(net)
    sd = net.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = (net.mean(axis=1) - _rf_jour(p)) / sd * math.sqrt(config.PERIODES_ANNEE)
    return np.where(sd > 1e-12, s, NAN)    # seuil numérique : l'écart-type d'une série constante n'est pas toujours exactement 0


def _net(expo: np.ndarray, ret: np.ndarray, p: Params) -> np.ndarray:
    """Rendements nets par ligne : exposition × rendement − turnover × coûts, plafonné à −100 % (moteur identique)."""
    expo = np.atleast_2d(expo)
    turnover = np.abs(np.diff(expo, axis=1, prepend=0.0))   # première barre : |exposition| (entrée depuis le flat)
    cout = turnover * (p.frais_bps + p.slippage_bps) / 1e4
    return np.maximum(expo * ret[None, :] - cout, -1.0)


def _total(net: np.ndarray) -> np.ndarray:
    return np.prod(1.0 + net, axis=1) - 1.0


# ---------------------------------------------------------------------------------------------------- 1. entrées au hasard
@dataclass
class ResultatHasard:
    reel_rendement: float          # rendement net total de la stratégie, recalculé par la même fonction que les tirages
    reel_sharpe: float
    rendements: np.ndarray         # un rendement net par tirage
    sharpes: np.ndarray
    p_rendement: float             # part des tirages au moins aussi bons que le réel (avec correction +1)
    p_sharpe: float
    percentile_rendement: float    # 0-100 : part des tirages STRICTEMENT battus par le réel
    n_transactions: int
    jours_exposes: int
    n_tirages: int
    graine: int


def _placer_segments(rng: np.random.Generator, n: int, durees: np.ndarray) -> np.ndarray:
    """Place les segments `durees` (ordre aléatoire) sans chevauchement, séparés d'au moins 1 barre libre.

    Renvoie pour chaque barre l'indice du segment (−1 si libre). Tirage uniforme des écarts (composition aléatoire).
    """
    k = len(durees)
    libre = n - int(durees.sum()) - (k - 1)               # barres libres à répartir entre k+1 écarts (k−1 écarts ≥ 1 déjà réservés)
    cuts = np.sort(rng.integers(0, libre + 1, size=k))     # k coupes → k+1 écarts de somme `libre`
    ecarts = np.diff(np.concatenate(([0], cuts, [libre])))
    ordre = rng.permutation(k)
    pos = np.full(n, -1, dtype=int)
    t = int(ecarts[0])
    for j, idx in enumerate(ordre):
        d = int(durees[idx])
        pos[t:t + d] = idx
        t += d
        if j < k - 1:
            t += 1 + int(ecarts[j + 1])    # 1 barre libre obligatoire entre deux transactions, plus l'écart tiré
    return pos


def entrees_au_hasard(bt: Backtest, n_tirages: int = 1000, graine: int = 0) -> ResultatHasard | None:
    """Compare la stratégie à des entrées placées au hasard, à durées d'exposition et sens identiques.

    Hypothèse nulle : « le choix des DATES d'entrée (après un écart extrême) n'apporte rien : une stratégie qui détient le même nombre de
    transactions, de mêmes durées et de mêmes coûts, mais à des dates tirées au hasard, ferait aussi bien ». Le rendement propre de l'actif
    (la tendance haussière de SPY par exemple) est donc neutralisé : il profite autant au réel qu'aux tirages.
    Renvoie None s'il n'y a aucune transaction ou si les segments ne tiennent pas dans la période.
    """
    df, tr, p = bt.df, bt.trades, bt.params
    if df.empty or tr.empty:
        return None
    n = len(df)
    durees = tr["jours"].to_numpy(dtype=int)
    sens = np.where(tr["sens"].to_numpy() == "long", 1.0, -1.0) * p.levier
    k = len(durees)
    if int(durees.sum()) + (k - 1) > n:
        return None
    ret = df["ret_actif"].to_numpy(dtype=float)
    rng = np.random.default_rng(graine)
    expo = np.zeros((n_tirages, n))
    for s in range(n_tirages):
        pos = _placer_segments(rng, n, durees)
        masque = pos >= 0
        expo[s, masque] = sens[pos[masque]]
    net = _net(expo, ret, p)
    rend, shp = _total(net), _sharpe(net, p)
    reel_net = _net(df["exposition"].to_numpy(dtype=float), ret, p)
    reel_r, reel_s = float(_total(reel_net)[0]), float(_sharpe(reel_net, p)[0])
    p_r = (1 + int((rend >= reel_r).sum())) / (n_tirages + 1)
    ok = ~np.isnan(shp)
    p_s = (1 + int((shp[ok] >= reel_s).sum())) / (int(ok.sum()) + 1) if not math.isnan(reel_s) else NAN
    return ResultatHasard(reel_r, reel_s, rend, shp, p_r, p_s, float((rend < reel_r).mean() * 100), k,
                          int((df["exposition"] != 0).sum()), n_tirages, graine)


# ---------------------------------------------------------------------------------------------------- 2. bootstrap par blocs
@dataclass
class ResultatBootstrap:
    rendement: tuple[float, float, float]   # (borne basse, médiane, borne haute) de l'intervalle à 90 %
    sharpe: tuple[float, float, float]
    p_sharpe_non_positif: float             # part des rééchantillons dont le Sharpe est ≤ 0
    sharpes: np.ndarray
    bloc: int
    n_tirages: int
    graine: int


def bootstrap_blocs(net: pd.Series, p: Params, bloc: int = 20, n_tirages: int = 2000, graine: int = 0) -> ResultatBootstrap | None:
    """Intervalle à 90 % du rendement total et du Sharpe, par bootstrap par blocs mobiles de `bloc` jours.

    Les blocs conservent l'autocorrélation locale (un bootstrap jour par jour la détruirait et sous-estimerait l'incertitude).
    La longueur de bloc est une hypothèse saisie. L'intervalle mesure l'incertitude d'ÉCHANTILLONNAGE de cette stratégie sur cette
    période ; il ne couvre ni le risque de modèle ni le choix des paramètres.
    """
    r = net.dropna().to_numpy(dtype=float)
    n = len(r)
    if n < max(2 * bloc, 30):
        return None
    rng = np.random.default_rng(graine)
    nb = math.ceil(n / bloc)
    debuts = rng.integers(0, n - bloc + 1, size=(n_tirages, nb))
    idx = (debuts[:, :, None] + np.arange(bloc)[None, None, :]).reshape(n_tirages, nb * bloc)[:, :n]
    ech = r[idx]
    rend, shp = _total(ech), _sharpe(ech, p)
    def q(a: np.ndarray) -> tuple[float, float, float]:
        bas, med, haut = (float(x) for x in np.nanpercentile(a, [5, 50, 95]))
        return bas, med, haut

    ok = shp[~np.isnan(shp)]
    return ResultatBootstrap(q(rend), q(shp) if len(ok) else (NAN, NAN, NAN),
                             float((ok <= 0).mean()) if len(ok) else NAN, shp, bloc, n_tirages, graine)


# ---------------------------------------------------------------------------------------------------- 3. walk-forward
def walk_forward(prix: pd.Series, p: Params, train: int = 1260, test: int = 252, grille: dict | None = None,
                 min_trades: int = 10) -> tuple[pd.DataFrame, dict]:
    """Validation par fenêtres glissantes : on règle sur `train` barres, on évalue sur les `test` barres suivantes, puis on avance de `test`.

    Pour chaque fenêtre : (a) réglage choisi sur la fenêtre d'entraînement SEULE (critère : Sharpe net, au moins `min_trades` transactions),
    (b) évaluation hors échantillon avec ce réglage, (c) évaluation avec les réglages fixes `p`, (d) achat-conservation.
    Si aucun réglage n'est éligible, on retombe sur `p` (colonne « repli »). Renvoie (tableau par fenêtre, synthèse chaînée).
    """
    grille = grille or GRILLE_DEFAUT
    prix = prix.sort_index().dropna()
    n = len(prix)
    lignes: list[dict[str, Any]] = []
    chaine: dict[str, list[pd.Series]] = {"opt": [], "fixe": []}
    debuts = list(range(0, n - train - test + 1, test))
    if not debuts:
        return pd.DataFrame(), {}
    import itertools
    for w, i in enumerate(debuts, start=1):
        tr_deb, tr_fin = prix.index[i], prix.index[i + train - 1]
        te_deb, te_fin = prix.index[i + train], prix.index[i + train + test - 1]
        vu = prix.iloc[i:i + train]
        meilleur: Params | None = None
        m_best: dict[str, Any] | None = None
        for valeurs in itertools.product(*grille.values()):
            kw = dict(zip(grille.keys(), valeurs, strict=True))
            try:
                q = Params(**{**p.dict(), **kw})
                q.valider()
            except AssertionError:
                continue
            m = metriques(backtest(vu, q))
            if m["nb_transactions"] >= min_trades and not math.isnan(m["sharpe"]) and (m_best is None or m["sharpe"] > m_best["sharpe"]):
                meilleur, m_best = q, m
        repli = meilleur is None
        q_opt = p if meilleur is None else meilleur
        donnees = prix[prix.index <= te_fin]            # l'historique antérieur n'initialise que les fenêtres glissantes
        bt_opt = backtest(donnees, q_opt, debut=te_deb, fin=te_fin)
        bt_fix = backtest(donnees, p, debut=te_deb, fin=te_fin)
        m_opt, m_fix = metriques(bt_opt), metriques(bt_fix)
        bh = reference_achat_conserve(prix, p, te_deb, te_fin)
        chaine["opt"].append(bt_opt.df["ret_net"])
        chaine["fixe"].append(bt_fix.df["ret_net"])
        lignes.append({"Fenêtre": w, "Entraînement": f"{tr_deb.date()} → {tr_fin.date()}", "Test": f"{te_deb.date()} → {te_fin.date()}",
                       "fenetre": q_opt.fenetre, "seuil_entree": q_opt.seuil_entree, "seuil_sortie": q_opt.seuil_sortie, "repli": repli,
                       "sharpe_train": NAN if m_best is None else m_best["sharpe"], "transactions": m_opt["nb_transactions"],
                       "rendement_opt": m_opt["rendement_total"], "rendement_fixe": m_fix["rendement_total"],
                       "rendement_bh": bh["rendement_total"], "drawdown_opt": m_opt["max_drawdown"]})
    tab = pd.DataFrame(lignes)
    bh_global = reference_achat_conserve(prix, p, prix.index[debuts[0] + train], prix.index[debuts[-1] + train + test - 1])

    def agreger(series: list[pd.Series]) -> dict:
        s = pd.concat(series)
        cap = (1 + s).cumprod()
        return {"rendement": float(cap.iloc[-1] - 1), "sharpe": float(_sharpe(s.to_numpy(), p)[0]),
                "max_drawdown": float(drawdown(cap).min()), "serie": cap}

    synth = {"opt": agreger(chaine["opt"]), "fixe": agreger(chaine["fixe"]), "bh": bh_global,
             "n_fenetres": len(tab), "train": train, "test": test,
             "fenetres_gagnantes_vs_bh": int((tab["rendement_opt"] > tab["rendement_bh"]).sum()),
             "fenetres_positives": int((tab["rendement_opt"] > 0).sum()),
             "reglages_distincts": int(tab[["fenetre", "seuil_entree", "seuil_sortie"]].drop_duplicates().shape[0]),
             "replis": int(tab["repli"].sum())}
    return tab, synth


# ---------------------------------------------------------------------------------------------------- 4. exposition égale
def reference_exposition_egale(bt: Backtest) -> dict:
    """Achat-conservation réduit à la MÊME part de temps investi (le reste en liquidités à 0 %, comme dans le moteur).

    Fraction `w` = part des jours exposés ; chaque jour, w × rendement de l'actif, sans coût de rééquilibrage (hypothèse favorable à la
    référence). Donne aussi le rendement moyen par jour exposé de la stratégie et celui d'un jour quelconque de l'actif.
    """
    df, p = bt.df, bt.params
    if len(df) < 2:
        return {}
    expo_j = df["exposition"] != 0
    w = float(expo_j.mean())
    ret = df["ret_actif"].to_numpy(dtype=float)
    net = w * ret
    cap = np.cumprod(1.0 + net)
    jours_exp = df.loc[expo_j]
    return {"fraction": w, "rendement": float(cap[-1] - 1), "sharpe": float(_sharpe(net, p)[0]),
            "max_drawdown": float(drawdown(pd.Series(cap)).min()),
            "jour_expose_strategie": float(jours_exp["ret_net"].mean()) if len(jours_exp) else NAN,
            "jour_expose_actif": float(jours_exp["ret_actif"].mean()) if len(jours_exp) else NAN,
            "jour_quelconque_actif": float(df["ret_actif"].mean())}
