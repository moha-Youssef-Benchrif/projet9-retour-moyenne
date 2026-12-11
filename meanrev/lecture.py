"""Lectures automatiques des tableaux : phrases construites à partir des chiffres affichés, sans appel à Streamlit.

Principe d'honnêteté : chaque phrase décrit ce que les chiffres montrent (faits), signale la fragilité statistique quand
l'échantillon est petit, et ne conclut jamais qu'une stratégie « marche » ou « est rentable ».
"""
from __future__ import annotations

import math
from typing import Any, cast

import pandas as pd

from . import fmt

SEUIL_TRANSACTIONS = 30   # en dessous, trop peu de transactions pour conclure (même seuil que l'avertissement de la page)


def _ok(x: Any) -> bool:
    return x is not None and not (isinstance(x, float) and math.isnan(x))


# ---------------------------------------------------------------------------------------------------- en-tête
def puces_methode(p: Any) -> list[tuple[str, str]]:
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


def methode(p: Any) -> str:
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
        h, b = cast(Any, fiables).loc[fiables["rendement_net_cumule"].idxmax()], cast(Any, fiables).loc[fiables["rendement_net_cumule"].idxmin()]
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
           f"(`a_jour`), {fmt.entier(cnt.get('cache', 0))} lecture(s) du cache après échec, {fmt.entier(cnt.get('secours', 0))} repli(s) sur la source de secours, "
           f"{fmt.entier(cnt.get('aucune', 0))} sans aucune donnée."]
    der = trace.iloc[-1]
    out.append(f"Dernière tentative : **{der['actif']}**, statut `{der['statut']}`, dernière barre {der['derniere_barre']}.")
    if cnt.get("cache", 0) or cnt.get("aucune", 0):
        out.append("Une ligne `cache` signifie que le téléchargement a échoué et que les données affichées datent d'une collecte précédente.")
    if cnt.get("secours", 0):
        out.append("Une ligne `secours` signifie que Yahoo a échoué et que les prix viennent de Stooq, **non ajustés des dividendes** : à ne pas comparer à la série Yahoo.")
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
def lecture_hasard(res: Any) -> list[str]:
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


def lecture_bootstrap(res: Any) -> list[str]:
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


# ---------------------------------------------------------------------------------------------------- robustesse (phase 2)
SEUIL_PIC = 0.25   # écart de Sharpe entre la meilleure cellule et la moyenne de ses voisines au-delà duquel on parle de « pic » (choix arbitraire)


def lecture_sensibilite(stab: dict, p: Any) -> list[str]:
    """Stabilité de la carte fenêtre × seuil, calculée sur le Réglage : plateau ou pic isolé, sans choisir de paramètres."""
    if not stab or not stab.get("n_fiables"):
        return ["Aucune cellule de la grille n'a assez de transactions : la carte ne dit rien de fiable."]
    out = [f"**{stab['n_fiables']}** cellules sur {stab['n_cellules']} ont au moins 10 transactions. Leur Sharpe va de {fmt.nombre(stab['minimum'])} à "
           f"{fmt.nombre(stab['maximum'])} (médiane {fmt.nombre(stab['mediane'])}) ; **{fmt.pct(stab['part_positive'], 0)}** sont positives."]
    b = stab.get("base")
    if b and b["fiable"]:
        out.append(f"Le réglage courant (fenêtre {b['fenetre']}, seuil {fmt.nombre(b['seuil_entree'], 1)}) a un Sharpe de {fmt.nombre(b['sharpe'])} "
                   f"et se classe **{b['rang']}ᵉ sur {stab['n_fiables']}** sur le Réglage.")
    elif b:
        out.append(f"Le réglage courant (fenêtre {b['fenetre']}, seuil {fmt.nombre(b['seuil_entree'], 1)}) compte {b['transactions']} transaction(s) : "
                   "trop peu pour être classé.")
    m = stab["meilleure"]
    ecart = stab.get("ecart_pic_voisins")
    if _ok(ecart):
        forme = (f"se détache de ses voisines (écart moyen {fmt.ecart(ecart)} de Sharpe, au-delà de {fmt.nombre(SEUIL_PIC)}) : "
                 "un pic isolé est un signe de réglage dû au hasard" if cast(float, ecart) > SEUIL_PIC
                 else f"reste proche de ses voisines (écart moyen {fmt.ecart(ecart)}) : la zone est plutôt un plateau")
        out.append(f"La meilleure cellule (fenêtre {m['fenetre']}, seuil {fmt.nombre(m['seuil_entree'], 1)}, Sharpe {fmt.nombre(m['sharpe'])}) {forme}.")
    else:
        out.append(f"La meilleure cellule (fenêtre {m['fenetre']}, seuil {fmt.nombre(m['seuil_entree'], 1)}) n'a pas de voisine fiable à comparer.")
    if stab["maximum"] < 0.5:
        out.append("Même la meilleure cellule garde un Sharpe faible (< 0,5) : aucune zone de la grille ne montre un avantage net sur le Réglage.")
    out.append("Limites : carte calculée sur le **Réglage seulement** ; elle sert à juger la stabilité, pas à choisir un réglage. Choisir la meilleure cellule "
               f"puis lire le Test serait un essai parmi {stab['n_cellules']} : le Test ne serait plus hors échantillon.")
    return out


