"""Calcule les chiffres RÉELS cités dans les documents (RAPPORT.md, rapport, dossier, diaporama).

Source : le cache local data/cache/*.csv (barres quotidiennes Yahoo Finance, série Adj Close).
Paramètres : valeurs par défaut du projet (config.Params), aucun réajustement.
Sortie : affichage lisible et fichier JSON (dossier/build/resultats.json).

Usage :  python dossier/resultats_reels.py [--cache DOSSIER] [--jusqu-a AAAA-MM-JJ]
  --cache      dossier contenant les CSV (par défaut data/cache), pour rejouer une ancienne collecte ;
  --jusqu-a    tronque les séries à cette date (pour reproduire des chiffres publiés à une date donnée).
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from meanrev import config  # noqa: E402
from meanrev.config import Params  # noqa: E402
from meanrev.engine import backtest  # noqa: E402
from meanrev import statistiques  # noqa: E402
from meanrev.metrics import evaluer_reglage_test, reference_achat_conserve  # noqa: E402

SCENARIOS = {
    "Base": {},
    "Frais ×4": {"frais_bps": 20.0, "slippage_bps": 8.0},
    "Décalage 2 barres": {"decalage": 2},
    "Fenêtre 40 jours": {"fenetre": 40},
    "Seuil d'entrée 2,5": {"seuil_entree": 2.5},
    "Long/short": {"mode": "long_short"},
}


def lire(cache: Path, ticker: str, jusqu_a: str | None) -> pd.Series:
    s = pd.read_csv(cache / f"{ticker}.csv", index_col=0, parse_dates=True)[config.SERIE_PRIX]
    return s[s.index <= pd.Timestamp(jusqu_a)] if jusqu_a else s


def resume(m: dict) -> dict:
    return {k: m[k] for k in ("nb_transactions", "rendement_total", "rendement_brut_total", "sharpe",
                              "max_drawdown", "taux_gain", "exposition_temps")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(config.CACHE_DIR))
    ap.add_argument("--jusqu-a", default=None)
    a = ap.parse_args()
    cache = Path(a.cache)
    p = Params()
    sortie: dict = {"cache": str(cache), "jusqu_a": a.jusqu_a, "actifs": {}, "sensibilite_spy_test": {}}

    for t in config.UNIVERS:
        prix = lire(cache, t, a.jusqu_a)
        ev = evaluer_reglage_test(prix, p)
        d = ev["dates"]
        ref = reference_achat_conserve(prix, p, d["debut_test"], d["fin_test"])
        sortie["actifs"][t] = {
            "nb_barres": int(len(prix)), "premiere_barre": str(prix.index[0].date()), "derniere_barre": str(prix.index[-1].date()),
            "debut_reglage": str(d["debut_reglage"].date()), "fin_reglage": str(d["fin_reglage"].date()),
            "debut_test": str(d["debut_test"].date()), "fin_test": str(d["fin_test"].date()),
            "reglage": resume(ev["m_reglage"]), "test": resume(ev["m_test"]),
            "achat_conservation_test": {"rendement_total": ref["rendement_total"], "max_drawdown": ref["max_drawdown"]},
        }

    # --- significativité (phase 1) : tirages au hasard, bootstrap par blocs, exposition égale, walk-forward -------------------
    sortie["significativite"] = {}
    for t in config.UNIVERS:
        px = lire(cache, t, a.jusqu_a)
        bt = evaluer_reglage_test(px, p)["test"]
        h = statistiques.entrees_au_hasard(bt, 5000, graine=0)
        b = statistiques.bootstrap_blocs(bt.df["ret_net"], p, bloc=20, n_tirages=5000, graine=0)
        e = statistiques.reference_exposition_egale(bt)
        tab, sy = statistiques.walk_forward(px, p)
        sortie["significativite"][t] = {
            "hasard": None if h is None else {"reel": h.reel_rendement, "mediane": float(np.median(h.rendements)),
                                               "percentile": h.percentile_rendement, "p": h.p_rendement,
                                               "p_sharpe": h.p_sharpe, "n_trades": h.n_transactions, "jours_exposes": h.jours_exposes},
            "bootstrap": None if b is None else {"rendement": b.rendement, "sharpe": b.sharpe, "p_sharpe_non_positif": b.p_sharpe_non_positif},
            "exposition_egale": e,
            "walk_forward": {"n_fenetres": sy["n_fenetres"], "opt": sy["opt"]["rendement"], "fixe": sy["fixe"]["rendement"],
                             "bh": sy["bh"]["rendement_total"], "sharpe_opt": sy["opt"]["sharpe"], "sharpe_fixe": sy["fixe"]["sharpe"],
                             "sharpe_bh": sy["bh"]["sharpe"], "positives": sy["fenetres_positives"],
                             "gagnantes_vs_bh": sy["fenetres_gagnantes_vs_bh"]} if sy else None}

    prix = lire(cache, "SPY", a.jusqu_a)
    d = evaluer_reglage_test(prix, p)["dates"]
    for nom, modif in SCENARIOS.items():
        q = replace(p, **modif)
        bt = backtest(prix, q, debut=d["debut_test"], fin=d["fin_test"])
        from meanrev.metrics import metriques
        sortie["sensibilite_spy_test"][nom] = resume(metriques(bt))

    out = RACINE / "dossier" / "build" / "resultats.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(sortie, indent=1, ensure_ascii=False, default=float), encoding="utf-8")

    pc = lambda x: f"{x * 100:.1f} %".replace(".", ",")  # noqa: E731
    nb = lambda x: f"{x:.2f}".replace(".", ",")  # noqa: E731
    print(f"Cache : {cache}  (jusqu'à : {a.jusqu_a or 'dernière barre'})")
    for t, r in sortie["actifs"].items():
        print(f"\n{t}: {r['nb_barres']} barres {r['premiere_barre']} → {r['derniere_barre']} | "
              f"Réglage {r['debut_reglage']} → {r['fin_reglage']} | Test {r['debut_test']} → {r['fin_test']}")
        for per in ("reglage", "test"):
            m = r[per]
            print(f"  {per:8s} trades={m['nb_transactions']:3d} net={pc(m['rendement_total'])} brut={pc(m['rendement_brut_total'])} "
                  f"sharpe={nb(m['sharpe'])} maxDD={pc(m['max_drawdown'])} gain={m['taux_gain'] * 100:.0f} % expo={m['exposition_temps'] * 100:.0f} %")
        print(f"  achat-conservation Test : {pc(r['achat_conservation_test']['rendement_total'])}")
    print(f"\nSignificativité (Test ; 5 000 tirages, graine 0 ; walk-forward 1 260 / 252 jours) :")
    for t, r in sortie["significativite"].items():
        h, b, w, e = r["hasard"], r["bootstrap"], r["walk_forward"], r["exposition_egale"]
        if not (h and b and w):
            print(f"  {t}: indisponible")
            continue
        print(f"  {t}: hasard réel={pc(h['reel'])} médiane={pc(h['mediane'])} rang={h['percentile']:.1f} % p={h['p']:.4f} | "
              f"IC90 rendement [{pc(b['rendement'][0])} ; {pc(b['rendement'][2])}] Sharpe [{nb(b['sharpe'][0])} ; {nb(b['sharpe'][2])}] | "
              f"expo égale {pc(e['rendement'])} (expo {pc(e['fraction'])}) | WF opt={pc(w['opt'])} fixe={pc(w['fixe'])} "
              f"bh={pc(w['bh'])} positives={w['positives']}/{w['n_fenetres']} bat bh={w['gagnantes_vs_bh']}/{w['n_fenetres']}")
    print("\nSensibilité SPY, Test :")
    for nom, m in sortie["sensibilite_spy_test"].items():
        print(f"  {nom:20s} trades={m['nb_transactions']:3d} net={pc(m['rendement_total'])} sharpe={nb(m['sharpe'])} maxDD={pc(m['max_drawdown'])}")


if __name__ == "__main__":
    main()
