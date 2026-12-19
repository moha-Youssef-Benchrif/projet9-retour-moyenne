"""Cohérence du guide de référence de l'interface avec l'application (inventaire relevé, navigation, valeurs affichées)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "guide"))
sys.path.insert(0, str(RACINE / "interface"))

import build_interface as bi  # noqa: E402

from meanrev import navigation  # noqa: E402

INVENTAIRE = RACINE / "interface" / "inventaire.json"


@pytest.fixture(scope="module")
def inventaire() -> dict:
    return json.loads(INVENTAIRE.read_text(encoding="utf-8"))


def test_inventaire_couvre_toutes_les_pages(inventaire: dict) -> None:
    assert [p["page"] for p in inventaire["pages"]] == navigation.toutes_les_pages()


def test_chaque_page_a_son_groupe_et_sa_description(inventaire: dict) -> None:
    for p in inventaire["pages"]:
        assert p["groupe"] == navigation.groupe_de(p["page"])
        assert p["description"] == navigation.description(p["page"])


def test_barre_laterale_les_rubriques_pointent_vers_des_controles_existants(inventaire: dict) -> None:
    cles = {w["key"] for w in inventaire["barre_laterale"]["widgets"]}
    for rubrique, liste in inventaire["barre_laterale"]["rubriques"].items():
        assert liste, rubrique
        assert set(liste) <= cles


def test_valeurs_curseur_de_dates_converti() -> None:
    w = {"type": "Slider", "min": 1104710400000000.0, "max": 1796774400000000.0, "step": 86400000000.0}
    assert bi.valeurs(w).startswith("2005-01-03 → 2026-12-")


def test_valeurs_et_defaut_formats_francais() -> None:
    assert bi.nombre(2.5) == "2,5" and bi.nombre(20.0) == "20"
    w = {"type": "Slider", "min": 0.5, "max": 4.0, "step": 0.5, "defaut": 2.0, "label": "x", "key": "k", "aide": ""}
    assert bi.valeurs(w) == "0,5 → 4 (pas : 0,5)" and bi.defaut(w) == "2"
    assert bi.defaut({"type": "Button", "defaut": False}) == "—"
    assert bi.defaut({"type": "ButtonGroup", "defaut": "long_only"}) == "Long seulement"


def test_navigation_generee_contient_les_17_adresses() -> None:
    html = bi.chap_navigation()
    assert html.count("nav_groupe=") == 17


def test_le_guide_ne_dit_plus_cinq_onglets_pour_robustesse(inventaire: dict) -> None:
    rob = next(p for p in inventaire["pages"] if p["page"] == "Robustesse")
    assert len(rob["onglets"]) == 9
    texte = (RACINE / "guide" / "guide.md").read_text(encoding="utf-8")
    assert "Neuf onglets" in texte