def lecture_cout(eq_zero: dict, eq_bh: dict, cout_courant: float, turnover: float, rendement_courant: float) -> list[str]:
    """Distance de sécurité sur les coûts : à partir de quel coût le rendement net s'annule-t-il, ou passe-t-il sous l'achat-conservation ?"""
    out = [f"Hypothèse courante : **{fmt.nombre(cout_courant, 1)} bps** par unité échangée (soit {fmt.nombre(2 * cout_courant, 1)} bps par aller-retour). "
           f"La stratégie échange environ {fmt.nombre(turnover, 1)} unités d'exposition par an."]
    if eq_zero.get("etat") == "ok":
        mult = eq_zero["bps"] / cout_courant if cout_courant > 0 else math.inf
        suite = f", soit {fmt.nombre(mult, 1)} fois l'hypothèse courante" if math.isfinite(mult) else ""
        out.append(f"Le rendement net s'annule vers **{fmt.nombre(eq_zero['bps'], 0)} bps** par unité échangée{suite}.")
    elif eq_zero.get("etat") == "jamais":
        out.append("Même **sans aucun coût**, le rendement brut de la stratégie n'est pas positif sur cette période : les coûts ne sont pas la cause du résultat.")
    elif eq_zero.get("etat") == "au_dela":
        out.append(f"Le rendement net reste positif même à {fmt.nombre(eq_zero['bps'], 0)} bps par unité échangée.")
    if eq_bh.get("etat") == "ok":
        out.append(f"Il passe sous le rendement de l'achat-conservation à **{fmt.nombre(eq_bh['bps'], 0)} bps**.")
    elif eq_bh.get("etat") == "jamais":
        out.append("Même à coût nul, le rendement reste inférieur à celui de l'achat-conservation : aucun niveau de coût n'explique cet écart.")
    elif eq_bh.get("etat") == "au_dela":
        out.append(f"Le rendement reste supérieur à l'achat-conservation même à {fmt.nombre(eq_bh['bps'], 0)} bps.")
    out.append("Limites : coût linéaire et constant (pas d'écart achat-vendre variable, pas d'impact de marché), appliqué au Test ; un coût d'équilibre "
               "est une marge de sécurité observée sur le passé, pas une prévision.")
    return out


def lecture_executions(tab: pd.DataFrame) -> list[str]:
    """Compare les conventions d'exécution (écarts en points de rendement net)."""
    if tab.empty:
        return []
    def val(nom: Any, periode: Any) -> Any:
        r = tab[(tab["Exécution"].str.startswith(nom)) & (tab["Période"] == periode)]
        return float(r["Rendement net"].iloc[0]) if len(r) else math.nan
    out = []
    base_t, base_r = val("Clôture du jour", "Test"), val("Clôture du jour", "Réglage")
    for nom, titre in (("Ouverture", "l'ouverture de la barre suivante"), ("Clôture de la barre", "la clôture de la barre suivante (2 barres)")):
        t, r = val(nom, "Test"), val(nom, "Réglage")
        if not _ok(t):
            continue
        out.append(f"Exécuter à {titre} donne **{fmt.pct(t)}** sur le Test ({fmt.points(t - base_t)} par rapport à la base {fmt.pct(base_t)}) "
                   f"et {fmt.pct(r)} sur le Réglage ({fmt.points(r - base_r)} par rapport à {fmt.pct(base_r)}).")
    if not any(tab["Exécution"].str.startswith("Ouverture")):
        out.append("Les prix d'ouverture ne sont pas en cache : la variante « ouverture » n'est pas calculée (bouton de collecte ci-dessus).")
    out.append("Limites : l'ouverture est un prix d'ouverture de marché, pas un prix d'exécution garanti ; les stops restent évalués sur les clôtures ; "
               "la différence entre exécutions est mesurée sur UNE série et UNE période.")
    return out


def lecture_annees(tab: pd.DataFrame) -> list[str]:
    """Résumé année par année : régularité du résultat, années négatives, années de crise du plan."""
    if tab.empty:
        return []
    n = len(tab)
    pos = int((tab["Stratégie"] > 0).sum())
    bat = int((tab["Stratégie"] > tab["Achat-conservation"]).sum())
    out = [f"La stratégie est positive **{pos} années sur {n}** et fait mieux que l'achat-conservation **{bat} années sur {n}**."]
    neg: Any = tab[tab["Stratégie"] <= 0]
    if len(neg):
        out.append("Années négatives : " + ", ".join(f"{int(r.Année)} ({fmt.pct(r.Stratégie)})" for r in neg.itertuples()) + ".")
    for an in (2008, 2020, 2022):
        r: Any = tab[tab["Année"] == an]
        if len(r):
            r = r.iloc[0]
            out.append(f"**{an}** : stratégie {fmt.pct(r['Stratégie'])}, achat-conservation {fmt.pct(r['Achat-conservation'])}, "
                       f"exposée {fmt.pct(r['Temps exposé'], 0)} du temps, {int(r['Transactions'])} transaction(s).")
    out.append("Une année où l'actif baisse et où la stratégie perd moins s'explique en partie par un faible temps exposé : ce n'est pas, à elle seule, "
               "la preuve d'une protection. Les années de crise sont peu nombreuses : trois années ne permettent pas de conclure sur le comportement en crise.")
    return out


def lecture_regles(tab: pd.DataFrame) -> list[str]:
    """Règles de signal : ce que montrent les chiffres, sans désigner de « meilleure » règle."""
    if tab.empty:
        return []
    test = tab[tab["Période"] == "Test"]
    reg = tab[tab["Période"] == "Réglage"]
    base = test.iloc[0]
    out = [f"Sur le Test, la règle de base ({base['Règle']}) a un rendement net de **{fmt.pct(base['Rendement net'])}** avec **{int(base['Transactions'])}** transaction(s)."]
    for _, r in test.iloc[1:].iterrows():
        out.append(f"**{r['Règle']}** : {fmt.pct(r['Rendement net'])} net, {int(r['Transactions'])} transaction(s), valeur p {fmt.nombre(r['Valeur p (hasard)'], 3)}.")
    meilleure_reglage = cast(Any, reg).loc[reg["Rendement net"].idxmax(), "Règle"]
    meilleure_test = cast(Any, test).loc[test["Rendement net"].idxmax(), "Règle"]
    if meilleure_reglage != meilleure_test:
        out.append(f"Le classement change entre les deux périodes (premier sur le Réglage : {meilleure_reglage} ; sur le Test : {meilleure_test}) : "
                   "un classement de règles ne se transporte pas d'une période à l'autre.")
    peu = [r["Règle"] for _, r in test.iterrows() if r["Transactions"] < 30]
    if peu:
        out.append("Moins de 30 transactions sur le Test pour : " + ", ".join(peu) + " ; les écarts entre règles sont alors fragiles.")
    out.append("Les seuils (entrée, sortie, stops) sont ceux de la barre latérale pour les trois règles ; ils ont été pensés pour le z-score, ce qui peut "
               "désavantager les autres règles. Cette comparaison ne choisit rien : elle mesure si l'écart de la règle de base tient face à des déclencheurs plus simples.")
    return out


