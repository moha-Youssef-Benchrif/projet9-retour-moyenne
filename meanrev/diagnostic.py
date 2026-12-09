"""Diagnostic du retour à la moyenne, taille de position et paires (phase 3 du plan d'amélioration). Aucun appel à Streamlit.

Question posée : la série de prix de cet actif revient-elle réellement vers sa moyenne, et la stratégie en tire-t-elle parti ?

1. `hurst`, `adf`, `demi_vie_ou`, `diagnostic_actif`, `tableau_diagnostic` : trois mesures DESCRIPTIVES de la mémoire d'une série de prix.
2. `etude_evenements`  : que fait le prix dans les jours qui suivent un franchissement du seuil d'entrée ? (le « signal » isolé de toute règle de sortie)
3. `comparer_tailles`  : taille fixe contre cible de volatilité (taille fixée à l'entrée, voir `engine.tailles_positions`).
4. `paire`, `balayage_paires`, `portage_paire` : extension à deux actifs (écart de prix entre deux ETF) ; elle complète la stratégie sur un actif, ne la remplace pas.

Ce que ces outils NE font PAS : ils ne choisissent aucun paramètre (ni la fenêtre, ni le seuil, ni la taille). Un diagnostic décrit le passé ;
une série « stationnaire » hier peut ne plus l'être demain. Les trois mesures sont des estimations bruitées : on leur associe un repère
(intervalle sous marche aléatoire, valeur critique) pour savoir si l'écart observé dépasse le bruit.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

from . import config
from .config import Params
from .engine import Backtest, backtest, drawdown, indicateurs
from .metrics import dates_separation, metriques
from .statistiques import entrees_au_hasard

NAN = float("nan")
LAGS_HURST = np.unique(np.round(np.geomspace(2, 100, 20)).astype(int))   # horizons (en jours) sur lesquels on mesure la dispersion des variations
HORIZONS_EVENEMENT = [1, 2, 3, 5, 10, 15, 20]
CIBLES_VOL = [0.0, 5.0, 10.0, 15.0, 20.0]                                # % annualisé ; 0 = taille fixe
MIN_OBS = 250                                                            # en dessous, aucun diagnostic (trop bruité)

# Valeurs critiques asymptotiques de MacKinnon (2010) : cv(T) = b0 + b1/T + b2/T² + b3/T³, cas « avec constante ».
# Recopiées à la main (statsmodels n'est volontairement pas une dépendance) ; leur justesse est vérifiée par simulation dans les tests
# (taux de rejet sous marche aléatoire ≈ niveau nominal).
_CV_ADF = {0.01: (-3.43035, -6.5393, -16.786, -79.433), 0.05: (-2.86154, -2.8903, -4.234, -40.040), 0.10: (-2.56677, -1.5384, -2.809, 0.0)}
_CV_EG2 = {0.01: (-3.89644, -10.9519, -22.527, 0.0), 0.05: (-3.33613, -6.1101, -6.823, 0.0), 0.10: (-3.04445, -4.2412, -2.720, 0.0)}


def valeur_critique(niveau: float, n: int, engle_granger: bool = False) -> float:
    b = (_CV_EG2 if engle_granger else _CV_ADF)[niveau]
    return b[0] + b[1] / n + b[2] / n ** 2 + b[3] / n ** 3


# ---------------------------------------------------------------------------------------------------- 1. mesures de mémoire
def _logprix(s: pd.Series) -> np.ndarray:
    s = s.dropna()
    return np.log(s[s > 0].to_numpy(dtype=float))


def _hurst_x(x: np.ndarray, lags: np.ndarray = LAGS_HURST) -> float:
    lags = lags[lags < len(x) // 4]
    if len(lags) < 5:
        return NAN
    sd = np.array([np.std(x[k:] - x[:-k], ddof=1) for k in lags])
    ok = sd > 0
    if ok.sum() < 5:
        return NAN
    return float(np.polyfit(np.log(lags[ok]), np.log(sd[ok]), 1)[0])


def hurst(prix: pd.Series, n_perm: int = 200, graine: int = 0) -> dict:
    """Exposant de Hurst par la dispersion des variations de log-prix : sd(x_{t+k} − x_t) ∝ k^H.

    H = 0,5 : marche aléatoire ; H < 0,5 : les mouvements se compensent (retour à la moyenne) ; H > 0,5 : ils se prolongent (tendance).
    Repère : intervalle à 95 % de H obtenu en MÉLANGEANT les rendements journaliers (même distribution, mémoire détruite).
    """
    x = _logprix(prix)
    if len(x) < MIN_OBS:
        return {"h": NAN, "bas": NAN, "haut": NAN, "n": len(x)}
    h = _hurst_x(x)
    inc = np.diff(x)
    rng = np.random.default_rng(graine)
    hs = np.array([_hurst_x(np.concatenate(([0.0], np.cumsum(rng.permutation(inc))))) for _ in range(n_perm)])
    hs = hs[~np.isnan(hs)]
    bas, haut = (float(np.quantile(hs, 0.025)), float(np.quantile(hs, 0.975))) if len(hs) else (NAN, NAN)
    return {"h": h, "bas": bas, "haut": haut, "n": len(x)}


def _mco(y: np.ndarray, X: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Moindres carrés ordinaires : coefficients, erreurs types, somme des carrés des résidus."""
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    ssr = float(res @ res)
    dof = len(y) - X.shape[1]
    if dof <= 0:
        return beta, np.full(X.shape[1], NAN), ssr
    s2 = ssr / dof
    try:
        cov = s2 * np.linalg.inv(X.T @ X)
    except np.linalg.LinAlgError:
        return beta, np.full(X.shape[1], NAN), ssr
    return beta, np.sqrt(np.diag(cov)), ssr


