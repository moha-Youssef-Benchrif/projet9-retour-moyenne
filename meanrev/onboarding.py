"""Introduction guidée de la première session (textes, progression, phrases de résultat). Aucun appel à Streamlit.

Objectif : amener l'utilisateur à lire un premier résultat HORS ÉCHANTILLON (Test) et à comprendre pourquoi il
faut s'en méfier. Aucune information personnelle n'est collectée ; les chiffres affichés sont calculés à partir
des données chargées, jamais écrits en dur.
"""
from __future__ import annotations

from . import fmt

# Quatre crans de progression ; l'accueil (étape 0) et la fin (étape 5) n'en font pas partie.
TITRES = ["Choisir un actif", "Charger les données", "Lire le premier résultat", "Essayer un réglage"]
TOTAL = len(TITRES)
FIN = TOTAL + 1

TEXTE_ACCUEIL = (
    "**Bienvenue.** Cet outil teste, sur des données réelles, une stratégie de retour à la moyenne. "
    "En 4 étapes (environ 3 minutes), vous obtiendrez un premier résultat hors échantillon et vous verrez "
    "pourquoi il faut s'en méfier.\n\n"
    "*Projet éducatif : ce n'est pas un conseil en investissement.*"
)

TEXTE_FIN = (
    "**Vous avez lu votre premier résultat hors échantillon.** Pour aller plus loin : la page **Régimes** "
    "(dans quels contextes la stratégie fonctionne), la page **Contrôles** (vérifier la cohérence des calculs) et "
    "la page **Aide et sources** (glossaire et limites ; vous pouvez aussi y revoir cette introduction)."
)


def progression(etape: int) -> tuple[int, int]:
    """(étapes terminées ou en cours, total) ; l'accueil vaut 0, la fin vaut le total."""
    return max(0, min(etape, TOTAL)), TOTAL


def libelle(etape: int) -> str:
    if etape <= 0:
        return "Introduction"
    if etape >= FIN:
        return "Terminé"
    return f"Étape {etape} sur {TOTAL} : {TITRES[etape - 1]}"


def phrase_resultat(ticker: str, m_test: dict, ref_test: dict) -> str:
    """Une phrase de lecture du résultat du Test, calculée à partir des métriques réelles."""
    return (f"Sur {ticker}, hors échantillon : {fmt.pct(m_test.get('rendement_total'))} net pour la stratégie, "
            f"contre {fmt.pct(ref_test.get('rendement_total'))} pour l'achat-conservation ; "
            f"perte maximale {fmt.pct(m_test.get('max_drawdown'))} contre {fmt.pct(ref_test.get('max_drawdown'))}.")


def phrase_prudence(nb_transactions: int | None) -> str:
    n = 0 if nb_transactions is None else int(nb_transactions)
    if n == 0:
        return "Aucune transaction sur le Test avec ces hypothèses : il n'y a rien à évaluer."
    if n < 30:
        return (f"Seulement {n} transaction{'s' if n > 1 else ''} sur le Test : trop peu pour conclure. "
                "Un autre échantillon pourrait donner un résultat très différent.")
    return (f"{n} transactions sur le Test : c'est un échantillon modeste, qui ne prouve pas que la stratégie "
            "fonctionnera à l'avenir.")


def phrase_effet_frais(avant: float | None, apres: float | None) -> str:
    """Effet de frais multipliés par 4 sur le rendement net du Test."""
    if avant is None or apres is None:
        return f"Frais et slippage multipliés par 4 : rendement net du Test {fmt.pct(apres)}."
    sens = "baisse" if apres < avant else ("est inchangé" if apres == avant else "monte")
    return (f"Rendement net du Test : {fmt.pct(avant)} avec les frais par défaut, {fmt.pct(apres)} avec des frais ×4 "
            f"(il {sens}). Chaque entrée et chaque sortie a un coût : plus il est élevé, moins il reste.")