def lecture_pires_jours(tab: pd.DataFrame, synth: dict, periode: str) -> list[str]:
    """Pires jours du marché : constat sur des jours passés, sans promesse de protection."""
    if tab.empty or not synth:
        return []
    n, ne = synth["n"], synth["n_exposes"]
    out = [f"Sur la période {periode}, le pire jour de l'actif est à **{fmt.pct(synth['pire_jour_actif'])}**. Sur les **{n}** pires jours, la stratégie était exposée **{ne}** fois."]
    out.append(f"Effet cumulé de ces {n} jours : actif **{fmt.pct(synth['effet_actif'])}**, stratégie nette **{fmt.pct(synth['effet_strategie'])}**.")
    if ne == 0:
        out.append("La stratégie n'était exposée à aucun de ces jours : elle a seulement payé d'éventuels coûts de sortie.")
    elif ne > n / 2:
        out.append("La stratégie était exposée à plus de la moitié de ces jours : acheter une baisse expose aux baisses qui continuent.")
    out.append("Les jours exposés sont ceux où une baisse avait déclenché un achat la veille : une stratégie de retour à la moyenne n'évite pas les chutes qui s'enchaînent. "
               "Ces jours sont passés ; ils ne disent rien de la réaction à un krach futur.")
    return out


def lecture_ordre(res: Any) -> list[str]:
    """Ordre des transactions : ce que montrent les chiffres, sans promettre de borne sur le risque futur."""
    if res is None:
        return []
    lo, med, hi = res.perte_quantiles
    s50, s95, smax = res.serie_quantiles
    out = [f"Les **{res.n_transactions}** transactions clôturées du Test donnent le même rendement total (**{fmt.pct(res.rendement_total)}**) dans n'importe quel ordre ; "
           "seul le chemin change."]
    out.append(f"Dans l'ordre réel, la perte maximale à la clôture des transactions est de **{fmt.pct(res.perte_observee)}**. Sur les tirages d'ordre : "
               f"médiane {fmt.pct(med)}, cas défavorable (5 % des tirages) {fmt.pct(lo)} ; **{fmt.pct(res.part_plus_severe, 0)}** des tirages sont plus sévères que l'ordre réel.")
    out.append(f"Plus longue série de transactions perdantes : **{res.serie_observee}** dans l'ordre réel ; sur les tirages, médiane {s50:.0f}, "
               f"95 % des tirages jusqu'à {s95:.0f}, maximum {smax:.0f}.")
    if res.part_plus_severe > 0.5:
        out.append("Plus de la moitié des ordres alternatifs sont plus sévères que l'ordre réel : l'historique observé a été relativement clément.")
    out.append("La courbe ne tient compte que de la clôture des transactions : la perte maximale journalière de la page Drawdown est plus profonde. "
               "Les tirages réarrangent les transactions passées ; ils ne bornent pas le risque futur.")
    return out


def lecture_coupures(tab: pd.DataFrame) -> list[str]:
    """Sensibilité à la coupure Réglage/Test : ce que montrent les chiffres, sans désigner de « bonne » coupure."""
    if tab.empty:
        return []
    lignes: list[dict[str, Any]] = cast(Any, tab).to_dict("records")
    sous = [r for r in lignes if r["Rendement net"] < r["Achat-conservation"]]
    pos = [r for r in lignes if r["Rendement net"] > 0]
    mini, maxi = min(lignes, key=lambda r: float(r["Rendement net"])), max(lignes, key=lambda r: float(r["Rendement net"]))
    out = [f"Sur {len(lignes)} dates de coupure, le rendement net du Test va de **{fmt.pct(mini['Rendement net'])}** "
           f"(part de Réglage {fmt.pct(mini['Part Réglage'], 0)}) à **{fmt.pct(maxi['Rendement net'])}** (part {fmt.pct(maxi['Part Réglage'], 0)}). "
           f"Il est positif pour {len(pos)} coupure(s) sur {len(lignes)}."]
    out.append(f"Face à l'achat-conservation sur la même période, la stratégie fait moins bien pour {len(sous)} coupure(s) sur {len(lignes)} ; "
               "elle est exposée peu de temps, donc elle ne capte qu'une partie des hausses.")
    peu = [fmt.pct(r["Part Réglage"], 0) for r in lignes if r["Transactions"] < 30]
    if peu:
        out.append("Moins de 30 transactions pour les parts de Réglage : " + ", ".join(peu) + " ; ces lignes sont fragiles.")
    out.append("Les rendements portent sur des périodes de longueurs différentes : on ne les compare pas entre eux, on regarde le signe et l'écart à l'achat-conservation de la même ligne. "
               "Les Tests se chevauchent : ce n'est pas de la confirmation indépendante.")
    return out


