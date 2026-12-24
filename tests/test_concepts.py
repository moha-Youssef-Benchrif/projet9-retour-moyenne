"""Le PDF « Concepts clés » est extrait de sources réelles : ces tests vérifient que les extractions ne se vident pas en silence."""
from __future__ import annotations

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "guide"))
sys.path.insert(0, str(RACINE / "concepts"))

import build_concepts as bc  # noqa: E402

from meanrev import navigation  # noqa: E402


def test_la_presentation_a_25_diapositives_avec_titre() -> None:
    diapos = bc.lire_pptx()
    assert len(diapos) == 25
    assert all(d["titre"] for d in diapos)
    assert any(d["oral"] for d in diapos)


def test_chaque_page_a_une_interpretation() -> None:
    guide = bc.lire_guide()
    for _, pages in navigation.GROUPES:
        for page, _desc in pages:
            texte = bc.interpretation_page(page, guide)
            assert "À quoi sert-elle" in texte or "**Onglet" in texte, page  # Aide et sources n'a que des onglets
            assert "Ce que vous pouvez faire" not in texte, page


def test_les_concepts_et_le_jugement_sont_extraits() -> None:
    guide = bc.lire_guide()
    concepts = bc.chap_concepts(guide)
    assert "## 3.1 " in concepts and "## 3.4 " in concepts and "Z-score" in concepts
    assert "Sept erreurs" in bc.chap_jugement(guide)


def test_le_document_se_construit_sans_repere_oublie() -> None:
    corps = bc.corps_html()
    assert "{{" not in corps
    assert "Diapositive 25" in corps and "Glossaire complet" in corps
