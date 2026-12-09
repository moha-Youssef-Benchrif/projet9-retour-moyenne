"""Navigation à deux niveaux (groupes, puis pages) : structure, validation et voisinage. Aucun appel à Streamlit.

Source UNIQUE de vérité pour les noms de pages et leur description : `aide.GUIDE` en est dérivé.
"""
from __future__ import annotations

# (groupe, [(page, description d'une phrase), ...]) dans l'ordre de lecture logique.
GROUPES: list[tuple[str, list[tuple[str, str]]]] = [
    ("Signal", [
        ("Prix", "Le prix, sa moyenne mobile et les bandes de Bollinger, avec les entrées et sorties."),
        ("Z-score", "L'écart du prix à sa moyenne en écarts-types, avec les seuils d'entrée, de sortie et de stop."),
        ("Positions", "L'exposition réellement tenue, décalée d'une barre par rapport au signal."),
    ]),
    ("Résultat", [
        ("Capital", "La valeur nette du portefeuille après frais, Réglage puis Test, face à l'achat-conservation."),
        ("Drawdown", "La baisse depuis le plus haut précédent de la courbe de capital nette."),
        ("Transactions", "Le résultat de chaque transaction : dates, prix de référence, rendement, raison de sortie."),
    ]),
    ("Analyse", [
        ("Régimes", "La performance selon la volatilité et la tendance, avec des seuils réglables."),
        ("Réglage vs Test", "La comparaison hors échantillon, la référence achat-conservation et l'optimisation."),
        ("Scénarios", "Deux jeux d'hypothèses côte à côte, A (barre latérale) et B, avec les écarts en points sur le Réglage et le Test."),
        ("Significativité", "La stratégie fait-elle mieux que le hasard ? Entrées aléatoires, incertitude, exposition égale, walk-forward."),
        ("Robustesse", "Le résultat tient-il quand on change les réglages, les coûts, le moment d'exécution, la période ou l'actif ?"),
        ("Diagnostic", "La série revient-elle vraiment vers sa moyenne ? Hurst, stationnarité, demi-vie, taille de position et paires."),
        ("Comparaison actifs", "Les métriques de Test des actifs téléchargés, avec les hypothèses courantes."),
    ]),
    ("Données", [
        ("Traçabilité", "Le journal de chaque téléchargement : statut, lignes, horodatages, erreurs."),
        ("Hypothèses", "Le tableau des hypothèses avec leur statut (saisie ou fournie)."),
    ]),
    ("Contrôle et aide", [
        ("Contrôles", "Les contrôles de cohérence et la suite de tests, lancés à la demande."),
        ("Aide et sources", "Le guide, le glossaire, les limites et les sources."),
    ]),
]

GROUPE_DEFAUT = GROUPES[0][0]
PAGE_DEFAUT = GROUPES[0][1][0][0]


def noms_groupes() -> list[str]:
    return [g for g, _ in GROUPES]


def pages_du_groupe(groupe: str) -> list[str]:
    """Pages d'un groupe, dans l'ordre ; liste vide si le groupe est inconnu."""
    return next(([p for p, _ in pages] for g, pages in GROUPES if g == groupe), [])


def toutes_les_pages() -> list[str]:
    return [p for _, pages in GROUPES for p, _ in pages]


def groupe_de(page: str) -> str | None:
    return next((g for g, pages in GROUPES if any(p == page for p, _ in pages)), None)


def description(page: str) -> str:
    return next((d for _, pages in GROUPES for p, d in pages if p == page), "")


def valider(groupe: object, page: object) -> tuple[str, str]:
    """Renvoie un couple (groupe, page) toujours valide.

    * groupe et page cohérents : inchangés ;
    * page connue mais groupe absent ou faux (lien partiel ou modifié à la main) : le groupe de la page l'emporte ;
    * page inconnue, groupe connu : première page du groupe ;
    * tout est inconnu : Signal › Prix.
    """
    if isinstance(page, str) and (g := groupe_de(page)):
        return g, page
    if isinstance(groupe, str) and pages_du_groupe(groupe):
        return groupe, pages_du_groupe(groupe)[0]
    return GROUPE_DEFAUT, PAGE_DEFAUT


def voisins(page: str) -> tuple[str | None, str | None]:
    """(page précédente, page suivante) dans l'ordre de lecture ; None aux extrémités ou si la page est inconnue."""
    pages = toutes_les_pages()
    if page not in pages:
        return None, None
    i = pages.index(page)
    return (pages[i - 1] if i > 0 else None), (pages[i + 1] if i < len(pages) - 1 else None)


def fil_d_ariane(page: str) -> str:
    g = groupe_de(page)
    return f"{g} › {page}" if g else page