def lecture_sorties(tab: pd.DataFrame) -> list[str]:
    """Règles de sortie : ce que montrent les chiffres, y compris quand un garde-fou ne s'est jamais déclenché."""
    if tab.empty:
        return []
    lignes: list[dict[str, Any]] = cast(Any, tab).to_dict("records")
    test = [r for r in lignes if r["Période"] == "Test"]
    reg = [r for r in lignes if r["Période"] == "Réglage"]
    base_t, base_r = test[0], reg[0]
    out = [f"Réglages actuels : **{fmt.pct(base_r['Rendement net'])}** net sur le Réglage, **{fmt.pct(base_t['Rendement net'])}** sur le Test "
           f"({int(base_t['Transactions'])} transaction(s)). Sur le Test, **{fmt.pct(base_t['Sorties par retour à la moyenne'], 0)}** des sorties sont des retours à la moyenne."]
    inchanges = [str(r["Variante"]) for r in test[1:]
                 if abs(r["Rendement net"] - base_t["Rendement net"]) < 1e-12 and int(r["Transactions"]) == int(base_t["Transactions"])]
    if inchanges:
        out.append("Sur le Test, ces variantes donnent exactement le même résultat que les réglages actuels : " + ", ".join(inchanges)
                   + ". Le garde-fou retiré ne s'est jamais déclenché sur cet échantillon ; cela ne prouve pas qu'il est inutile (c'est une assurance contre les cas rares).")
    changes = [r for r in reg[1:] if abs(r["Rendement net"] - base_r["Rendement net"]) > 1e-12]
    if changes:
        pire = min(changes, key=lambda r: float(r["Rendement net"]))
        out.append(f"Sur le Réglage, la variante la plus défavorable est **{pire['Variante']}** ({fmt.pct(pire['Rendement net'])} net, "
                   f"perte maximale {fmt.pct(pire['Perte maximale'])}).")
    out.append("Chaque variante ne change qu'un réglage de sortie ; les valeurs (10 et 40 jours) sont fixées d'avance, non optimisées. "
               "Les écarts mesurés décrivent ces données et ne désignent pas un réglage « à retenir ».")
    return out


def lecture_filtres(tab: pd.DataFrame) -> list[str]:
    """Filtre de tendance : ce que montrent les chiffres, sans recommander de fenêtre."""
    if tab.empty:
        return []
    test = tab[tab["Période"] == "Test"]
    reg = tab[tab["Période"] == "Réglage"]
    base = test.iloc[0]
    out = [f"Sur le Test, sans filtre : **{fmt.pct(base['Rendement net'])}** net, **{int(base['Transactions'])}** transaction(s)."]
    for _, r in test.iloc[1:].iterrows():
        evites = int(base["Transactions"]) - int(r["Transactions"])
        out.append(f"**{r['Filtre']}** : {fmt.pct(r['Rendement net'])} net, {int(r['Transactions'])} transaction(s) "
                   f"({evites} de moins qu'en base), valeur p {fmt.nombre(r['Valeur p (hasard)'], 3)}.")
    meilleur_reglage = cast(Any, reg).loc[reg["Rendement net"].idxmax(), "Filtre"]
    meilleur_test = cast(Any, test).loc[test["Rendement net"].idxmax(), "Filtre"]
    if meilleur_reglage != meilleur_test:
        out.append(f"Le classement change entre les deux périodes (premier sur le Réglage : {meilleur_reglage} ; sur le Test : {meilleur_test}) : "
                   "un filtre qui aide sur une période n'est pas garanti d'aider sur l'autre.")
    peu = [r["Filtre"] for _, r in test.iterrows() if r["Transactions"] < 30]
    if peu:
        out.append("Moins de 30 transactions sur le Test pour : " + ", ".join(peu) + " ; un filtre retire des transactions, ce qui rend l'écart encore plus fragile.")
    out.append("Les fenêtres (50, 100, 200 jours) sont fixées d'avance et non optimisées. Un filtre qui retire surtout des entrées perdantes peut aussi retirer des "
               "entrées gagnantes : comparer le nombre de transactions et la valeur p, pas seulement le rendement.")
    return out


def lecture_portefeuille(res: dict | None) -> list[str]:
    """Portefeuille multi-actifs : ce que montrent les chiffres, diversification et limites, sans conclure."""
    if not res:
        return []
    t = res["tableau"].set_index("Ligne")
    ps, pa = t.loc["Portefeuille de la stratégie"], t.loc["Portefeuille achat-conservation"]
    seuls = t[t.index.str.endswith("seul (stratégie)")]
    out = [f"Sur le Test commun ({res['debut'].date()} au {res['fin'].date()}, {fmt.entier(res['jours'])} jours, {len(res['actifs'])} actifs), le portefeuille de la stratégie a un "
           f"rendement net de **{fmt.pct(ps['Rendement net'])}** (Sharpe {fmt.nombre(ps['Sharpe'], 2)}, perte maximale {fmt.pct(ps['Perte maximale'])}) ; "
           f"le même mélange en achat-conservation : **{fmt.pct(pa['Rendement net'])}** (Sharpe {fmt.nombre(pa['Sharpe'], 2)}, perte maximale {fmt.pct(pa['Perte maximale'])})."]
    pire = seuls["Perte maximale"].min()
    out.append(f"La perte maximale du portefeuille de la stratégie ({fmt.pct(ps['Perte maximale'])}) se compare à celle de la plus mauvaise ligne individuelle ({fmt.pct(pire)}).")
    out.append(f"Corrélation moyenne des rendements de la stratégie entre actifs : **{fmt.nombre(res['correlation_moyenne'], 2)}**. En moyenne **{fmt.nombre(res['actifs_exposes_moyen'], 2)}** "
               f"actif(s) sur {len(res['actifs'])} sont en position ; au moins un actif est exposé **{fmt.pct(res['jours_au_moins_un_expose'], 0)}** des jours.")
    out.append("Le portefeuille est exposé en moyenne à une petite fraction de son capital : il rapporte moins en valeur absolue, mais pas forcément moins par unité de risque. "
               "Ces cinq ETF ne couvrent pas tous les marchés (quatre sur cinq sont des actifs américains cotés) : la diversification mesurée ici n'est pas générale. "
               "Aucun coût de rééquilibrage du portefeuille n'est modélisé.")
    return out


