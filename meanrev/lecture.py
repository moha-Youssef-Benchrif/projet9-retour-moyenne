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


# ---------------------------------------------------------------------------------------------------- robustesse (phase 2)
SEUIL_PIC = 0.25   # écart de Sharpe entre la meilleure cellule et la moyenne de ses voisines au-delà duquel on parle de « pic » (choix arbitraire)


def lecture_sensibilite(stab: dict, p) -> list[str]:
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
                 "un pic isolé est un signe de réglage dû au hasard" if ecart > SEUIL_PIC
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
    def val(nom, periode):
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
    neg = tab[tab["Stratégie"] <= 0]
    if len(neg):
        out.append("Années négatives : " + ", ".join(f"{int(r.Année)} ({fmt.pct(r.Stratégie)})" for r in neg.itertuples()) + ".")
    for an in (2008, 2020, 2022):
        r = tab[tab["Année"] == an]
        if len(r):
            r = r.iloc[0]
            out.append(f"**{an}** : stratégie {fmt.pct(r['Stratégie'])}, achat-conservation {fmt.pct(r['Achat-conservation'])}, "
                       f"exposée {fmt.pct(r['Temps exposé'], 0)} du temps, {int(r['Transactions'])} transaction(s).")
    out.append("Une année où l'actif baisse et où la stratégie perd moins s'explique en partie par un faible temps exposé : ce n'est pas, à elle seule, "
               "la preuve d'une protection. Les années de crise sont peu nombreuses : trois années ne permettent pas de conclure sur le comportement en crise.")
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