def _design_adf(x: np.ndarray, k: int, debut: int) -> tuple[np.ndarray, np.ndarray]:
    """Δx_t = c + γ x_{t-1} + Σ_{i=1..k} φ_i Δx_{t-i} + ε_t, pour t ≥ debut."""
    dx = np.diff(x)                                   # dx[j] = x[j+1] - x[j]
    t = np.arange(debut, len(x))                      # indices de x pour lesquels on observe Δx_t
    y = dx[t - 1]
    cols = [np.ones(len(t)), x[t - 1]] + [dx[t - 1 - i] for i in range(1, k + 1)]
    return y, np.column_stack(cols)


def adf(x: Any, niveau: float = 0.05, engle_granger: bool = False, maxlag: int | None = None) -> dict[str, Any]:
    """Test de Dickey-Fuller augmenté (avec constante) : H0 = racine unitaire (la série ne revient pas à une moyenne).

    Nombre de retards choisi par le critère d'Akaike (jusqu'à `maxlag`, règle de Schwert par défaut). Rejeter H0 = la statistique est
    PLUS NÉGATIVE que la valeur critique. Ne pas rejeter ne prouve pas la marche aléatoire : le test manque de puissance.
    `engle_granger` : valeurs critiques pour des résidus de régression entre deux séries (cointégration, 2 variables).
    """
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    if n < MIN_OBS:
        return {"stat": NAN, "n": n, "retards": 0, "cv": NAN, "rejet": None, "gamma": NAN, "niveau": niveau}
    if maxlag is None:
        maxlag = min(int(math.ceil(12 * (n / 100) ** 0.25)), 20)
    debut = maxlag + 1
    meilleur, k_opt = None, 0
    for k in range(maxlag + 1):
        y, X = _design_adf(x, k, debut)
        _, _, ssr = _mco(y, X)
        aic = len(y) * math.log(ssr / len(y)) + 2 * (k + 2)
        if meilleur is None or aic < meilleur:
            meilleur, k_opt = aic, k
    y, X = _design_adf(x, k_opt, k_opt + 1)          # ré-estimation avec l'échantillon maximal pour le retard retenu
    b, se, _ = _mco(y, X)
    stat = float(b[1] / se[1]) if se[1] > 0 else NAN
    nobs = len(y)
    cv = valeur_critique(niveau, nobs, engle_granger)
    return {"stat": stat, "n": nobs, "retards": k_opt, "cv": cv, "rejet": (stat < cv) if not math.isnan(stat) else None,
            "gamma": float(b[1]), "niveau": niveau,
            "cv_1": valeur_critique(0.01, nobs, engle_granger), "cv_10": valeur_critique(0.10, nobs, engle_granger)}


