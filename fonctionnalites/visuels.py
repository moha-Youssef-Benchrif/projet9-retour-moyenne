"""Visualisations du catalogue des fonctionnalités, calculées avec le VRAI code du projet sur le cache de données local.

Rien n'est inventé : chaque figure appelle `meanrev` (indicateurs, backtest, carte de sensibilité, entrées au hasard, coûts) avec les hypothèses par défaut,
sur SPY. Les chiffres inscrits dans les titres sont ceux calculés au moment de la génération et la date de la dernière barre y figure.
Les figures sont des schémas pédagogiques : elles montrent COMMENT lire chaque page, pas une recommandation.

Usage :  python fonctionnalites/visuels.py   (écrit fonctionnalites/build/v_*.png)
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ICI = Path(__file__).resolve().parent
BUILD = ICI / "build"
sys.path.insert(0, str(ICI.parent))

from meanrev import config, data, engine, metrics, robustesse, statistiques  # noqa: E402

BLEU, BLEU_CLAIR, ORANGE, GRIS, VERT, ROUGE = "#1f77b4", "#aec7e8", "#c0652b", "#6b7785", "#2e7d5b", "#b23a3a"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e3e7eb", "grid.linewidth": 0.7, "axes.titlesize": 10, "axes.titleweight": "bold"})


def pct(x: float) -> str:
    return f"{x * 100:.1f}".replace(".", ",") + " %"


def charger() -> tuple:
    p = config.Params()
    prix, _ = data.lire_cache("SPY")
    if prix is None:
        sys.exit("ÉCHEC : cache SPY absent (lancer l'application et « Mettre à jour les données »)")
    return p, prix, metrics.evaluer_reglage_test(prix, p)


def fig_signal(p, ev) -> str:
    bt = ev["test"]
    tr = bt.trades
    t = tr.iloc[len(tr) // 2]
    deb = bt.df.index.get_loc(t["date_entree"])
    lo, hi = max(deb - 25, 0), min(bt.df.index.get_loc(t["date_sortie"]) + 12, len(bt.df))
    d = bt.df.iloc[lo:hi]
    fig, ax = plt.subplots(3, 1, figsize=(8.6, 6.2), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.6, 1]})
    ax[0].plot(d.index, d["prix"], color="#111", lw=1.4, label="Prix ajusté")
    ax[0].plot(d.index, d["moyenne"], color=BLEU, lw=1.2, label=f"Moyenne {p.fenetre} jours")
    ax[0].fill_between(d.index, d["bande_basse"], d["bande_haute"], color=BLEU_CLAIR, alpha=0.45, label="Bandes ± 2 écarts-types")
    ax[0].set_title("① Le prix s'écarte de sa moyenne récente")
    ax[0].legend(loc="upper left", fontsize=8, frameon=False)
    ax[1].plot(d.index, d["z"], color="#111", lw=1.2)
    for y, c, lab in ((-p.seuil_entree, ORANGE, f"entrée  z = −{p.seuil_entree:g}"), (-p.seuil_sortie, VERT, f"sortie  z = −{str(p.seuil_sortie).replace('.', ',')}"),
                      (p.seuil_sortie, VERT, None), (p.seuil_entree, ORANGE, None)):
        ax[1].axhline(y, color=c, ls="--", lw=1, label=lab)
    ax[1].legend(loc="lower right", fontsize=8, frameon=False)
    ax[1].set_title("② Le z-score mesure l'écart en écarts-types ; il déclenche les seuils")
    ax[2].fill_between(d.index, d["exposition"], step="post", color=VERT, alpha=0.8)
    ax[2].set_ylim(0, 1.15)
    ax[2].set_title("③ La position agit une barre APRÈS le signal (décalage t → t+1)")
    for a in ax:
        a.axvline(t["date_entree"], color=GRIS, ls=":", lw=1)
    fig.autofmt_xdate()
    fig.suptitle(f"SPY : une transaction réelle du Test ({t['date_entree']:%d/%m/%Y} → {t['date_sortie']:%d/%m/%Y}), hypothèses par défaut", fontsize=9.5, y=0.995)
    fig.tight_layout()
    fig.savefig(BUILD / "v_signal.png", dpi=170)
    plt.close(fig)
    return "v_signal.png"


def fig_capital(p, prix, ev) -> str:
    bt = engine.backtest(prix, p)
    d = bt.df
    achat = p.capital * prix.loc[d.index] / prix.loc[d.index].iloc[0]
    fig, ax = plt.subplots(2, 1, figsize=(8.6, 5.4), sharex=True, gridspec_kw={"height_ratios": [2.4, 1]})
    ax[0].plot(d.index, d["capital"], color=BLEU, lw=1.5, label="Stratégie (net de coûts)")
    ax[0].plot(achat.index, achat, color=GRIS, lw=1.2, label="Achat-conservation")
    ax[1].fill_between(d.index, engine.drawdown(d["capital"]) * 100, 0, color=ROUGE, alpha=0.6)
    ax[1].set_ylabel("Drawdown (%)")
    sep = ev["dates"]["debut_test"]
    for a in ax:
        a.axvline(sep, color="#111", ls="--", lw=1)
    ax[0].text(sep, ax[0].get_ylim()[1] * 0.97, "  Test →", va="top", fontsize=8.5)
    ax[0].text(sep, ax[0].get_ylim()[1] * 0.97, "← Réglage  ", va="top", ha="right", fontsize=8.5)
    ax[0].set_ylabel("Capital (USD)")
    ax[0].legend(loc="upper left", frameon=False, fontsize=8.5)
    ax[0].set_title("Courbe de capital et drawdown : la séparation chronologique Réglage / Test")
    fig.suptitle(f"SPY ; capital initial {p.capital:,.0f} USD ; dernière barre {prix.index[-1]:%d/%m/%Y}".replace(",", " "), fontsize=9, y=0.995)
    fig.tight_layout()
    fig.savefig(BUILD / "v_capital.png", dpi=170)
    plt.close(fig)
    return "v_capital.png"


def fig_sensibilite(p, prix) -> str:
    c = robustesse.carte_sensibilite(prix, p)
    piv = c.pivot(index="fenetre", columns="seuil_entree", values="sharpe").sort_index(ascending=False)
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    m = ax.imshow(piv.values, cmap="RdYlGn", aspect="auto", vmin=-np.nanmax(abs(piv.values)), vmax=np.nanmax(abs(piv.values)))
    ax.set_xticks(range(len(piv.columns)), [f"{x:g}" for x in piv.columns])
    ax.set_yticks(range(len(piv.index)), [str(int(x)) for x in piv.index])
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            if not np.isnan(piv.values[i, j]):
                ax.text(j, i, f"{piv.values[i, j]:.2f}".replace(".", ","), ha="center", va="center", fontsize=7.5)
    ax.set_xlabel("Seuil d'entrée |z|")
    ax.set_ylabel("Fenêtre (jours)")
    ax.grid(False)
    fig.colorbar(m, ax=ax, label="Sharpe net (Réglage)")
    ax.set_title("Carte de sensibilité : cherchez un PLATEAU, pas un pic isolé")
    fig.tight_layout()
    fig.savefig(BUILD / "v_sensibilite.png", dpi=170)
    plt.close(fig)
    return "v_sensibilite.png"


def fig_hasard(ev) -> tuple[str, float]:
    h = statistiques.entrees_au_hasard(ev["test"], n_tirages=1000, graine=0)
    assert h is not None
    fig, ax = plt.subplots(figsize=(7.4, 3.6))
    ax.hist(h.rendements * 100, bins=40, color=BLEU_CLAIR, edgecolor="white")
    ax.axvline(h.reel_rendement * 100, color=ORANGE, lw=2, label=f"Stratégie réelle : {pct(h.reel_rendement)}")
    ax.set_xlabel("Rendement net total du Test (%) de 1 000 tirages d'entrées au hasard")
    ax.set_ylabel("Nombre de tirages")
    ax.legend(frameon=False, loc="upper right")
    ax.set_title(f"Face au hasard : p = {h.p_rendement:.3f}".replace(".", ",") + f" (graine {h.graine})")
    fig.tight_layout()
    fig.savefig(BUILD / "v_hasard.png", dpi=170)
    plt.close(fig)
    return "v_hasard.png", h.p_rendement


def fig_cout(ev) -> str:
    c = robustesse.courbe_cout(ev["test"])
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    ax.plot(c["cout_bps"], c["rendement"] * 100, marker="o", color=BLEU)
    ax.axhline(0, color="#111", lw=1)
    ax.set_xlabel("Coût par unité échangée (points de base : frais + glissement)")
    ax.set_ylabel("Rendement net du Test (%)")
    ax.set_title("Robustesse aux coûts : le rendement net baisse quand les coûts montent")
    fig.tight_layout()
    fig.savefig(BUILD / "v_cout.png", dpi=170)
    plt.close(fig)
    return "v_cout.png"


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    p, prix, ev = charger()
    sortie = [fig_signal(p, ev), fig_capital(p, prix, ev), fig_sensibilite(p, prix), fig_hasard(ev)[0], fig_cout(ev)]
    print("OK", ", ".join(sortie), "| cache SPY jusqu'au", prix.index[-1].date())


if __name__ == "__main__":
    main()
