"""Outils de robustesse et de réalisme (phase 2 du plan d'amélioration). Aucun appel à Streamlit.

Question posée : le résultat tient-il quand on change un peu les hypothèses ou les conditions d'exécution ?

1. `carte_sensibilite`   : Sharpe sur le RÉGLAGE pour une grille fenêtre × seuil d'entrée (le Test n'est jamais vu).
2. `courbe_cout`, `cout_equilibre` : rendement net en fonction des coûts, et coût qui annule l'avantage.
3. `comparer_executions` : exécution à la clôture, à l'ouverture suivante, ou à la clôture suivante.
4. `par_annee`           : performance année civile par année civile (où la stratégie échoue-t-elle ?).
5. `panorama`            : mêmes hypothèses sur un univers élargi, avec correction des essais multiples.
6. `scenarios_emprunt`   : effet d'un coût d'emprunt du short (valeurs de scénario, jamais mesurées).

Ce que ces outils NE font PAS : ils ne choisissent aucun paramètre et ne prouvent rien sur l'avenir. Une carte stable est rassurante,
elle ne garantit pas une performance future ; un coût d'équilibre est une distance de sécurité, pas une prévision.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any, cast

import numpy as np
import pandas as pd

from . import config
from .config import Params
from .engine import Backtest, backtest
from .metrics import dates_separation, evaluer_reglage_test, metriques, reference_achat_conserve
from .statistiques import entrees_au_hasard

NAN = float("nan")
FENETRES_CARTE = [10, 15, 20, 30, 40, 60]
SEUILS_CARTE = [1.0, 1.5, 2.0, 2.5, 3.0]
COUTS_BPS = [0, 2, 5, 7, 10, 15, 20, 30, 50, 75, 100]    # coût total par unité échangée (frais + slippage), en points de base
TAUX_EMPRUNT = [0.0, 0.5, 1.0, 2.0, 5.0]                 # % annuel, VALEURS DE SCÉNARIO (aucun taux réel n'est mesuré ici)
ANNEES_CRISE = (2008, 2020, 2022)
SEUIL_FIABLE = 10                                        # transactions minimales pour qu'une cellule de la carte soit comparée


# ---------------------------------------------------------------------------------------------------- 1. carte de sensibilité
def carte_sensibilite(prix: pd.Series, p: Params, fenetres: Sequence[int] | None = None, seuils: Sequence[float] | None = None, min_trades: int = SEUIL_FIABLE) -> pd.DataFrame:
    """Sharpe net, rendement net et nombre de transactions pour chaque couple (fenêtre, seuil d'entrée), sur le RÉGLAGE uniquement.

    Les données sont coupées à `fin_reglage` avant tout calcul : le Test est inaccessible à cette fonction. Les autres hypothèses
    (seuil de sortie, stops, coûts…) sont celles de `p`. Une cellule est « fiable » si elle compte au moins `min_trades` transactions.
    """
    fenetres, seuils = fenetres or FENETRES_CARTE, seuils or SEUILS_CARTE
    d = dates_separation(prix.index, p.part_reglage)
    vu = prix[prix.index <= d["fin_reglage"]]
    lignes = []
    for f in fenetres:
        for s in seuils:
            try:
                q = Params(**{**p.dict(), "fenetre": int(f), "seuil_entree": float(s)})
                q.valider()
            except AssertionError:      # combinaison incohérente (stop ≤ seuil) : cellule absente, jamais corrigée en silence
                continue
            m = metriques(backtest(vu, q))
            lignes.append({"fenetre": int(f), "seuil_entree": float(s), "sharpe": m["sharpe"], "rendement": m["rendement_total"],
                           "transactions": m["nb_transactions"], "fiable": bool(m["nb_transactions"] >= min_trades and not math.isnan(m["sharpe"]))})
    return pd.DataFrame(lignes)


def stabilite_carte(carte: pd.DataFrame, p: Params) -> dict[str, Any]:
    """Résume la carte : part de cellules positives, meilleure cellule, pic isolé ou plateau, position du réglage courant."""
    if carte.empty:
        return {}
    ok = carte[carte["fiable"]]
    out: dict[str, Any] = {"n_cellules": int(len(carte)), "n_fiables": int(len(ok)), "base": None, "meilleure": None}
    if ok.empty:
        return out
    out.update({"part_positive": float((ok["sharpe"] > 0).mean()), "mediane": float(ok["sharpe"].median()),
                "minimum": float(ok["sharpe"].min()), "maximum": float(ok["sharpe"].max())})
    i = ok["sharpe"].idxmax()
    best = ok.loc[cast(Any, i)]
    out["meilleure"] = {"fenetre": int(best["fenetre"]), "seuil_entree": float(best["seuil_entree"]), "sharpe": float(best["sharpe"])}
    fens, ses = sorted(carte["fenetre"].unique()), sorted(carte["seuil_entree"].unique())
    fi, si = fens.index(best["fenetre"]), ses.index(best["seuil_entree"])
    voisins = []                   # voisinage « en croix » dans la grille (cellules fiables seulement)
    for df_, ds_ in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        a, b = fi + df_, si + ds_
        if 0 <= a < len(fens) and 0 <= b < len(ses):
            v = ok[(ok["fenetre"] == fens[a]) & (ok["seuil_entree"] == ses[b])]
            if len(v):
                voisins.append(float(v["sharpe"].iloc[0]))
    out["voisins_sharpe"] = voisins
    out["ecart_pic_voisins"] = float(best["sharpe"] - np.mean(voisins)) if voisins else NAN
    cell = carte[(carte["fenetre"] == p.fenetre) & (carte["seuil_entree"] == p.seuil_entree)]
    if len(cell):
        c = cell.iloc[0]
        rang = int((ok["sharpe"] > c["sharpe"]).sum()) + 1 if c["fiable"] else None
        out["base"] = {"fenetre": int(c["fenetre"]), "seuil_entree": float(c["seuil_entree"]), "sharpe": float(c["sharpe"]),
                       "transactions": int(c["transactions"]), "fiable": bool(c["fiable"]), "rang": rang}
    return out


# ---------------------------------------------------------------------------------------------------- 2. coûts
def _croissance(df: pd.DataFrame, c_bps: float) -> float:
    """Rendement net total si le coût total par unité échangée valait `c_bps` (le chemin des positions ne dépend pas du coût)."""
    net = np.maximum(df["ret_brut"].to_numpy(dtype=float) - df["turnover"].to_numpy(dtype=float) * c_bps / 1e4
                     - df["cout_emprunt"].to_numpy(dtype=float), -1.0)
    return float(np.prod(1.0 + net) - 1.0)


def courbe_cout(bt: Backtest, couts: Sequence[float] | None = None) -> pd.DataFrame:
    """Rendement net de la stratégie pour une liste de coûts totaux (frais + slippage), en points de base par unité échangée."""
    couts = COUTS_BPS if couts is None else couts
    if bt.df.empty:
        return pd.DataFrame(columns=["cout_bps", "rendement"])
    return pd.DataFrame({"cout_bps": [float(c) for c in couts], "rendement": [_croissance(bt.df, float(c)) for c in couts]})


def cout_equilibre(bt: Backtest, cible: float, borne: float = 500.0) -> dict:
    """Coût total (bps par unité échangée) pour lequel le rendement net de la stratégie égale `cible`.

    Renvoie {"etat": "ok", "bps": x} ; {"etat": "jamais"} si même sans coût la stratégie ne dépasse pas la cible ;
    {"etat": "au_dela", "bps": borne} si elle la dépasse encore à `borne` bps. Bissection : le rendement décroît avec le coût.
    """
    if bt.df.empty or cible is None or (isinstance(cible, float) and math.isnan(cible)):
        return {"etat": "indisponible"}
    if _croissance(bt.df, 0.0) <= cible:
        return {"etat": "jamais"}
    if _croissance(bt.df, borne) > cible:
        return {"etat": "au_dela", "bps": borne}
    lo, hi = 0.0, borne
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _croissance(bt.df, mid) > cible else (lo, mid)
    return {"etat": "ok", "bps": (lo + hi) / 2}


def turnover_annuel(bt: Backtest) -> float:
    """Unités d'exposition échangées par an (un aller-retour complet = 2)."""
    n = len(bt.df)
    return float(bt.df["turnover"].sum() / n * config.PERIODES_ANNEE) if n else NAN


# ---------------------------------------------------------------------------------------------------- 3. exécutions
def comparer_executions(prix: pd.Series, ouverture: pd.Series | None, p: Params) -> pd.DataFrame:
    """Réglage et Test pour trois conventions d'exécution : clôture du signal (base), ouverture suivante, clôture suivante (2 barres).

    Mêmes hypothèses et mêmes dates de séparation ; seul le moment d'exécution change. Sans prix d'ouverture, la ligne correspondante est omise.
    """
    d = dates_separation(prix.index, p.part_reglage)
    variantes: list[tuple[str, Params, pd.Series | None]] = [("Clôture du jour du signal (base)", Params(**{**p.dict(), "execution": "cloture", "decalage": 1}), None)]
    if ouverture is not None:
        variantes.append(("Ouverture de la barre suivante", Params(**{**p.dict(), "execution": "ouverture", "decalage": 1}), ouverture))
    variantes.append(("Clôture de la barre suivante (2 barres)", Params(**{**p.dict(), "execution": "cloture", "decalage": 2}), None))
    lignes = []
    for nom, q, ouv in variantes:
        for periode, (a, b) in (("Réglage", (d["debut_reglage"], d["fin_reglage"])), ("Test", (d["debut_test"], d["fin_test"]))):
            m = metriques(backtest(prix, q, debut=a, fin=b, ouverture=ouv))
            lignes.append({"Exécution": nom, "Période": periode, "Rendement net": m["rendement_total"], "Sharpe": m["sharpe"],
                           "Perte maximale": m["max_drawdown"], "Transactions": m["nb_transactions"],
                           "Résultat moyen par transaction (USD)": m["resultat_moyen_par_trade"]})
    return pd.DataFrame(lignes)


def ecart_nuit_jour(prix: pd.Series, ouverture: pd.Series, bt: Backtest) -> dict:
    """Rendement moyen de l'actif la NUIT (clôture → ouverture) et le JOUR (ouverture → clôture), sur toute la série et le jour d'entrée.

    Aide à lire l'écart entre les deux exécutions : si l'actif rouvre en moyenne plus bas/haut qu'il n'a clôturé, l'ouverture change l'entrée.
    """
    o = ouverture.reindex(prix.index)
    nuit = (o / prix.shift(1) - 1).dropna()
    jour = (prix / o - 1).dropna()
    entrees = [d for d in bt.trades["date_entree"] if d in nuit.index] if not bt.trades.empty else []
    return {"nuit_moyenne": float(nuit.mean()), "jour_moyen": float(jour.mean()),
            "nuit_entrees": float(nuit.loc[entrees].mean()) if entrees else NAN, "n_entrees": len(entrees)}


# ---------------------------------------------------------------------------------------------------- 4. sous-périodes
def par_annee(bt: Backtest, debut_test: pd.Timestamp | str | None = None) -> pd.DataFrame:
    """Performance par année civile : rendement net de la stratégie, achat-conservation, transactions entrées dans l'année, part du temps exposé.

    Une année « mixte » chevauche la coupure Réglage / Test. Les années partielles (début ou fin de série) sont signalées par leur nombre de jours.
    """
    df = bt.df
    if df.empty:
        return pd.DataFrame()
    g = df.groupby(pd.DatetimeIndex(df.index).year)
    tr = bt.trades
    entrees = tr.groupby(pd.to_datetime(tr["date_entree"]).dt.year).size() if not tr.empty else pd.Series(dtype=int)
    gains = (tr.assign(a=pd.to_datetime(tr["date_entree"]).dt.year).groupby("a")["resultat_net"].apply(lambda s: float((s > 0).mean()))
             if not tr.empty else pd.Series(dtype=float))
    lignes = []
    for an, sub in g:
        if debut_test is None:
            partie = ""
        else:
            t0 = pd.Timestamp(debut_test)
            partie = "Réglage" if sub.index[-1] < t0 else ("Test" if sub.index[0] >= t0 else "mixte")
        lignes.append({"Année": int(cast(int, an)), "Jours": int(len(sub)), "Période": partie,
                       "Stratégie": float(np.prod(1 + sub["ret_net"].to_numpy()) - 1),
                       "Achat-conservation": float(np.prod(1 + sub["ret_actif"].to_numpy()) - 1),
                       "Transactions": int(entrees.get(an, 0)), "Taux de gain": float(gains.get(an, NAN)),
                       "Temps exposé": float((sub["exposition"] != 0).mean())})
    out = pd.DataFrame(lignes)
    out["Écart"] = out["Stratégie"] - out["Achat-conservation"]
    return out


# ---------------------------------------------------------------------------------------------------- 5. univers élargi
def panorama(series: dict[str, pd.Series], libelles: dict[str, str], p: Params, n_tirages: int = 1000, graine: int = 0) -> tuple[pd.DataFrame, dict]:
    """Mêmes hypothèses sur plusieurs actifs, période Test propre à chaque actif (70/30 de son historique) et valeur p « face au hasard ».

    Comme on teste plusieurs actifs, on compte combien passent le seuil de 5 % par simple hasard (≈ 5 % d'entre eux) et on applique la
    correction de Bonferroni (seuil = 5 % / nombre d'actifs testés). Les actifs sans transaction sur le Test n'ont pas de valeur p.
    """
    lignes = []
    for t, s in series.items():
        if len(s) < max(100, 5 * p.fenetre):      # même règle que la page principale : historique trop court pour séparer Réglage et Test
            continue
        try:
            e = evaluer_reglage_test(s, p)
        except ValueError:
            continue
        m, d = e["m_test"], e["dates"]
        ref = reference_achat_conserve(s, p, d["debut_test"], d["fin_test"])
        h = entrees_au_hasard(e["test"], n_tirages, graine)
        lignes.append({"Actif": t, "Description": libelles.get(t, ""), "Début du Test": str(d["debut_test"].date()),
                       "Rendement net": m["rendement_total"], "Achat-conservation": ref["rendement_total"],
                       "Sharpe": m["sharpe"], "Perte maximale": m["max_drawdown"], "Transactions": m["nb_transactions"],
                       "Temps exposé (%)": m["exposition_temps"] * 100 if m["exposition_temps"] == m["exposition_temps"] else NAN,
                       "Valeur p": h.p_rendement if h else NAN})
    tab = pd.DataFrame(lignes)
    if tab.empty:
        return tab, {}
    avec_p = tab["Valeur p"].notna()
    n = int(avec_p.sum())
    seuil_bonf = 0.05 / n if n else NAN
    synth = {"n_actifs": int(len(tab)), "n_testes": n, "n_p_05": int((tab["Valeur p"] < 0.05).sum()), "attendu_hasard": 0.05 * n,
             "seuil_bonferroni": seuil_bonf, "n_bonferroni": int((tab["Valeur p"] < seuil_bonf).sum()) if n else 0,
             "n_gagne_bh": int((tab["Rendement net"] > tab["Achat-conservation"]).sum()),
             "n_positifs": int((tab["Rendement net"] > 0).sum()), "n_tirages": n_tirages,
             "actifs_bonferroni": tab.loc[tab["Valeur p"] < seuil_bonf, "Actif"].tolist() if n else []}
    return tab, synth


# ---------------------------------------------------------------------------------------------------- 6. coût d'emprunt
def scenarios_emprunt(prix: pd.Series, p: Params, taux: Sequence[float] | None = None) -> pd.DataFrame:
    """Stratégie LONG/SHORT sur le Test pour plusieurs coûts annuels d'emprunt du short (valeurs de scénario, non mesurées)."""
    taux = TAUX_EMPRUNT if taux is None else taux
    d = dates_separation(prix.index, p.part_reglage)
    lignes = []
    for r in taux:
        q = Params(**{**p.dict(), "mode": "long_short", "cout_emprunt_pct": float(r), "execution": "cloture"})
        bt = backtest(prix, q, debut=d["debut_test"], fin=d["fin_test"])
        m = metriques(bt)
        n_short = int((bt.trades["sens"] == "short").sum()) if not bt.trades.empty else 0
        lignes.append({"Coût d'emprunt (% par an)": float(r), "Rendement net": m["rendement_total"], "Sharpe": m["sharpe"],
                       "Perte maximale": m["max_drawdown"], "Transactions": m["nb_transactions"], "dont short": n_short,
                       "Coût d'emprunt payé (USD)": float((bt.df["cout_emprunt"] * bt.df["capital"].shift(1).fillna(q.capital)).sum())})
    return pd.DataFrame(lignes)