def demi_vie_ou(x: Any) -> dict[str, Any]:
    """Demi-vie d'un processus d'Ornstein-Uhlenbeck ajusté par x_t − x_{t-1} = a + b·x_{t-1} + ε : φ = 1 + b, demi-vie = ln 2 / (−ln φ).

    Définie seulement si 0 < φ < 1 (la série est ramenée vers sa moyenne). Sinon (φ ≥ 1) : aucun retour à la moyenne dans l'échantillon.
    Renvoie la demi-vie en jours, le coefficient φ et la statistique t de b (sans retards ni correction : indicative).
    """
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    if len(x) < MIN_OBS:
        return {"jours": NAN, "phi": NAN, "t": NAN, "definie": False}
    y = np.diff(x)
    X = np.column_stack([np.ones(len(y)), x[:-1]])
    b, se, _ = _mco(y, X)
    phi = 1.0 + float(b[1])
    definie = 0.0 < phi < 1.0
    return {"jours": (math.log(2) / -math.log(phi)) if definie else NAN, "phi": phi,
            "t": float(b[1] / se[1]) if se[1] > 0 else NAN, "definie": definie}


# ---------------------------------------------------------------------------------------------------- 2. étude d'événements
def etude_evenements(prix: pd.Series, p: Params, debut: pd.Timestamp | str, fin: pd.Timestamp | str, horizons: Sequence[int] | None = None) -> pd.DataFrame:
    """Rendement moyen de l'actif h jours après un franchissement du seuil d'entrée, moins le rendement moyen de TOUS les jours.

    Le signal est celui de la stratégie (z sur `p.fenetre` jours, franchissement de ± `p.seuil_entree`), mais sans règle de sortie ni coût :
    on isole l'information contenue dans le signal. Un excès positif après z ≤ −seuil (et négatif après z ≥ +seuil) est la signature d'un
    retour à la moyenne. Pour ne pas compter plusieurs fois le même épisode, les événements sont espacés d'au moins h jours (sélection gloutonne) ;
    la statistique t est calculée sur ces événements espacés. Seules les observations de [debut, fin] sont utilisées (l'historique antérieur
    sert uniquement à calculer z).
    """
    horizons = horizons or HORIZONS_EVENEMENT
    prix = prix.dropna()
    z = indicateurs(prix, p.fenetre, p.seuil_entree)["z"]
    s, e = pd.Timestamp(debut), pd.Timestamp(fin)
    dans = (prix.index >= s) & (prix.index <= e)
    bas = ((z <= -p.seuil_entree) & (z.shift(1) > -p.seuil_entree)).to_numpy() & dans
    haut = ((z >= p.seuil_entree) & (z.shift(1) < p.seuil_entree)).to_numpy() & dans
    pos_fin = int(prix.index.searchsorted(e, side="right")) - 1       # dernière barre de la période
    lp = np.log(prix.to_numpy(dtype=float))
    idx = np.flatnonzero(dans)
    lignes = []
    for h in horizons:
        fwd = np.full(len(prix), np.nan)
        fwd[:-h] = np.exp(lp[h:] - lp[:-h]) - 1
        fwd[np.arange(len(prix)) + h > pos_fin] = np.nan              # l'horizon ne doit pas dépasser la période évaluée
        base = float(np.nanmean(fwd[idx])) if len(idx) else NAN
        ligne = {"Horizon (jours)": h, "Moyenne de tous les jours": base}
        for nom, masque in (("bas", bas), ("haut", haut)):
            ev = np.flatnonzero(masque & ~np.isnan(fwd))
            gardes, dernier = [], -10 ** 9
            for i in ev:
                if i - dernier >= h:
                    gardes.append(i)
                    dernier = int(i)
            exc = fwd[gardes] - base if gardes else np.array([])
            m = float(exc.mean()) if len(exc) else NAN
            t = float(m / (exc.std(ddof=1) / math.sqrt(len(exc)))) if len(exc) > 2 and exc.std(ddof=1) > 0 else NAN
            ligne.update({f"Excès après z {'≤ −' if nom == 'bas' else '≥ +'}seuil": m, f"n ({nom})": len(gardes), f"t ({nom})": t})
        lignes.append(ligne)
    return pd.DataFrame(lignes)