def lecture_cout_variable(tab: pd.DataFrame, vol: dict) -> list[str]:
    """Coût dépendant de la volatilité : ce que le facteur coûte au rendement, et si les ordres tombent dans les périodes agitées."""
    if tab.empty:
        return []
    base, fort = tab.iloc[0], tab.iloc[-1]
    out = [f"Sans supplément (facteur 0), le coût moyen est de **{fmt.nombre(base['Coût moyen (bps)'], 1)} bps** par unité échangée et le rendement net du Test de "
           f"**{fmt.pct(base['Rendement net'])}**. Avec un facteur de {fmt.nombre(fort['Facteur de volatilité'], 2)}, le coût moyen monte à "
           f"**{fmt.nombre(fort['Coût moyen (bps)'], 1)} bps** et le rendement net à **{fmt.pct(fort['Rendement net'])}**."]
    if not (pd.isna(vol.get("aux_echanges")) or pd.isna(vol.get("tous_jours"))):
        sens = "plus agitée" if vol["aux_echanges"] > vol["tous_jours"] else "pas plus agitée"
        out.append(f"Les jours d'échange, la volatilité quotidienne moyenne est de {fmt.nombre(vol['aux_echanges'], 2)} % contre {fmt.nombre(vol['tous_jours'], 2)} % "
                   f"sur l'ensemble du Test : la stratégie échange dans une période {sens} que la moyenne.")
    out.append("Le facteur est un **scénario** : aucun écart acheteur-vendeur ni carnet d'ordres n'est mesuré dans le projet. Ce tableau montre jusqu'où un coût "
               "d'exécution plus réaliste peut entamer le résultat, il ne dit pas quel coût vous paieriez.")
    return out


def lecture_panorama(synth: dict) -> list[str]:
    """Univers élargi : combien d'actifs franchissent le seuil, combien le feraient par hasard, correction des essais multiples."""
    if not synth:
        return []
    n, k = synth["n_testes"], synth["n_p_05"]
    out = [f"Sur **{synth['n_actifs']}** actifs, la stratégie a un rendement net positif sur le Test pour {synth['n_positifs']} d'entre eux, et bat "
           f"l'achat-conservation pour **{synth['n_gagne_bh']}**."]
    out.append(f"**{k}** actifs sur {n} ont une valeur p sous 5 % ; si la stratégie n'apportait rien, on en attendrait environ {fmt.nombre(synth['attendu_hasard'], 1)}. "
               f"Avec la correction de Bonferroni (seuil {fmt.nombre(synth['seuil_bonferroni'], 4)}), **{synth['n_bonferroni']}** restent distinguables du hasard"
               + (f" : {', '.join(synth['actifs_bonferroni'])}." if synth["actifs_bonferroni"] else "."))
    out.append(f"Valeurs p calculées avec {fmt.entier(synth['n_tirages'])} tirages : plancher 1/({fmt.entier(synth['n_tirages'])} + 1).")
    out.append("Limites : ces actifs sont fortement corrélés (secteurs d'un même marché) ; ce ne sont pas 20 expériences indépendantes, et Bonferroni est prudent. "
               "Le test neutralise la tendance de l'actif mais pas l'effet « acheter les creux d'un marché haussier » ; le Test est la même période pour tous.")
    return out


def lecture_emprunt(tab: pd.DataFrame) -> list[str]:
    if tab.empty:
        return []
    a, b = tab.iloc[0], tab.iloc[-1]
    taux = b["Coût d'emprunt (% par an)"]
    return [f"En long/short sur le Test, le rendement net passe de **{fmt.pct(a['Rendement net'])}** sans coût d'emprunt à **{fmt.pct(b['Rendement net'])}** "
            f"avec {fmt.nombre(taux, 1)} % par an ({fmt.entier(a['dont short'])} transactions short sur {fmt.entier(a['Transactions'])}).",
            "Les taux d'emprunt réels dépendent de l'actif, du courtier et de la période : les valeurs ci-dessus sont des scénarios, jamais mesurés ici."]


# ---------------------------------------------------------------------------------------------------- phase 3 : diagnostic
def _ligne(tab: pd.DataFrame, actif: str, periode: str) -> Any:
    r = tab[(tab["Actif"] == actif) & (tab["Période"] == periode)]
    return r.iloc[0] if len(r) else None


def _resume_actif(r: Any, p: Any) -> str:
    dv = f"{fmt.nombre(r['Demi-vie (jours)'], 0)} jours" if _ok(float(r["Demi-vie (jours)"])) else "non définie (aucun retour vers la moyenne)"
    adf = "rejetée" if r["Stationnaire (ADF 5 %)"] else "non rejetée"
    return (f"H = {fmt.nombre(r['Hurst'], 2)}, racine unitaire {adf} (ADF {fmt.nombre(r['ADF'], 2)} pour un seuil de {fmt.nombre(r['ADF seuil 5 %'], 2)}), "
            f"demi-vie {dv}")


