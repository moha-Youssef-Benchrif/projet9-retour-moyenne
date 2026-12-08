"""Lectures automatiques des tableaux : phrases construites à partir des chiffres affichés, sans appel à Streamlit.

Principe d'honnêteté : chaque phrase décrit ce que les chiffres montrent (faits), signale la fragilité statistique quand
l'échantillon est petit, et ne conclut jamais qu'une stratégie « marche » ou « est rentable ».
"""
from __future__ import annotations

import math

import pandas as pd

from . import fmt

SEUIL_TRANSACTIONS = 30   # en dessous, trop peu de transactions pour conclure (même seuil que l'avertissement de la page)


def _ok(x) -> bool:
    return x is not None and not (isinstance(x, float) and math.isnan(x))


# ---------------------------------------------------------------------------------------------------- en-tête
def puces_methode(p) -> list[tuple[str, str]]:
    """Réglages courants résumés en pastilles (libellé, valeur) pour l'en-tête ; reflète les hypothèses saisies."""
    entree = f"z ≤ −{fmt.nombre(p.seuil_entree, 1)}" + (f" ou ≥ +{fmt.nombre(p.seuil_entree, 1)}" if p.mode == "long_short" else "")
    return [
        ("Série", "Adj Close"),
        ("Fenêtre", f"{p.fenetre} jours"),
        ("Entrée", entree),
        ("Sortie", f"|z| ≤ {fmt.nombre(p.seuil_sortie, 1)}"),
        ("Exécution", f"t + {p.decalage}"),
        ("Coûts", f"{fmt.nombre(p.frais_bps + p.slippage_bps, 1)} pb par unité échangée"),
        ("Réglage / Test", f"{p.part_reglage:.0%} / {1 - p.part_reglage:.0%}".replace("%", fmt.ESPACE + "%")),
    ]


def methode(p) -> str:
    """Résumé de méthode en markdown, calculé à partir des hypothèses courantes (pas un texte figé)."""
    sens = "achat seulement" if p.mode == "long_only" else "achat et vente à découvert (coût d'emprunt non modélisé)"
    return (
        f"1. **Mesure** — z = (prix − moyenne) / écart-type, sur les **{p.fenetre}** dernières barres, jour inclus.\n"
        f"2. **Signal** — {sens} quand z franchit **{fmt.nombre(p.seuil_entree, 1)}** écarts-types vers l'extérieur ; "
        f"sortie quand |z| redevient ≤ **{fmt.nombre(p.seuil_sortie, 1)}**. Stops : |z| ≥ {fmt.nombre(p.stop_z, 1)}"
        f" ; perte ≥ {p.stop_perte_pct:.0%} ; durée ≥ {p.duree_max} jours (0 = désactivé).\n"
        f"3. **Causalité** — le signal de la clôture t n'agit qu'à t + {p.decalage} : aucune information future.\n"
        f"4. **Coûts** — {fmt.nombre(p.frais_bps, 1)} pb de frais + {fmt.nombre(p.slippage_bps, 1)} pb de slippage "
        "à chaque unité échangée.\n"
        f"5. **Validation** — découpage chronologique : {p.part_reglage:.0%} Réglage, le reste Test (hors échantillon).\n\n"
        "Valeurs saisies comme hypothèses, non optimisées sur le Test. Projet éducatif : ce n'est pas un conseil en investissement."
    )


# ---------------------------------------------------------------------------------------------------- lectures
def lecture_transactions(tr: pd.DataFrame) -> list[str]:
    """Faits tirés des transactions clôturées : taux de gain, extrêmes, raisons de sortie."""
    cl = tr[tr["statut"] == "clôturée"] if not tr.empty else tr
    n = len(cl)
    if n == 0:
        return ["Aucune transaction clôturée sur la période : rien à résumer."]
    gagnantes = int((cl["resultat_net"] > 0).sum())
    moy = float(cl["rendement_net"].mean())
    out = [f"**{fmt.entier(n)}** transaction(s) clôturée(s), dont **{gagnantes}** gagnante(s) "
           f"({fmt.pct(gagnantes / n, 0)}). Rendement net moyen par transaction : {fmt.pct(moy)}."]
    best, pire = cl["resultat_net"].max(), cl["resultat_net"].min()
    out.append(f"Meilleure : {fmt.nombre(best)} USD ; pire : {fmt.nombre(pire)} USD ; "
               f"somme nette : {fmt.nombre(float(cl['resultat_net'].sum()))} USD.")
    raisons = cl["raison_sortie"].value_counts()
    if len(raisons):
        out.append("Raisons de sortie : " + ", ".join(f"{r} ({fmt.entier(k)})" for r, k in raisons.items()) + ".")
    if n < SEUIL_TRANSACTIONS:
        out.append(f"Seulement {n} transactions (< {SEUIL_TRANSACTIONS}) : ces moyennes sont fragiles, une seule transaction peut les déplacer.")
    return out