# ---------------------------------------------------------------------------------------------------- 3. diagnostic par actif
def diagnostic_actif(prix: pd.Series, n_perm: int = 200) -> dict:
    """Hurst, ADF et demi-vie sur la série de prix fournie (une période)."""
    x = _logprix(prix)
    h = hurst(prix, n_perm)
    a = adf(x)
    d = demi_vie_ou(x)
    return {"jours": len(x), "hurst": h["h"], "hurst_bas": h["bas"], "hurst_haut": h["haut"], "adf": a["stat"], "adf_cv": a["cv"],
            "adf_rejet": a["rejet"], "adf_retards": a["retards"], "demi_vie": d["jours"], "phi": d["phi"], "demi_vie_definie": d["definie"]}


def tableau_diagnostic(series: dict[str, pd.Series], p: Params, n_perm: int = 200) -> pd.DataFrame:
    """Une ligne par actif et par période (Réglage, Test, Toute la période) : trois diagnostics, excès après signal et résultat de la stratégie."""
    lignes = []
    for t, s in series.items():
        s = s.dropna()
        if len(s) < max(MIN_OBS * 2, 5 * p.fenetre):
            continue
        try:
            d = dates_separation(s.index, p.part_reglage)
        except ValueError:
            continue
        periodes = [("Réglage", d["debut_reglage"], d["fin_reglage"]), ("Test", d["debut_test"], d["fin_test"]),
                    ("Toute la période", s.index[0], s.index[-1])]
        for nom, a, b in periodes:
            tranche = s[(s.index >= a) & (s.index <= b)]
            if len(tranche) < MIN_OBS:
                continue
            g = diagnostic_actif(tranche, n_perm)
            ev = etude_evenements(s, p, a, b, horizons=[10])
            strat = NAN
            if nom != "Toute la période":
                bt = backtest(s, p, debut=a, fin=b)
                strat = metriques(bt)["rendement_total"]
            colonne_bas = [c for c in ev.columns if c.startswith("Excès après z ≤")][0]
            lignes.append({"Actif": t, "Période": nom, "Début": str(tranche.index[0].date()), "Fin": str(tranche.index[-1].date()), "Jours": g["jours"],
                           "Hurst": g["hurst"], "Hurst bas": g["hurst_bas"], "Hurst haut": g["hurst_haut"],
                           "ADF": g["adf"], "ADF seuil 5 %": g["adf_cv"], "Stationnaire (ADF 5 %)": g["adf_rejet"],
                           "Demi-vie (jours)": g["demi_vie"], "φ": g["phi"],
                           "Excès à 10 j après signal": float(ev[colonne_bas].iloc[0]), "n signaux": int(ev["n (bas)"].iloc[0]),
                           "t signal": float(ev["t (bas)"].iloc[0]),
                           "Rendement net stratégie": strat,
                           "Achat-conservation": float(tranche.iloc[-1] / tranche.iloc[0] - 1)})
    return pd.DataFrame(lignes)


