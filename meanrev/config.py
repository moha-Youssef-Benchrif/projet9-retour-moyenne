"""Configuration et hypothèses.

Tout ce qui ne vient PAS des données de marché est centralisé ici, avec son statut.
Aucune valeur n'est modifiée silencieusement ailleurs dans le code.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "cache"
TRACE_FILE = ROOT / "data" / "trace.csv"

# --- Univers (choix méthodologique, voir README) -------------------------------------
# ETF liquides cotés en USD (NYSE Arca / Nasdaq). Tous les ETF ci-dessous sont cotés en USD :
# aucune conversion de devise n'est nécessaire et aucune série à devises différentes n'est mélangée.
UNIVERS = {
    "SPY": "S&P 500 (actions US grandes capitalisations)",
    "QQQ": "Nasdaq-100 (actions US technologie)",
    "IWM": "Russell 2000 (actions US petites capitalisations)",
    "GLD": "Or physique",
    "TLT": "Obligations du Trésor US 20 ans et plus",
}
# Univers ÉLARGI (phase 2) : 15 ETF supplémentaires, également cotés en USD, utilisés seulement par l'onglet « Univers élargi » de la
# page Robustesse (secteurs américains, pays/zones, obligations d'entreprises, argent). Ils ne remplacent pas l'univers principal ci-dessus.
UNIVERS_ETENDU = {
    "XLK": "Secteur américain : technologie",
    "XLF": "Secteur américain : finance",
    "XLE": "Secteur américain : énergie",
    "XLV": "Secteur américain : santé",
    "XLY": "Secteur américain : consommation discrétionnaire",
    "XLP": "Secteur américain : consommation de base",
    "XLI": "Secteur américain : industrie",
    "XLU": "Secteur américain : services aux collectivités",
    "XLB": "Secteur américain : matériaux",
    "EFA": "Actions des pays développés hors Amérique du Nord",
    "EEM": "Actions des pays émergents",
    "EWJ": "Actions japonaises",
    "EWZ": "Actions brésiliennes",
    "LQD": "Obligations d'entreprises américaines (qualité investissement)",
    "SLV": "Argent physique",
}
DEBUT_DEFAUT = "2005-01-01"
FREQUENCE = "1d"            # barres quotidiennes
DEVISE_ATTENDUE = "USD"
SERIE_PRIX = "Adj Close"    # prix ajusté (dividendes + splits), téléchargé avec auto_adjust=False
PERIODES_ANNEE = 252        # convention d'annualisation
VOL_FENETRE = 20            # jours de bourse pour la volatilité réalisée utilisée par la taille de position (cible de volatilité)


@dataclass(frozen=True)
class Params:
    """Paramètres de stratégie. Tous sont des HYPOTHÈSES SAISIES (aucune valeur fournie par l'énoncé)."""
    fenetre: int = 20              # jours de bourse, valeur du jour INCLUSE dans la fenêtre
    seuil_entree: float = 2.0      # |z| à franchir pour entrer
    seuil_sortie: float = 0.5      # sortie quand |z| <= seuil_sortie (retour vers la moyenne)
    stop_z: float = 4.0            # stop si l'écart s'aggrave jusqu'à |z| >= stop_z (0 = désactivé)
    stop_perte_pct: float = 0.10   # stop si perte >= 10 % depuis l'entrée (0 = désactivé)
    duree_max: int = 20            # jours de détention maximum (0 = désactivé)
    mode: str = "long_only"        # "long_only" ou "long_short"
    frais_bps: float = 5.0         # frais par unité d'exposition échangée (points de base)
    slippage_bps: float = 2.0      # glissement par unité d'exposition échangée (points de base)
    capital: float = 10_000.0
    levier: float = 1.0            # exposition maximale (1 = pas de levier)
    part_reglage: float = 0.70     # part chronologique de la période Réglage
    taux_sans_risque: float = 0.02 # annuel, utilisé uniquement pour le ratio de Sharpe
    decalage: int = 1              # 1 = signal à la clôture t -> position effective t+1
    execution: str = "cloture"     # "cloture" : exécution au prix de clôture ; "ouverture" : à l'ouverture de la barre suivante
    cout_emprunt_pct: float = 0.0  # coût annuel d'emprunt des positions short, en % (0 = non modélisé)
    cible_vol_pct: float = 0.0     # cible de volatilité annualisée, en % (0 = taille fixe = levier ; > 0 = taille fixée à l'entrée par cible / volatilité)

    def valider(self) -> None:
        assert self.fenetre >= 2, "La fenêtre glissante doit être d'au moins 2 jours."
        assert self.seuil_entree > self.seuil_sortie >= 0, "Le seuil d'entrée doit être supérieur au seuil de sortie."
        assert self.stop_z == 0 or self.stop_z > self.seuil_entree, "Le stop sur |z| doit dépasser le seuil d'entrée (ou être désactivé à 0)."
        assert self.mode in ("long_only", "long_short"), "La stratégie doit être « long seulement » ou « long/short »."
        assert self.levier > 0 and self.capital > 0, "Le capital et le levier doivent être strictement positifs."
        assert 0.1 <= self.part_reglage <= 0.9, "La part de Réglage doit être comprise entre 10 % et 90 %."
        assert self.decalage in (1, 2), "Le décalage d'exécution doit être de 1 ou 2 barres."
        assert self.frais_bps >= 0 and self.slippage_bps >= 0, "Les frais et le slippage ne peuvent pas être négatifs."
        assert self.execution in ("cloture", "ouverture"), "L'exécution doit être « cloture » ou « ouverture »."
        assert self.execution == "cloture" or self.decalage == 1, "L'exécution à l'ouverture suppose un décalage de 1 barre."
        assert self.cout_emprunt_pct >= 0, "Le coût d'emprunt ne peut pas être négatif."
        assert self.cible_vol_pct >= 0, "La cible de volatilité ne peut pas être négative."

    def dict(self) -> dict:
        return asdict(self)


# Tableau des paramètres (étape 1.2) : (nom, valeur, justification, statut)
def tableau_parametres(p: Params = Params()) -> list[dict]:
    H = "hypothèse saisie"
    return [
        {"Paramètre": "Fenêtre glissante", "Valeur": f"{p.fenetre} jours", "Statut": H,
         "Justification": "≈ 1 mois de bourse ; compromis entre bruit (fenêtre courte) et réactivité."},
        {"Paramètre": "Seuil d'entrée", "Valeur": f"|z| ≥ {p.seuil_entree}", "Statut": H,
         "Justification": "Convention courante (≈ 2 écarts-types) ; non optimisée sur le Test."},
        {"Paramètre": "Seuil de sortie", "Valeur": f"|z| ≤ {p.seuil_sortie}", "Statut": H,
         "Justification": "Sortie dès le retour proche de la moyenne, avant d'attendre z = 0."},
        {"Paramètre": "Règle de stop", "Valeur": f"|z| ≥ {p.stop_z} ou perte ≥ {p.stop_perte_pct:.0%}", "Statut": H,
         "Justification": "Protège contre un changement de régime (tendance au lieu de retour à la moyenne)."},
        {"Paramètre": "Long-only / long-short", "Valeur": p.mode, "Statut": H,
         "Justification": "Long-only par défaut : pas de coût d'emprunt à modéliser, sinon sous-estimé."},
        {"Paramètre": "Frais de transaction", "Valeur": f"{p.frais_bps} bps", "Statut": H,
         "Justification": "Ordre de grandeur pour ETF liquides ; appliqué au turnover |Δ exposition|."},
        {"Paramètre": "Slippage", "Valeur": f"{p.slippage_bps} bps", "Statut": H,
         "Justification": "Écart d'exécution estimé ; non mesuré dans les données."},
        {"Paramètre": "Capital initial", "Valeur": f"{p.capital:,.0f} USD", "Statut": H,
         "Justification": "Valeur d'illustration ; n'affecte pas les rendements en %."},
        {"Paramètre": "Levier / exposition max.", "Valeur": f"{p.levier}x", "Statut": H,
         "Justification": "Pas de levier par défaut ; coût de financement du levier NON modélisé."},
        {"Paramètre": "Part Réglage / Test", "Valeur": f"{p.part_reglage:.0%} / {1 - p.part_reglage:.0%}", "Statut": H,
         "Justification": "Découpage chronologique ; le Test reste hors échantillon."},
        {"Paramètre": "Taux sans risque", "Valeur": f"{p.taux_sans_risque:.1%} annuel", "Statut": H,
         "Justification": "Uniquement pour le Sharpe ; valeur fixe, pas la courbe réelle des taux."},
        {"Paramètre": "Annualisation", "Valeur": f"{PERIODES_ANNEE} jours de bourse", "Statut": H,
         "Justification": "Convention standard ; rendement annualisé composé, volatilité × √252."},
        {"Paramètre": "Durée max. de détention", "Valeur": f"{p.duree_max} jours", "Statut": H,
         "Justification": "Sortie forcée si le retour à la moyenne n'a pas lieu."},
        {"Paramètre": "Prix d'exécution", "Valeur": "clôture du jour du signal" if p.execution == "cloture" else "ouverture de la barre suivante",
         "Statut": H, "Justification": "Clôture : hypothèse optimiste (on ne peut pas toujours agir au prix de clôture qui a produit le signal). "
                                      "Ouverture : variante plus réaliste, testée dans la page Robustesse."},
        {"Paramètre": "Coût d'emprunt du short", "Valeur": f"{p.cout_emprunt_pct:.2f} % par an" if p.cout_emprunt_pct else "non modélisé", "Statut": H,
         "Justification": "Sans effet en « long seulement ». Aucun taux d'emprunt n'est mesuré dans les données : la page Robustesse montre l'effet de plusieurs valeurs."},
        {"Paramètre": "Taille de position", "Valeur": f"cible de volatilité {p.cible_vol_pct:g} %, plafonnée à {p.levier}x" if p.cible_vol_pct else f"fixe, {p.levier}x",
         "Statut": H, "Justification": "Fixe par défaut. La page Diagnostic montre la variante « cible de volatilité » : taille fixée à l'entrée, "
                                      "égale à la cible divisée par la volatilité réalisée sur 20 jours (connue à l'entrée), plafonnée au levier."},
        {"Paramètre": "Décalage d'exécution", "Valeur": f"{p.decalage} barre", "Statut": "valeur fournie",
         "Justification": "Imposé par le cahier des charges : signal en t, effet en t+1."},
    ]
