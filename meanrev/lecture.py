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


# ---------------------------------------------------------------------------------------------------- significativité
def lecture_hasard(res) -> list[str]:
    """Interprétation du test « entrées au hasard » : un fait chiffré, sa portée, ses limites."""
    med = float(sorted(res.rendements)[len(res.rendements) // 2])
    out = [f"Avec les mêmes **{res.n_transactions}** transactions ({res.jours_exposes} jours exposés) placées au hasard, le rendement net "
           f"médian est {fmt.pct(med)}. La stratégie réelle fait **{fmt.pct(res.reel_rendement)}**, soit mieux que "
           f"{fmt.nombre(res.percentile_rendement, 1)} % des {fmt.entier(res.n_tirages)} tirages (valeur p ≈ {fmt.nombre(res.p_rendement, 3)})."]
    if res.p_rendement < 0.05:
        out.append("Au seuil usuel de 5 %, ce résultat est **distinguable d'un timing aléatoire** de même durée d'exposition.")
    else:
        out.append("Au seuil usuel de 5 %, ce résultat n'est **pas distinguable d'un timing aléatoire** de même durée d'exposition.")
    if math.isfinite(res.p_sharpe):
        out.append(f"Même lecture sur le Sharpe : {fmt.nombre(res.reel_sharpe)} contre une médiane de "
                   f"{fmt.nombre(float(pd.Series(res.sharpes).median()))} au hasard (p ≈ {fmt.nombre(res.p_sharpe, 3)}).")
    out.append(f"La valeur p ne peut pas descendre sous 1/({fmt.entier(res.n_tirages)} + 1) = {fmt.nombre(1 / (res.n_tirages + 1), 4)} : "
               "« aucun tirage ne fait mieux » ne veut pas dire « impossible ».")
    out.append("Limites : le test neutralise la tendance de l'actif, **pas** l'effet « acheter après une baisse dans un marché haussier » ; "
               "un seul actif, une seule période ; il ne dit rien de l'avenir.")
    return out


def lecture_bootstrap(res) -> list[str]:
    lo, med, hi = res.rendement
    slo, smed, shi = res.sharpe
    out = [f"Rendement net sur le Test : médiane {fmt.pct(med)}, intervalle à 90 % de {fmt.pct(lo)} à {fmt.pct(hi)}.",
           f"Sharpe : médiane {fmt.nombre(smed)}, intervalle à 90 % de {fmt.nombre(slo)} à {fmt.nombre(shi)} ; "
           f"{fmt.pct(res.p_sharpe_non_positif, 1)} des rééchantillons ont un Sharpe ≤ 0."]
    out.append(f"Bootstrap par blocs de {res.bloc} jours ({fmt.entier(res.n_tirages)} tirages). Cet intervalle mesure l'incertitude "
               "d'échantillonnage de cette stratégie sur cette période ; il ne couvre ni le choix des paramètres ni un changement de régime.")
    return out


def lecture_exposition(m_t: dict, ref_t: dict, ref_exp: dict) -> list[str]:
    if not ref_exp:
        return []
    out = [f"La stratégie est investie **{fmt.pct(ref_exp['fraction'], 1)}** du temps. Un achat-conservation réduit à cette même part "
           f"({fmt.pct(ref_exp['fraction'], 1)} de l'actif, le reste en liquidités à 0 %) ferait {fmt.pct(ref_exp['rendement'])} ; "
           f"la stratégie fait {fmt.pct(m_t['rendement_total'])}."]
    if _ok(ref_t["rendement_total"]):
        sens = "inférieur" if m_t["rendement_total"] < ref_t["rendement_total"] else "supérieur"
        out.append(f"Face à l'achat-conservation **intégral** ({fmt.pct(ref_t['rendement_total'])}), le rendement de la stratégie est {sens} : "
                   "être investi tout le temps compte autant que le choix des dates.")
    out.append(f"Rendement moyen par jour exposé : stratégie {fmt.pct(ref_exp['jour_expose_strategie'], 3)} net, "
               f"actif sur ces mêmes jours {fmt.pct(ref_exp['jour_expose_actif'], 3)} brut, actif un jour quelconque "
               f"{fmt.pct(ref_exp['jour_quelconque_actif'], 3)}.")
    out.append("La référence à exposition égale est calculée sans coût de rééquilibrage (hypothèse favorable à la référence).")
    return out


def lecture_walk_forward(synth: dict, tab: pd.DataFrame) -> list[str]:
    if not synth:
        return []
    o, f, b = synth["opt"], synth["fixe"], synth["bh"]
    n = synth["n_fenetres"]
    out = [f"**{n}** fenêtres (réglage sur {synth['train']} jours, évaluation sur {synth['test']} jours). Hors échantillon chaîné : "
           f"réglage réoptimisé {fmt.pct(o['rendement'])} (Sharpe {fmt.nombre(o['sharpe'])}), réglage fixe {fmt.pct(f['rendement'])} "
           f"(Sharpe {fmt.nombre(f['sharpe'])}), achat-conservation {fmt.pct(b['rendement_total'])} (Sharpe {fmt.nombre(b['sharpe'])})."]
    out.append(f"{synth['fenetres_positives']} fenêtres sur {n} ont un rendement net positif ; "
               f"{synth['fenetres_gagnantes_vs_bh']} sur {n} battent l'achat-conservation.")
    mieux = "meilleur" if o["rendement"] > f["rendement"] else "moins bon"
    out.append(f"Réoptimiser à chaque fenêtre donne un résultat {mieux} que de garder les réglages fixes ({synth['reglages_distincts']} réglages "
               "différents choisis) : choisir sur le passé récent n'a d'intérêt que si ce choix se confirme hors échantillon.")
    if synth["replis"]:
        out.append(f"{synth['replis']} fenêtre(s) sans réglage éligible : les réglages fixes ont été utilisés.")
    out.append("Limites : une fenêtre d'un an ne contient que quelques transactions (bruit élevé) ; grille de 18 combinaisons fixée à l'avance ; "
               "les premières années servent seulement d'entraînement.")
    return out