# ---------------------------------------------------------------------------------------------------- 4. taille de position
def comparer_tailles(prix: pd.Series, p: Params, cibles: Sequence[float] | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Taille fixe (cible 0) et cibles de volatilité, sur le Réglage et sur le Test. Renvoie le tableau et les courbes de capital du Test."""
    cibles = CIBLES_VOL if cibles is None else cibles
    d = dates_separation(prix.index, p.part_reglage)
    lignes, courbes = [], {}
    for c in cibles:
        q = Params(**{**p.dict(), "cible_vol_pct": float(c)})
        for nom, a, b in (("Réglage", d["debut_reglage"], d["fin_reglage"]), ("Test", d["debut_test"], d["fin_test"])):
            bt = backtest(prix, q, debut=a, fin=b)
            m = metriques(bt)
            expo = bt.df["exposition"].abs() if not bt.df.empty else pd.Series(dtype=float)
            ouvert = expo[expo > 0]
            lignes.append({"Taille": "fixe" if c == 0 else f"cible {c:g} %", "Cible (%)": float(c), "Période": nom,
                           "Rendement net": m["rendement_total"], "Volatilité": m["volatilite_annualisee"], "Sharpe": m["sharpe"],
                           "Perte maximale": m["max_drawdown"], "Transactions": m["nb_transactions"],
                           "Taille moyenne en position": float(ouvert.mean()) if len(ouvert) else NAN,
                           "Taille minimale": float(ouvert.min()) if len(ouvert) else NAN})
            if nom == "Test" and not bt.df.empty:
                courbes["fixe" if c == 0 else f"cible {c:g} %"] = bt.df["capital"]
    return pd.DataFrame(lignes), courbes


# ---------------------------------------------------------------------------------------------------- 5. paires
def _aligner(a: pd.Series, b: pd.Series) -> pd.DataFrame:
    df = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner").dropna()
    return df[(df["a"] > 0) & (df["b"] > 0)]


def paire(a: pd.Series, b: pd.Series, p: Params) -> dict | None:
    """Écart de prix entre deux actifs : s_t = log A_t − β·log B_t, avec β estimé par régression sur le RÉGLAGE uniquement.

    Diagnostics (descriptifs) : Engle-Granger sur le Réglage (β estimé : valeurs critiques spéciales), test de Dickey-Fuller augmenté
    HORS ÉCHANTILLON sur le Test avec le même β (non réestimé), demi-vie dans chaque période, et β réestimé sur le Test pour mesurer sa dérive.
    """
    df = _aligner(a, b)
    if len(df) < MIN_OBS * 2:
        return None
    try:
        d = dates_separation(df.index, p.part_reglage)
    except ValueError:
        return None
    la, lb = np.log(df["a"].to_numpy()), np.log(df["b"].to_numpy())
    reg = (df.index >= d["debut_reglage"]) & (df.index <= d["fin_reglage"])
    tst = (df.index >= d["debut_test"]) & (df.index <= d["fin_test"])
    X = np.column_stack([np.ones(reg.sum()), lb[reg]])
    coef, *_ = np.linalg.lstsq(X, la[reg], rcond=None)
    beta = float(coef[1])
    spread = pd.Series(la - beta * lb, index=df.index)
    Xt = np.column_stack([np.ones(tst.sum()), lb[tst]])
    coef_t, *_ = np.linalg.lstsq(Xt, la[tst], rcond=None)
    eg = adf(spread[reg].to_numpy(), engle_granger=True)
    oos = adf(spread[tst].to_numpy())
    return {"dates": d, "beta": beta, "beta_test": float(coef_t[1]), "spread": spread, "pseudo_prix": np.exp(spread),
            "eg_reglage": eg, "adf_test": oos, "demi_vie_reglage": demi_vie_ou(spread[reg].to_numpy()),
            "demi_vie_test": demi_vie_ou(spread[tst].to_numpy()), "correlation_rendements": float(df["a"].pct_change().corr(df["b"].pct_change())),
            "n": len(df)}


def balayage_paires(series: dict[str, pd.Series], p: Params) -> pd.DataFrame:
    """Toutes les paires de l'univers : cointégration au sens d'Engle-Granger sur le Réglage, puis stationnarité de l'écart sur le Test.

    Plusieurs paires sont testées : à 5 %, on en attend ≈ 1 sur 20 « cointégrée » par simple hasard. Une paire retenue sur le Réglage n'est
    intéressante que si l'écart reste stationnaire sur le Test (colonne « Tient hors échantillon »).
    """
    noms = sorted(series)
    lignes = []
    for i, x in enumerate(noms):
        for y in noms[i + 1:]:
            r = paire(series[x], series[y], p)
            if r is None:
                continue
            lignes.append({"Paire": f"{x} / {y}", "β (Réglage)": r["beta"], "β (Test)": r["beta_test"],
                           "EG Réglage": r["eg_reglage"]["stat"], "EG seuil 5 %": r["eg_reglage"]["cv"],
                           "Cointégrée (Réglage)": r["eg_reglage"]["rejet"],
                           "ADF Test": r["adf_test"]["stat"], "ADF seuil 5 %": r["adf_test"]["cv"],
                           "Tient hors échantillon": r["adf_test"]["rejet"],
                           "Demi-vie Réglage (j)": r["demi_vie_reglage"]["jours"], "Demi-vie Test (j)": r["demi_vie_test"]["jours"]})
    return pd.DataFrame(lignes)


def _appliquer_portage(bt: Backtest, taux_pct: float, beta: float) -> Backtest:
    """Coût d'emprunt de la jambe vendue d'une paire : poids β quand on achète l'écart (jambe B vendue), 1 quand on le vend (jambe A vendue).

    Débité chaque barre au taux annuel / 252, en plus des coûts de transaction. Valeur de SCÉNARIO : aucun taux réel n'est mesuré ici.
    """
    if bt.df.empty or taux_pct <= 0:
        return bt
    df = bt.df.copy()
    expo = df["exposition"]
    poids = np.where(expo > 0, abs(beta), 1.0)
    charge = expo.abs() * poids * (taux_pct / 100.0) / config.PERIODES_ANNEE
    df["cout_emprunt"] = charge
    df["ret_net"] = (df["ret_brut"] - df["cout"] - charge).clip(lower=-1.0)
    df["capital"] = bt.params.capital * (1.0 + df["ret_net"]).cumprod()
    df["drawdown"] = drawdown(df["capital"])
    return Backtest(df, bt.trades, bt.params, bt.avertissements)


def portage_paire(pr: dict, p: Params, taux: Sequence[float] | None = None, n_tirages: int = 500) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Stratégie de retour à la moyenne sur l'écart de la paire, évaluée sur le Test, pour plusieurs coûts d'emprunt de la jambe vendue.

    Le « pseudo-prix » exp(s_t) = A / B^β passe dans le MÊME moteur causal, en long/short (acheter l'écart = acheter A et vendre β de B).
    Approximation : le rendement du pseudo-prix vaut r_A − β·r_B au second ordre près ; capital de référence = valeur de la jambe longue ;
    les coûts de transaction sont multipliés par (1 + |β|) car deux jambes sont échangées. Aucun appel de marge ni dividende de la jambe vendue.
    """
    taux = [0.0, 1.0, 2.0, 5.0] if taux is None else taux
    facteur = 1.0 + abs(pr["beta"])
    q = Params(**{**p.dict(), "mode": "long_short", "execution": "cloture", "cout_emprunt_pct": 0.0, "cible_vol_pct": 0.0,
                  "frais_bps": p.frais_bps * facteur, "slippage_bps": p.slippage_bps * facteur})
    d = pr["dates"]
    base = backtest(pr["pseudo_prix"], q, debut=d["debut_test"], fin=d["fin_test"])
    lignes, hasard = [], None
    for r in taux:
        bt = _appliquer_portage(base, r, pr["beta"])
        m = metriques(bt)
        lignes.append({"Coût d'emprunt (% par an)": float(r), "Rendement net": m["rendement_total"], "Sharpe": m["sharpe"],
                       "Perte maximale": m["max_drawdown"], "Transactions": m["nb_transactions"],
                       "Temps exposé (%)": m["exposition_temps"] * 100 if m["exposition_temps"] == m["exposition_temps"] else NAN})
    h = entrees_au_hasard(base, n_tirages) if not base.trades.empty else None
    if h is not None:
        hasard = {"p_rendement": h.p_rendement, "p_sharpe": h.p_sharpe, "n_tirages": h.n_tirages, "transactions": h.n_transactions}
    return pd.DataFrame(lignes), {"backtest": base, "hasard": hasard}