def lecture_diagnostic(tab: pd.DataFrame, p: Any, actifs: Any=("SPY", "TLT")) -> list[str]:
    """Trois mesures de mémoire de la série de prix, lues avec leur bruit ; compare deux actifs sans prétendre expliquer leur résultat."""
    if tab.empty:
        return []
    hors = tab[tab["Période"].isin(["Réglage", "Test"])]
    n = len(hors)
    rejets = hors[hors["Stationnaire (ADF 5 %)"] == True]  # noqa: E712
    sous_bande = hors[hors["Hurst"] < hors["Hurst bas"]]
    sur_bande = hors[hors["Hurst"] > hors["Hurst haut"]]
    definies = hors[hors["Demi-vie (jours)"].notna()]
    out = [f"Sur **{n}** séries (actif × période), le test de racine unitaire n'est rejeté à 5 % que pour **{len(rejets)}**"
           + (" (" + ", ".join(f"{r.Actif} {r.Période}" for r in rejets.itertuples()) + ")." if len(rejets) else ".")
           + " Ne pas rejeter ne prouve pas une marche aléatoire : le test manque de puissance sur de courtes périodes."]
    out.append(f"L'exposant de Hurst sort de l'intervalle d'une marche aléatoire (rendements mélangés) pour **{len(sous_bande) + len(sur_bande)}** séries sur {n} "
               f"({len(sous_bande)} sous l'intervalle : retour à la moyenne ; {len(sur_bande)} au-dessus : tendance).")
    if len(definies):
        med = float(definies["Demi-vie (jours)"].median())
        out.append(f"La demi-vie estimée est définie pour {len(definies)} séries sur {n} ; sa médiane est de **{fmt.nombre(med, 0)} jours**, à comparer à la "
                   f"fenêtre de {p.fenetre} jours et à la durée maximale de détention de {p.duree_max} jours de la stratégie.")
    else:
        out.append("Aucune demi-vie n'est définie : aucune série n'est ramenée vers une moyenne dans cet échantillon.")
    a, b = actifs
    ra, rb = _ligne(tab, a, "Test"), _ligne(tab, b, "Test")
    if ra is not None and rb is not None:
        out.append(f"**{a}** sur le Test : {_resume_actif(ra, p)}. Stratégie {fmt.pct(ra['Rendement net stratégie'])}, achat-conservation {fmt.pct(ra['Achat-conservation'])}.")
        out.append(f"**{b}** sur le Test : {_resume_actif(rb, p)}. Stratégie {fmt.pct(rb['Rendement net stratégie'])}, achat-conservation {fmt.pct(rb['Achat-conservation'])}.")
        meme = (bool(ra["Stationnaire (ADF 5 %)"]) == bool(rb["Stationnaire (ADF 5 %)"]))
        h_dehors = lambda r: (r["Hurst"] < r["Hurst bas"]) or (r["Hurst"] > r["Hurst haut"])  # noqa: E731
        if meme and h_dehors(ra) == h_dehors(rb):
            out.append(f"Les trois diagnostics donnent le **même verdict** pour {a} et {b} : ils ne mesurent aucune différence de mémoire entre eux. "
                       f"Ce qui sépare les deux actifs sur cette période, c'est leur **tendance** (achat-conservation {fmt.pct(ra['Achat-conservation'])} "
                       f"contre {fmt.pct(rb['Achat-conservation'])}), qu'une stratégie « long seulement » ne neutralise pas : ce n'est pas une différence de retour à la moyenne mesurable ici.")
        else:
            out.append(f"Les diagnostics diffèrent entre {a} et {b} sur le Test ; cela ne suffit pas à expliquer l'écart de résultat, qui dépend aussi de la tendance "
                       f"de chaque actif (achat-conservation {fmt.pct(ra['Achat-conservation'])} contre {fmt.pct(rb['Achat-conservation'])}).")
    out.append("Limites : trois estimations bruitées, calculées sur des prix déjà connus ; des séries courtes (≈ 1 650 jours sur le Test) ; "
               "aucune ne choisit un paramètre et aucune ne prédit l'avenir. Une série peut revenir à sa moyenne sur 20 jours sans être « stationnaire » sur 15 ans.")
    return out


def lecture_evenements(ev: pd.DataFrame, actif: str, periode: str) -> list[str]:
    """Excès de rendement après un franchissement du seuil, lu avec sa statistique t (événements espacés)."""
    if ev.empty:
        return []
    out = []
    col_bas = "Excès après z ≤ −seuil"
    for h in (5, 10, 20):
        r: Any = ev[ev["Horizon (jours)"] == h]
        if r.empty or not _ok(float(r[col_bas].iloc[0])):
            continue
        r = r.iloc[0]
        t = float(r["t (bas)"])
        verdict = "écart distinguable de zéro" if _ok(t) and abs(t) >= 2 else "écart **indistinguable de zéro**"
        out.append(f"{h} jours après un franchissement par le bas (n = {int(r['n (bas)'])} épisodes espacés) : excès de **{fmt.points(r[col_bas], 2)}** "
                   f"par rapport à un jour quelconque (t = {fmt.nombre(t, 1)} : {verdict}).")
    haut = ev[ev["Horizon (jours)"] == 10]
    if len(haut) and _ok(float(haut["Excès après z ≥ +seuil"].iloc[0])):
        r2: Any = haut.iloc[0]
        out.append(f"Du côté haut (z ≥ +seuil), l'excès à 10 jours est de {fmt.points(r2['Excès après z ≥ +seuil'], 2)} (n = {int(r2['n (haut)'])}) : "
                   "un retour à la moyenne donnerait un excès négatif.")
    out.append(f"Période {periode}, {actif}. Limites : 7 horizons × 2 côtés = 14 comparaisons par actif, donc un |t| supérieur à 2 apparaît parfois par hasard ; "
               "peu d'épisodes réellement distincts ; excès mesuré avant tout coût.")
    return out


