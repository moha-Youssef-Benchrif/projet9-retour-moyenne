"""Figures du dossier (matplotlib).

IMPORTANT : toutes les figures sont calculées sur des DONNÉES FICTIVES DE DÉMONSTRATION (processus simulé,
graine fixe). Elles utilisent le moteur réel du projet (meanrev.engine / meanrev.metrics) mais ne
représentent AUCUN résultat de marché. Un filigrane le rappelle sur chaque image.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from meanrev import regimes as rg  # noqa: E402
from meanrev.config import Params  # noqa: E402
from meanrev.engine import backtest  # noqa: E402
from meanrev.metrics import evaluer_reglage_test, reference_achat_conserve  # noqa: E402

BLEU, ORANGE, VERT, ROUGE, GRIS = "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#7f7f7f"
FILIGRANE = "DONNÉES FICTIVES DE DÉMONSTRATION"
PARAMS = Params()  # hypothèses par défaut du projet


def donnees_fictives(n: int = 1800, seed: int = 42) -> pd.Series:
    """Prix FICTIF : retour à la moyenne avec trois phases (volatilité faible, forte, puis dérive haussière)."""
    rng = np.random.default_rng(seed)
    i = np.arange(n)
    sigma = np.where(i < 700, 0.6, np.where(i < 1200, 1.6, 0.9))
    derive = np.where((i >= 1200) & (i < 1500), 0.12, 0.0)
    x = np.zeros(n)
    for k in range(1, n):
        x[k] = 0.88 * x[k - 1] + sigma[k] * rng.standard_normal()
    prix = 100 + x + np.cumsum(derive)
    return pd.Series(prix, index=pd.bdate_range("2018-01-01", periods=n, name="Date"), name="Prix fictif")


def _fin(fig, ax, titre, ylabel, sep=None):
    ax.set_title(titre, fontsize=11, loc="left")
    ax.set_xlabel("Date (jour de bourse, fictive)")
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.25)
    if sep is not None:
        ax.axvline(sep, color=GRIS, ls="--", lw=1)
        ax.text(sep, ax.get_ylim()[1], " Réglage | Test", va="top", ha="left", fontsize=8, color=GRIS)
    fig.text(0.5, 0.5, FILIGRANE, fontsize=26, color="black", alpha=0.07, ha="center", va="center", rotation=20)
    fig.text(0.99, 0.01, FILIGRANE, fontsize=7, color=ROUGE, ha="right", va="bottom")
    fig.tight_layout()


def _sauve(fig, dossier: Path, nom: str) -> Path:
    chemin = dossier / nom
    fig.savefig(chemin, dpi=160)
    plt.close(fig)
    return chemin


def fig_prix(bt, trades, dossier):
    d = bt.df.iloc[750:1100]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.fill_between(d.index, d["bande_basse"], d["bande_haute"], color=BLEU, alpha=0.12, label=f"Bandes ±{PARAMS.seuil_entree} σ")
    ax.plot(d.index, d["moyenne"], color=ORANGE, lw=1.4, label="Moyenne mobile (20 j)")
    ax.plot(d.index, d["prix"], color=BLEU, lw=1.2, label="Prix fictif")
    e = trades[trades["date_entree"].isin(d.index)]
    s = trades[trades["date_sortie"].notna() & trades["date_sortie"].isin(d.index)]
    ax.scatter(e["date_entree"], d.loc[e["date_entree"], "prix"], marker="^", color=VERT, s=45, zorder=5, label="Entrée")
    ax.scatter(s["date_sortie"], d.loc[s["date_sortie"], "prix"], marker="x", color=ROUGE, s=40, zorder=5, label="Sortie")
    ax.legend(fontsize=8, loc="upper left", ncol=3)
    _fin(fig, ax, "Prix fictif, moyenne mobile et bandes de Bollinger (extrait)", "Prix (unité fictive)")
    return _sauve(fig, dossier, "fig_prix.png")


def fig_z(bt, dossier):
    d = bt.df.iloc[750:1100]
    p = PARAMS
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(d.index, d["z"], color=BLEU, lw=1.1, label="z-score")
    ax.axhline(-p.seuil_entree, color=VERT, ls=":", label="Entrée long (−2)")
    ax.axhline(p.seuil_entree, color=ROUGE, ls=":", label="Entrée short (+2, mode long/short seulement)")
    ax.axhline(-p.seuil_sortie, color=GRIS, ls=":", label="Sortie (±0,5)")
    ax.axhline(p.seuil_sortie, color=GRIS, ls=":")
    ax.axhline(-p.stop_z, color=ROUGE, ls="--", label="Stop (−4)")
    ax.legend(fontsize=7.5, loc="upper left", ncol=2)
    _fin(fig, ax, "Z-score avec seuils d'entrée, de sortie et de stop (extrait)", "z (écarts-types, sans unité)")
    return _sauve(fig, dossier, "fig_z.png")


def fig_positions(bt, dossier):
    d = bt.df.iloc[750:1100]
    fig, ax = plt.subplots(figsize=(9, 2.8))
    ax.fill_between(d.index, 0, d["exposition"], step="post", color=VERT, alpha=0.5)
    ax.step(d.index, d["exposition"], where="post", color=VERT, lw=1)
    ax.set_ylim(-0.1, 1.2)
    _fin(fig, ax, "Exposition détenue (1 = 100 % du capital en long) (extrait)", "Exposition (× capital)")
    return _sauve(fig, dossier, "fig_positions.png")


def fig_capital(ev, ref, dossier):
    r, t = ev["reglage"].df, ev["test"].df
    fin_r = r["capital"].iloc[-1]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(r.index, r["capital"], color=BLEU, label="Stratégie nette, Réglage")
    ax.plot(t.index, t["capital"] / PARAMS.capital * fin_r, color=ORANGE, label="Stratégie nette, Test (raccordé)")
    ax.plot(ref["capital"].index, ref["capital"] / PARAMS.capital * fin_r, color=GRIS, ls=":", label="Achat-conservation, Test (référence, raccordé)")
    ax.legend(fontsize=8, loc="upper left")
    _fin(fig, ax, "Courbe de capital nette, Réglage puis Test", "Capital (USD fictifs)", sep=ev["dates"]["debut_test"])
    return _sauve(fig, dossier, "fig_capital.png")


def fig_drawdown(ev, dossier):
    r, t = ev["reglage"].df, ev["test"].df
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.fill_between(r.index, r["drawdown"] * 100, 0, color=BLEU, alpha=0.5, label="Réglage")
    ax.fill_between(t.index, t["drawdown"] * 100, 0, color=ORANGE, alpha=0.5, label="Test")
    ax.legend(fontsize=8, loc="lower left")
    _fin(fig, ax, "Drawdown de la courbe de capital nette", "Drawdown (%)", sep=ev["dates"]["debut_test"])
    return _sauve(fig, dossier, "fig_drawdown.png")


def fig_trades(bt, dossier):
    t = bt.trades[bt.trades["statut"] == "clôturée"]
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.bar(t["date_entree"], t["resultat_net"], width=8, color=[VERT if v > 0 else ROUGE for v in t["resultat_net"]])
    ax.axhline(0, color="black", lw=0.8)
    _fin(fig, ax, "Résultat net par transaction clôturée", "Résultat net (USD fictifs)")
    return _sauve(fig, dossier, "fig_trades.png")


def fig_regimes(prix, bt, dossier):
    """Rendement net cumulé par régime, via le MÊME module que l'application (meanrev.regimes)."""
    perf = rg.performance_par_regime(bt, rg.classer_regimes(prix))
    fig, ax = plt.subplots(figsize=(9, 3.8))
    couleurs = [(VERT if v > 0 else ROUGE) if f else GRIS for v, f in zip(perf["rendement_net_cumule"], perf["fiable"], strict=True)]
    etiquettes = [r.replace(" / ", "\n") for r in perf["regime"]]
    ax.bar(etiquettes, perf["rendement_net_cumule"] * 100, color=couleurs)
    for i, lig in perf.iterrows():
        ax.text(i, 0, f"{int(lig['jours'])} j\n({int(lig['jours_exposes'])} exposés)", ha="center", va="bottom", fontsize=8)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_title("Rendement net cumulé par régime (volatilité / tendance) ; gris = moins de 30 jours exposés", fontsize=10.5, loc="left")
    ax.set_xlabel("Régime, connu à la clôture précédente")
    ax.set_ylabel("Rendement net cumulé (%)")
    ax.grid(alpha=0.25, axis="y")
    fig.text(0.5, 0.5, FILIGRANE, fontsize=26, color="black", alpha=0.07, ha="center", va="center", rotation=20)
    fig.text(0.99, 0.01, FILIGRANE, fontsize=7, color=ROUGE, ha="right", va="bottom")
    fig.tight_layout()
    return _sauve(fig, dossier, "fig_regimes.png")


def generer_toutes(dossier: Path) -> list[Path]:
    dossier.mkdir(parents=True, exist_ok=True)
    prix = donnees_fictives()
    bt = backtest(prix, PARAMS)
    ev = evaluer_reglage_test(prix, PARAMS)
    d = ev["dates"]
    ref = reference_achat_conserve(prix, PARAMS, d["debut_test"], d["fin_test"])
    return [fig_prix(bt, bt.trades, dossier), fig_z(bt, dossier), fig_positions(bt, dossier),
            fig_capital(ev, ref, dossier), fig_drawdown(ev, dossier), fig_trades(bt, dossier),
            fig_regimes(prix, bt, dossier)]


if __name__ == "__main__":
    for f in generer_toutes(Path(__file__).resolve().parent / "build"):
        print("figure :", f.name)
