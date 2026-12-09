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
from meanrev import (  # noqa: E402
    config,  # noqa: E402
    diagnostic,
    robustesse,
    statistiques,
)
from meanrev.config import Params  # noqa: E402
from meanrev.engine import backtest  # noqa: E402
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


def lire_ouverture(cache: Path, ticker: str, jusqu_a: str | None):
    """Ouvertures ajustées du cache (None si absentes)."""
    f = cache / f"{ticker}_open.csv"
    if not f.exists():
        return None
    s = pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0]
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

    # --- robustesse (phase 2) : carte de sensibilité, coût d'équilibre, exécution à l'ouverture, années de crise, univers élargi -------
    sortie["robustesse"] = {"actifs": {}, "panorama": None, "emprunt_spy": None}
    for t in config.UNIVERS:
        px = lire(cache, t, a.jusqu_a)
        ev_t = evaluer_reglage_test(px, p)
        d_t = ev_t["dates"]
        ref_t = reference_achat_conserve(px, p, d_t["debut_test"], d_t["fin_test"])
        stab = robustesse.stabilite_carte(robustesse.carte_sensibilite(px, p), p)
        eq0 = robustesse.cout_equilibre(ev_t["test"], 0.0)
        eqbh = robustesse.cout_equilibre(ev_t["test"], ref_t["rendement_total"])
        ouv = lire_ouverture(cache, t, a.jusqu_a)
        exe = robustesse.comparer_executions(px, ouv, p)
        ann = robustesse.par_annee(backtest(px, p), d_t["debut_test"])
        sortie["robustesse"]["actifs"][t] = {
            "carte": {k: stab.get(k) for k in ("n_cellules", "n_fiables", "part_positive", "mediane", "minimum", "maximum",
                                               "meilleure", "ecart_pic_voisins", "base")},
            "cout": {"courant_bps": p.frais_bps + p.slippage_bps, "equilibre_zero": eq0, "equilibre_bh": eqbh,
                     "rotation_annuelle": robustesse.turnover_annuel(ev_t["test"])},
            "executions": exe.to_dict(orient="records"),
            "annees": ann[["Année", "Stratégie", "Achat-conservation", "Temps exposé", "Transactions"]].to_dict(orient="records"),
            "annees_positives": int((ann["Stratégie"] > 0).sum()), "annees_total": int(len(ann)),
            "annees_battant_bh": int((ann["Stratégie"] > ann["Achat-conservation"]).sum())}
    libelles = {**config.UNIVERS, **config.UNIVERS_ETENDU}
    series = {t: lire(cache, t, a.jusqu_a) for t in libelles if (cache / f"{t}.csv").exists()}
    fin_commune = min(s.index[-1] for s in series.values())
    series = {t: s[s.index <= fin_commune] for t, s in series.items()}
    tab_u, syn_u = robustesse.panorama(series, libelles, p, n_tirages=5000)
    sortie["robustesse"]["panorama"] = {"fin_commune": str(fin_commune.date()), "synthese": syn_u,
                                        "actifs": tab_u.drop(columns="Description").to_dict(orient="records")}
    px_spy = lire(cache, "SPY", a.jusqu_a)
    sortie["robustesse"]["emprunt_spy"] = robustesse.scenarios_emprunt(px_spy, p).to_dict(orient="records")

    # --- diagnostic (phase 3) : Hurst / ADF / demi-vie, signal isolé, taille de position, paires ------------------------------------
    series_u = {t: lire(cache, t, a.jusqu_a) for t in config.UNIVERS}
    tab_d = diagnostic.tableau_diagnostic(series_u, p, n_perm=200)
    ev_sig = {}
    for t in ("SPY", "TLT"):
        dd = evaluer_reglage_test(series_u[t], p)["dates"]
        ev_sig[t] = diagnostic.etude_evenements(series_u[t], p, dd["debut_test"], dd["fin_test"]).to_dict(orient="records")
    tailles = {}
    for t in ("SPY", "TLT"):
        tab_t, _ = diagnostic.comparer_tailles(series_u[t], p)
        tailles[t] = tab_t.to_dict(orient="records")
    pr = diagnostic.paire(series_u["QQQ"], series_u["SPY"], p)
    tab_p, extra_p = diagnostic.portage_paire(pr, p, n_tirages=5000)
    sortie["diagnostic"] = {
        "tableau": tab_d.to_dict(orient="records"), "evenements_test": ev_sig, "tailles": tailles,
        "paire_qqq_spy": {"beta": pr["beta"], "beta_test": pr["beta_test"], "eg_reglage": pr["eg_reglage"], "adf_test": pr["adf_test"],
                           "demi_vie_reglage": pr["demi_vie_reglage"], "demi_vie_test": pr["demi_vie_test"],
                           "correlation_rendements": pr["correlation_rendements"], "portage": tab_p.to_dict(orient="records"),
                           "hasard": extra_p["hasard"]},
        "balayage_paires": diagnostic.balayage_paires(series_u, p).to_dict(orient="records"),
    }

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
    print("\nSignificativité (Test ; 5 000 tirages, graine 0 ; walk-forward 1 260 / 252 jours) :")
    for t, r in sortie["significativite"].items():
        h, b, w, e = r["hasard"], r["bootstrap"], r["walk_forward"], r["exposition_egale"]
        if not (h and b and w):
            print(f"  {t}: indisponible")
            continue
        print(f"  {t}: hasard réel={pc(h['reel'])} médiane={pc(h['mediane'])} rang={h['percentile']:.1f} % p={h['p']:.4f} | "
              f"IC90 rendement [{pc(b['rendement'][0])} ; {pc(b['rendement'][2])}] Sharpe [{nb(b['sharpe'][0])} ; {nb(b['sharpe'][2])}] | "
              f"expo égale {pc(e['rendement'])} (expo {pc(e['fraction'])}) | WF opt={pc(w['opt'])} fixe={pc(w['fixe'])} "
              f"bh={pc(w['bh'])} positives={w['positives']}/{w['n_fenetres']} bat bh={w['gagnantes_vs_bh']}/{w['n_fenetres']}")
    print("\nRobustesse (phase 2) :")
    for t, r in sortie["robustesse"]["actifs"].items():
        c, k = r["carte"], r["cout"]
        bps = lambda eq: f"{eq['bps']:.0f} bps" if eq.get("etat") == "ok" else eq.get("etat")  # noqa: E731
        ex = {(e["Exécution"][:12], e["Période"]): e["Rendement net"] for e in r["executions"]}
        nan = float("nan")
        print(f"  {t}: carte {c['n_fiables']}/{c['n_cellules']} fiables, {c['part_positive'] * 100:.0f} % positives, Sharpe {nb(c['minimum'])}..{nb(c['maximum'])}, "
              f"réglage courant rang {c['base']['rang'] if c['base'] else 'n/d'}, écart pic {nb(c['ecart_pic_voisins'])} | coût nul à {bps(k['equilibre_zero'])}, "
              f"sous B&H à {bps(k['equilibre_bh'])}, rotation {nb(k['rotation_annuelle'])} | Test clôture {pc(ex[('Clôture du j', 'Test')])} "
              f"ouverture {pc(ex.get(('Ouverture de', 'Test'), nan))} 2 barres {pc(ex[('Clôture de l', 'Test')])} | "
              f"années positives {r['annees_positives']}/{r['annees_total']}, bat B&H {r['annees_battant_bh']}/{r['annees_total']}")
    pan = sortie["robustesse"]["panorama"]["synthese"]
    print(f"  Univers élargi ({pan['n_actifs']} actifs, coupe {sortie['robustesse']['panorama']['fin_commune']}, 5 000 tirages) : "
          f"p<5 % : {pan['n_p_05']} (attendu {pan['attendu_hasard']:.1f}) ; Bonferroni ({pan['seuil_bonferroni']:.4f}) : {pan['n_bonferroni']} {pan['actifs_bonferroni']} ; "
          f"net>0 : {pan['n_positifs']} ; bat B&H : {pan['n_gagne_bh']}")
    dg = sortie["diagnostic"]
    print("\nDiagnostic (phase 3) :")
    for r in dg["tableau"]:
        if r["Période"] == "Toute la période":
            continue
        print(f"  {r['Actif']:4s} {r['Période']:8s} H={nb(r['Hurst'])} [{nb(r['Hurst bas'])} ; {nb(r['Hurst haut'])}] ADF={nb(r['ADF'])} (seuil {nb(r['ADF seuil 5 %'])}) "
              f"demi-vie={r['Demi-vie (jours)']:.0f} j excès10j={pc(r['Excès à 10 j après signal'])} t={nb(r['t signal'])} "
              f"stratégie={pc(r['Rendement net stratégie'])} B&H={pc(r['Achat-conservation'])}")
    for t, lignes in dg["tailles"].items():
        for r in lignes:
            if r["Période"] == "Test":
                print(f"  taille {t} {r['Taille']:10s} net={pc(r['Rendement net'])} vol={pc(r['Volatilité'])} sharpe={nb(r['Sharpe'])} maxDD={pc(r['Perte maximale'])} taille moy={nb(r['Taille moyenne en position'])}")
    pq = dg["paire_qqq_spy"]
    cle_emp = "Coût d'emprunt (% par an)"
    scen = " ; ".join(f"emprunt {r[cle_emp]:.0f} % : {pc(r['Rendement net'])}" for r in pq["portage"])
    print(f"  Paire QQQ/SPY : β={nb(pq['beta'])} (Test {nb(pq['beta_test'])}) EG={nb(pq['eg_reglage']['stat'])} (seuil {nb(pq['eg_reglage']['cv'])}) "
          f"ADF Test={nb(pq['adf_test']['stat'])} (seuil {nb(pq['adf_test']['cv'])}) demi-vie {pq['demi_vie_reglage']['jours']:.0f}/{pq['demi_vie_test']['jours']:.0f} j | "
          f"{scen} | p hasard={pq['hasard']['p_rendement']:.4f}")
    bp = dg["balayage_paires"]
    print(f"  Paires : {len(bp)} testées, cointégrées (Réglage) : {sum(1 for r in bp if r['Cointégrée (Réglage)'])}, "
          f"tenant hors échantillon : {sum(1 for r in bp if r['Tient hors échantillon'])}")
    print("\nSensibilité SPY, Test :")
    for nom, m in sortie["sensibilite_spy_test"].items():
        print(f"  {nom:20s} trades={m['nb_transactions']:3d} net={pc(m['rendement_total'])} sharpe={nb(m['sharpe'])} maxDD={pc(m['max_drawdown'])}")


if __name__ == "__main__":
    main()
