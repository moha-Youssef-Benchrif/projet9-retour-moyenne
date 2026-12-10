"""Fiche PDF d'une page : question, méthode, résultat, limites. Générée à la demande avec matplotlib (déjà une dépendance du projet).

Elle ne contient que ce que l'application affiche : hypothèses courantes, métriques du Réglage et du Test, courbe de capital et
lectures calculées. Aucune phrase de conclusion « la stratégie marche » : même ton prudent que le reste de l'application.
"""
from __future__ import annotations

import io
import textwrap
from typing import Any

from . import config, fmt

LIMITES = [
    "Projet éducatif : ce document n'est pas un conseil en investissement. Une performance passée ne garantit pas les performances futures.",
    "Un seul actif et une seule période de Test : un résultat hors échantillon ne dit pas ce que donnerait une autre période.",
    "Frais, slippage et prix d'exécution sont des hypothèses saisies, non mesurées. Le coût d'emprunt du short n'est modélisé que si l'on le saisit.",
    "Données : Yahoo Finance via yfinance, source gratuite et non officielle, sans garantie de continuité.",
]


def _tableau_hypotheses(p: Any) -> list[tuple[str, str]]:
    return [
        ("Fenêtre glissante", f"{p.fenetre} jours"),
        ("Entrée", f"z ≤ −{fmt.nombre(p.seuil_entree, 1)}" + (f" ou ≥ +{fmt.nombre(p.seuil_entree, 1)}" if p.mode == "long_short" else "")),
        ("Sortie", f"|z| ≤ {fmt.nombre(p.seuil_sortie, 1)}"),
        ("Stops", (f"|z| ≥ {fmt.nombre(p.stop_z, 1)}" if p.stop_z else "pas de stop z") + " · " + (f"perte ≥ {fmt.pct(p.stop_perte_pct, 0)}" if p.stop_perte_pct else "pas de stop de perte")),
        ("Durée maximale", f"{p.duree_max} jours" if p.duree_max else "désactivée"),
        ("Stratégie", "long seulement" if p.mode == "long_only" else "long/short"),
        ("Coûts", f"{fmt.nombre(p.frais_bps, 1)} + {fmt.nombre(p.slippage_bps, 1)} bps par unité échangée"),
        ("Exécution", "clôture du signal" if p.execution == "cloture" else "ouverture suivante"),
        ("Décalage", f"{p.decalage} barre" + ("s" if p.decalage > 1 else "")),
        ("Réglage / Test", f"{fmt.pct(p.part_reglage, 0)} / {fmt.pct(1 - p.part_reglage, 0)} (chronologique)"),
    ]