def lecture_tailles(tab: pd.DataFrame, actif: str) -> list[str]:
    """Taille fixe contre cible de volatilité : le signal est identique, seule la taille de chaque transaction change."""
    if tab.empty:
        return []
    def val(c: Any, per: Any, col: Any) -> Any:
        r = tab[(tab["Cible (%)"] == c) & (tab["Période"] == per)]
        return float(r[col].iloc[0]) if len(r) else math.nan
    cibles = sorted(c for c in tab["Cible (%)"].unique() if c > 0)
    if not cibles:
        return []
    out = [f"Sur le Test de {actif}, la taille fixe donne un rendement de **{fmt.pct(val(0, 'Test', 'Rendement net'))}**, un Sharpe de {fmt.nombre(val(0, 'Test', 'Sharpe'))} "
           f"et une perte maximale de {fmt.pct(val(0, 'Test', 'Perte maximale'))}."]
    coh, tot = 0, 0
    for c in cibles:
        s_t, s_r = val(c, "Test", "Sharpe") - val(0, "Test", "Sharpe"), val(c, "Réglage", "Sharpe") - val(0, "Réglage", "Sharpe")
        if _ok(s_t) and _ok(s_r):
            tot += 1
            coh += int((s_t > 0) == (s_r > 0))
    for c in (cibles[len(cibles) // 2], cibles[-1]) if len(cibles) > 1 else cibles:
        out.append(f"Avec une cible de **{fmt.nombre(c, 0)} %** : rendement {fmt.pct(val(c, 'Test', 'Rendement net'))}, Sharpe {fmt.nombre(val(c, 'Test', 'Sharpe'))}, "
                   f"perte maximale {fmt.pct(val(c, 'Test', 'Perte maximale'))}, taille moyenne {fmt.nombre(val(c, 'Test', 'Taille moyenne en position'))}x du capital.")
    out.append(f"Le sens de l'écart de Sharpe avec la taille fixe est le même sur le Réglage et sur le Test pour **{coh} cible(s) sur {tot}** : "
               + ("la taille ne change pas le jugement de façon régulière." if coh < tot else "le sens est constant, mais l'ampleur reste faible."))
    out.append("Ce que cela montre : la cible de volatilité déplace le risque (moins exposé quand le marché est agité) ; elle ne crée pas d'avantage de signal, "
               "puisque les dates d'entrée sont identiques. Une cible plus basse réduit à la fois le rendement et la perte maximale (tableau ci-dessus). Limites : taille fixée à l'entrée, volatilité sur 20 jours, "
               "aucun coût de financement du levier, une seule série par actif.")
    return out


def lecture_paires(nom: str, pr: dict, bal: pd.DataFrame, tab: pd.DataFrame, hasard: dict | None) -> list[str]:
    """Cointégration d'une paire d'actifs, vérifiée hors échantillon, puis résultat de la stratégie sur son écart."""
    if not pr:
        return []
    eg, oos = pr["eg_reglage"], pr["adf_test"]
    out = [f"**Réglage** — β estimé à {fmt.nombre(pr['beta'], 2)} ; statistique d'Engle-Granger {fmt.nombre(eg['stat'], 2)} pour un seuil de {fmt.nombre(eg['cv'], 2)} : "
           + ("l'écart paraît **stationnaire** (cointégration non rejetée à 5 %)." if eg["rejet"] else "**cointégration non établie** à 5 %.")]
    out.append(f"**Test** (β inchangé) — statistique ADF {fmt.nombre(oos['stat'], 2)} pour un seuil de {fmt.nombre(oos['cv'], 2)} : "
               + ("l'écart reste stationnaire." if oos["rejet"] else "l'écart **n'est pas établi stationnaire** hors échantillon.")
               + f" β réestimé sur le Test : {fmt.nombre(pr['beta_test'], 2)} (contre {fmt.nombre(pr['beta'], 2)})."
               + f" Corrélation des rendements journaliers : {fmt.nombre(pr['correlation_rendements'], 2)}.")
    dv_r, dv_t = pr["demi_vie_reglage"]["jours"], pr["demi_vie_test"]["jours"]
    out.append("Demi-vie de l'écart : " + (f"{fmt.nombre(dv_r, 0)} jours sur le Réglage" if _ok(dv_r) else "non définie sur le Réglage")
               + ", " + (f"{fmt.nombre(dv_t, 0)} jours sur le Test." if _ok(dv_t) else "non définie sur le Test."))
    if not bal.empty:
        coint = bal[bal["Cointégrée (Réglage)"] == True]  # noqa: E712
        tient = coint[coint["Tient hors échantillon"] == True]  # noqa: E712
        out.append(f"Sur les **{len(bal)}** paires de l'univers, {len(coint)} sont cointégrées sur le Réglage (≈ {fmt.nombre(0.05 * len(bal), 1)} attendue(s) par simple hasard à 5 %) ; "
                   f"{len(tient)} le restent hors échantillon.")
    if not tab.empty:
        a, b = tab.iloc[0], tab.iloc[-1]
        taux = b["Coût d'emprunt (% par an)"]
        out.append(f"Stratégie long/short sur l'écart (Test, coûts × (1 + |β|)) : **{fmt.pct(a['Rendement net'])}** sans coût d'emprunt, "
                   f"{fmt.pct(b['Rendement net'])} avec {fmt.nombre(taux, 1)} % par an ; {fmt.entier(a['Transactions'])} transactions.")
    if hasard and _ok(hasard.get("p_rendement")):
        out.append(f"Face à des entrées au hasard de mêmes durées : valeur p = **{fmt.nombre(hasard['p_rendement'], 3)}** ({fmt.entier(hasard['n_tirages'])} tirages).")
    out.append("Limites : une paire de deux ETF du même marché est très corrélée mais pas forcément cointégrée ; β est estimé sur le passé et dérive ; "
               "les taux d'emprunt sont des scénarios ; pas d'appel de marge ni de dividende de la jambe vendue. L'extension complète la stratégie sur un actif, elle ne la remplace pas.")
    return out


# ---------------------------------------------------------------------------------------------------- phase 4 : explorer les résultats
def _jour(d: Any) -> str:
    return "n/d" if d is None or pd.isna(d) else str(pd.Timestamp(d).date())


def lecture_drawdowns(tab: pd.DataFrame, periode: str) -> list[str]:
    """Faits sur les pires pertes d'une période : la pire, ses dates, sa reprise, et combien d'épisodes ne sont pas regagnés."""
    if tab.empty:
        return [f"Aucune perte depuis un plus haut sur le {periode} : la courbe n'a jamais baissé."]
    p = tab.iloc[0]
    reprise = (f"regagnée {_jour(p['Reprise'])}, après {fmt.entier(p['Reprise (jours)'])} jours de bourse" if pd.notna(p["Reprise"])
               else "pas encore regagnée à la fin de la période")
    out = [f"Pire perte du **{periode}** : {fmt.pct(p['Profondeur'])}, du plus haut du {_jour(p['Plus haut'])} au creux du {_jour(p['Creux'])} "
           f"({fmt.entier(p['Baisse (jours)'])} jours de baisse), {reprise}."]
    n_non = int(tab["Reprise"].isna().sum())
    out.append(f"Sur les {len(tab)} pires épisodes : durée totale médiane {fmt.entier(float(tab['Durée totale (jours)'].median()))} jours de bourse"
               + (f" ; {n_non} épisode(s) pas encore regagné(s)." if n_non else "."))
    out.append("La perte maximale ne dit qu'un chiffre ; la durée passée sous l'eau est ce qu'un épargnant supporte réellement.")
    return out


def lecture_mensuel(rend: pd.DataFrame, jours: pd.DataFrame, libelle_mois: list[str]) -> list[str]:
    """Faits sur les rendements mensuels : part de mois positifs, mois nuls (hors marché), meilleur et pire mois."""
    if rend.empty:
        return []
    cases: Any = rend.drop(columns="Année").stack()
    if cases.empty:
        return []
    n = len(cases)
    pos, neg, nul = int((cases > 0).sum()), int((cases < 0).sum()), int((cases == 0).sum())
    out = [f"{fmt.entier(n)} mois : **{pos}** positif(s), **{neg}** négatif(s), **{nul}** à rendement nul (position fermée tout le mois)."]
    (a_max, m_max), (a_min, m_min) = cases.idxmax(), cases.idxmin()
    out.append(f"Meilleur mois : {libelle_mois[m_max - 1]} {a_max} ({fmt.pct(float(cases.max()))}) ; "
               f"pire mois : {libelle_mois[m_min - 1]} {a_min} ({fmt.pct(float(cases.min()))}).")
    partiels = int(cast(Any, jours.drop(columns="Année").stack() < 15).sum())
    if partiels:
        out.append((f"{partiels} mois a" if partiels == 1 else f"{partiels} mois ont") + " moins de 15 barres (début ou fin de période) : "
                   + ("son rendement est partiel." if partiels == 1 else "leur rendement est partiel."))
    out.append("Un mois à rendement nul ne dit pas que la stratégie « tient » : elle n'était simplement pas en position.")
    return out


def lecture_sharpe_glissant(s: pd.Series, sharpe_periode: float) -> list[str]:
    """Faits sur le Sharpe glissant : étendue, part du temps positif, écart avec le Sharpe de la période entière."""
    v = s.dropna()
    if v.empty:
        return ["Période trop courte : le Sharpe glissant exige une année complète de barres."]
    out = [f"Le Sharpe glissant va de **{fmt.nombre(float(v.min()))}** ({_jour(v.idxmin())}) à **{fmt.nombre(float(v.max()))}** ({_jour(v.idxmax())}) ; "
           f"il est positif {fmt.pct(float((v > 0).mean()), 0)} du temps."]
    if _ok(sharpe_periode):
        out.append(f"Sharpe de la période entière : {fmt.nombre(sharpe_periode)}. Une valeur unique cache cette variation d'une année à l'autre.")
    out.append("Chaque point repose sur un an de données et peu de transactions : de grandes variations sont attendues, même sans changement de régime.")
    return out


def lecture_distribution(tr: pd.DataFrame) -> list[str]:
    """Faits sur la forme de la répartition des transactions : médiane, gain moyen contre perte moyenne, plus grosse perte."""
    cl = tr[tr["statut"] == "clôturée"] if not tr.empty else tr
    if len(cl) < 5:
        return ["Moins de 5 transactions clôturées : une répartition n'a pas de sens."]
    r = cl["rendement_net"].astype(float)
    gains, pertes = r[r > 0], r[r <= 0]
    out = [f"Médiane **{fmt.pct(float(r.median()))}**, moyenne {fmt.pct(float(r.mean()))} : "
           + ("la moyenne est tirée vers le bas par quelques grosses pertes." if r.mean() < r.median() else "la moyenne est tirée vers le haut par quelques gros gains." if r.mean() > r.median() else "moyenne et médiane coïncident.")]
    if len(gains) and len(pertes):
        ratio = float(gains.mean() / abs(pertes.mean())) if pertes.mean() != 0 else float("nan")
        out.append(f"Gain moyen {fmt.pct(float(gains.mean()))} ({len(gains)} transactions) contre perte moyenne {fmt.pct(float(pertes.mean()))} ({len(pertes)}) : "
                   f"rapport {fmt.nombre(ratio)}. Un taux de gain élevé avec un rapport inférieur à 1 signifie que les rares pertes sont plus grosses que les gains.")
    out.append(f"Plus grosse perte : {fmt.pct(float(r.min()))} ; plus gros gain : {fmt.pct(float(r.max()))}.")
    return out


def _ligne_scenario(comp: dict, cle: str) -> dict:
    return next(x for x in comp["lignes"] if x["cle"] == cle)


def lecture_scenarios(comp: dict, ecarts: list) -> list[str]:
    """Compare les scénarios A et B ; avertit que choisir B d'après le Test contamine le Test."""
    if not ecarts:
        return ["A et B ont exactement les mêmes hypothèses : tous les écarts sont nuls. Modifiez une hypothèse de B pour voir son effet."]
    out = ["Hypothèses qui diffèrent : " + " ; ".join(f"{nom} {a} → {b}" for nom, a, b in ecarts) + "."]
    if not comp["memes_dates"]:
        out.append("Les parts de Réglage diffèrent : les périodes de Test ne sont pas les mêmes, l'écart mélange donc l'effet des hypothèses et celui de la période.")
    r, s, d = _ligne_scenario(comp, "rendement_total"), _ligne_scenario(comp, "sharpe"), _ligne_scenario(comp, "max_drawdown")
    if _ok(r["ecart_test"]):
        out.append(f"Sur le **Test**, B donne {fmt.points(r['ecart_test'])} de rendement net par rapport à A "
                   f"({fmt.pct(r['a_test'])} → {fmt.pct(r['b_test'])}), un Sharpe de {fmt.ecart(s['ecart_test'])} et une perte maximale de {fmt.points(d['ecart_test'])}.")
    if _ok(s["ecart_reglage"]) and _ok(s["ecart_test"]):
        meme = (s["ecart_reglage"] > 0) == (s["ecart_test"] > 0)
        out.append(f"Écart de Sharpe B − A : {fmt.ecart(s['ecart_reglage'])} sur le Réglage, {fmt.ecart(s['ecart_test'])} sur le Test : "
                   + ("même sens sur les deux périodes." if meme else "sens opposé : l'avantage apparent ne se confirme pas d'une période à l'autre."))
    nt = _ligne_scenario(comp, "nb_transactions")
    if nt["a_test"] < SEUIL_TRANSACTIONS or nt["b_test"] < SEUIL_TRANSACTIONS:
        out.append(f"Moins de {SEUIL_TRANSACTIONS} transactions en Test pour A ({nt['a_test']}) ou B ({nt['b_test']}) : un écart de quelques points peut être du hasard.")
    out.append("Garder B parce qu'il fait mieux sur le **Test** revient à régler les hypothèses sur le Test : il n'est plus hors échantillon. "
               "Seul un écart déjà favorable sur le Réglage justifie un choix.")
    return out
