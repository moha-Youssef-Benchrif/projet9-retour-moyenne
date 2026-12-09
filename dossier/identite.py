"""Champs d'identité (auteur, établissement…), lus dans `identite.json` à la racine du projet.

Un champ vide ou absent reste affiché « [à renseigner] » : le projet n'invente jamais une identité.
"""
from __future__ import annotations

import json
from pathlib import Path

FICHIER = Path(__file__).resolve().parent.parent / "identite.json"
CHAMPS = ("auteur", "etablissement", "filiere", "encadrant", "annee")
MANQUANT = "[à renseigner]"


def charger(fichier: Path = FICHIER) -> dict[str, str]:
    """Renvoie un dictionnaire champ -> texte (ou « [à renseigner] » si non renseigné)."""
    try:
        brut = json.loads(fichier.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        brut = {}
    sortie = {}
    for champ in CHAMPS:
        valeur = brut.get(champ)
        sortie[champ] = valeur.strip() if isinstance(valeur, str) and valeur.strip() else MANQUANT
    return sortie