def fiche_pdf(ticker: str, libelle_actif: str, p: Any, dates: dict, m_r: dict, m_t: dict, ref_r: dict, ref_t: dict,
              capital_r: Any, capital_t: Any, lectures: list[str], derniere_barre: str, source_statut: str, date_generation: str = "") -> bytes:
    """Renvoie les octets d'un PDF A4 d'une page. `capital_r` / `capital_t` : courbes de capital (pandas.Series) du Réglage et du Test."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    encre, gris, ardoise = "#111111", "#4A4A4A", "#64748B"
    fig = plt.figure(figsize=(8.27, 11.69))   # A4 portrait
    fig.patch.set_facecolor("#FFFFFF")
    plt.rcParams["font.family"] = "DejaVu Sans"

    def texte(x: Any, y: Any, s: Any, taille: Any = 9, couleur: Any = encre, poids: Any = "normal", **kw: Any) -> None:
        fig.text(x, y, s, fontsize=taille, color=couleur, fontweight=poids, va="top", **kw)

    texte(0.07, 0.965, "PROJET ÉDUCATIF · ANALYSE HISTORIQUE", 7.5, gris, "bold")
    texte(0.07, 0.948, "Trading par retour à la moyenne", 21, encre, "bold")
    texte(0.07, 0.918, f"{ticker} — {libelle_actif}. Dernière barre : {derniere_barre} ({source_statut}).", 9, gris)
    texte(0.07, 0.894, "Question : un prix qui s'écarte de sa moyenne récente y revient-il assez\npour gagner de l'argent, une fois les coûts payés ?", 9.5, encre, "bold", linespacing=1.5)

    # --- méthode et hypothèses
    texte(0.07, 0.850, "Méthode et hypothèses", 10.5, encre, "bold")
    y = 0.828
    for libelle, valeur in _tableau_hypotheses(p):
        texte(0.07, y, libelle, 8.3, gris)
        texte(0.27, y, valeur, 8.3, encre)
        y -= 0.0165

    # --- résultats (tableau)
    x0 = 0.55
    texte(x0, 0.850, "Résultats", 10.5, encre, "bold")
    ent = [("", "Réglage", "Test", "Réf. Test")]
    ent += [("Rendement net", fmt.pct(m_r["rendement_total"]), fmt.pct(m_t["rendement_total"]), fmt.pct(ref_t["rendement_total"])),
            ("Sharpe", fmt.nombre(m_r["sharpe"]), fmt.nombre(m_t["sharpe"]), fmt.nombre(ref_t["sharpe"])),
            ("Perte maximale", fmt.pct(m_r["max_drawdown"]), fmt.pct(m_t["max_drawdown"]), fmt.pct(ref_t["max_drawdown"])),
            ("Transactions", fmt.entier(m_r["nb_transactions"]), fmt.entier(m_t["nb_transactions"]), "—"),
            ("Taux de gain", fmt.pct(m_r["taux_gain"], 0), fmt.pct(m_t["taux_gain"], 0), "—"),
            ("Temps exposé", fmt.pct(m_r["exposition_temps"], 0), fmt.pct(m_t["exposition_temps"], 0), "100 %")]
    y = 0.828
    for i, (a, b, c, d) in enumerate(ent):
        poids = "bold" if i == 0 else "normal"
        couleur = gris if i == 0 else encre
        texte(x0, y, a, 8.3, gris, poids)
        for dx, v in zip((0.17, 0.25, 0.33), (b, c, d), strict=True):
            texte(x0 + dx + 0.07, y, v, 8.3, couleur, poids, ha="right")
        y -= 0.0185
    texte(x0, y - 0.004, f"Réglage {dates['debut_reglage'].date()} → {dates['fin_reglage'].date()}", 7.3, gris)
    texte(x0, y - 0.018, f"Test {dates['debut_test'].date()} → {dates['fin_test'].date()} (hors échantillon)", 7.3, gris)
    texte(x0, y - 0.032, "Réf. = achat-conservation, un seul coût d'entrée.", 7.3, gris)

    # --- courbe de capital
    ax = fig.add_axes((0.09, 0.425, 0.84, 0.19))
    ax.patch.set_alpha(0)
    if capital_r is not None and len(capital_r) and capital_t is not None and len(capital_t):
        ax.plot(capital_r.index, capital_r.values, color=ardoise, lw=1.2, label="Stratégie — Réglage")
        ax.plot(capital_t.index, capital_t.values / p.capital * capital_r.iloc[-1], color=encre, lw=1.4, label="Stratégie — Test")
        ax.axvline(capital_t.index[0], color=gris, ls="--", lw=0.8)
    ax.set_title("Capital net (frais et slippage déduits)", loc="left", fontsize=9.5, color=encre, fontweight="bold")
    ax.tick_params(labelsize=7.5, colors=gris)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", ls=":", color="#CCCCCC")
    ax.legend(fontsize=7.5, frameon=False, loc="upper left")

    # --- ce que montrent les chiffres
    y = 0.385
    texte(0.07, y, "Ce que montrent les chiffres", 10.5, encre, "bold")
    y -= 0.024
    for phrase in lectures[:5]:
        for k, ligne in enumerate(textwrap.wrap(phrase.replace("**", ""), 118)):
            texte(0.07, y, ("• " if k == 0 else "  ") + ligne, 8.2, encre)
            y -= 0.0155
        y -= 0.004

    # --- limites
    y -= 0.012
    texte(0.07, y, "Limites", 10.5, encre, "bold")
    y -= 0.022
    for lim in LIMITES:
        for k, ligne in enumerate(textwrap.wrap(lim, 118)):
            texte(0.07, y, ("• " if k == 0 else "  ") + ligne, 8, gris)
            y -= 0.0145
    pied = f"Application « Retour à la moyenne » · données {config.SERIE_PRIX} · fiche générée automatiquement" + (f" le {date_generation}" if date_generation else "")
    texte(0.07, 0.03, pied, 7, gris)

    tampon = io.BytesIO()
    with PdfPages(tampon) as pdf:
        pdf.savefig(fig)
        pdf.infodict()["Title"] = f"Fiche — retour à la moyenne ({ticker})"
        pdf.infodict()["Subject"] = "Projet éducatif, pas un conseil en investissement"
    plt.close(fig)
    return tampon.getvalue()