def lecture_reglage_test(m_r: dict, m_t: dict, ref_r: dict, ref_t: dict) -> list[str]:
    """Compare Test et Réglage, puis le Test à l'achat-conservation ; signale la fragilité statistique."""
    out = []
    r_t, r_ref = m_t["rendement_total"], ref_t["rendement_total"]
    if _ok(r_t) and _ok(r_ref):
        sens = "inférieur" if r_t < r_ref else "supérieur"
        out.append(f"Sur le **Test**, rendement net {fmt.pct(r_t)} contre {fmt.pct(r_ref)} pour l'achat-conservation "
                   f"({fmt.points(r_t - r_ref)}) : résultat {sens} à la référence en rendement.")
    d_t, d_ref = m_t["max_drawdown"], ref_t["max_drawdown"]
    if _ok(d_t) and _ok(d_ref):
        out.append(f"Perte maximale : {fmt.pct(d_t)} contre {fmt.pct(d_ref)} pour la référence "
                   f"(temps exposé : {fmt.pct(m_t['exposition_temps'], 0)}). "
                   "Une exposition faible explique en partie un risque plus faible comme un rendement plus faible.")
    s_r, s_t = m_r["sharpe"], m_t["sharpe"]
    if _ok(s_r) and _ok(s_t):
        out.append(f"Sharpe : {fmt.nombre(s_r)} en Réglage, {fmt.nombre(s_t)} en Test ({fmt.ecart(s_t - s_r)}). "
                   "Un écart marqué signale un risque de surajustement ou un changement de régime.")
    nt = m_t["nb_transactions"]
    if nt < SEUIL_TRANSACTIONS:
        out.append(f"Seulement {nt} transaction(s) en Test (< {SEUIL_TRANSACTIONS}) : aucune conclusion statistique possible.")
    else:
        out.append(f"{nt} transactions en Test : suffisant pour décrire, pas pour prouver (aucun test de significativité n'est réalisé ici).")
    return out


def lecture_comparaison(lignes: list[dict]) -> list[str]:
    """`lignes` : dicts avec « Actif », « Rendement net », « Sharpe », « Transactions » (valeurs numériques du Test)."""
    valides = [r for r in lignes if _ok(r.get("Rendement net"))]
    if not valides:
        return ["Aucun actif comparable : téléchargez d'abord les données."]
    haut = max(valides, key=lambda r: r["Rendement net"])
    bas = min(valides, key=lambda r: r["Rendement net"])
    out = [f"Rendement net de Test le plus haut : **{haut['Actif']}** ({fmt.pct(haut['Rendement net'])}) ; "
           f"le plus bas : **{bas['Actif']}** ({fmt.pct(bas['Rendement net'])})."]
    neg = [r["Actif"] for r in valides if r["Rendement net"] < 0]
    out.append("Rendement net négatif en Test pour : " + ", ".join(neg) + "." if neg
               else "Aucun actif n'a un rendement net négatif en Test avec ces hypothèses.")
    peu = [r["Actif"] for r in valides if r["Transactions"] < SEUIL_TRANSACTIONS]
    if peu:
        out.append(f"Moins de {SEUIL_TRANSACTIONS} transactions pour : " + ", ".join(peu) + " — comparaison fragile.")
    out.append("Les actifs diffèrent par leur tendance sur la période : un classement ne dit pas quel actif « se prête » au retour à la moyenne.")
    return out


def lecture_regimes(perf: pd.DataFrame) -> list[str]:
    """Meilleur et pire régimes parmi ceux dont l'échantillon est suffisant ; nombre de régimes fragiles."""
    if perf.empty:
        return []
    fiables = perf[perf["fiable"]]
    out = []
    if len(fiables) >= 2:
        h, b = fiables.loc[fiables["rendement_net_cumule"].idxmax()], fiables.loc[fiables["rendement_net_cumule"].idxmin()]
        out.append(f"Parmi les régimes à échantillon suffisant : meilleur rendement cumulé en **{h['regime']}** "
                   f"({fmt.pct(h['rendement_net_cumule'])}), pire en **{b['regime']}** ({fmt.pct(b['rendement_net_cumule'])}).")
    elif len(fiables) == 1:
        out.append(f"Un seul régime a un échantillon suffisant ({fiables.iloc[0]['regime']}) : pas de comparaison possible.")
    else:
        out.append("Aucun régime n'a un échantillon suffisant : aucune comparaison n'est fiable.")
    n_fragiles = int((~perf["fiable"]).sum())
    if n_fragiles:
        out.append(f"{n_fragiles} régime(s) fragile(s) (jours exposés insuffisants) : chiffres indicatifs, à ne pas interpréter.")
    return out


def statut_echantillon(fiable: bool) -> str:
    """Pastille de statut d'une ligne de tableau."""
    return "● Suffisant" if fiable else "○ Fragile"


def lecture_trace(trace: pd.DataFrame) -> list[str]:
    """Résumé du journal de téléchargements : issues des tentatives et dernière tentative."""
    if trace.empty:
        return []
    n = len(trace)
    cnt = trace["statut"].value_counts()
    out = [f"**{fmt.entier(n)}** tentative(s) consignée(s) : {fmt.entier(cnt.get('a_jour', 0))} téléchargement(s) réussi(s) "
           f"(`a_jour`), {fmt.entier(cnt.get('cache', 0))} lecture(s) du cache après échec, "
           f"{fmt.entier(cnt.get('aucune', 0))} sans aucune donnée."]
    der = trace.iloc[-1]
    out.append(f"Dernière tentative : **{der['actif']}**, statut `{der['statut']}`, dernière barre {der['derniere_barre']}.")
    if cnt.get("cache", 0) or cnt.get("aucune", 0):
        out.append("Une ligne `cache` signifie que le téléchargement a échoué et que les données affichées datent d'une collecte précédente.")
    return out


def lecture_hypotheses(tab: pd.DataFrame) -> list[str]:
    """Rappelle la nature des valeurs du tableau des hypothèses (choisies, pas mesurées)."""
    if tab.empty:
        return []
    saisies = int((tab["Statut"] == "hypothèse saisie").sum())
    return [f"**{saisies}** valeur(s) sur {len(tab)} sont des hypothèses saisies : ce sont des choix, pas des mesures de marché.",
            "Aucune n'a été ajustée après observation du Test ; les modifier dans la barre latérale recalcule tout, "
            "mais choisir une valeur parce qu'elle améliore le Test le contaminerait."]
