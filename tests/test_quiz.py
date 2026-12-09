"""Tests du quiz de révision : lecture de REVISION.md, ordre reproductible, décompte."""
from meanrev import quiz

EXEMPLE = """# Révision

## 6. Questions du jury

### A. Premier thème

**1. Pourquoi un Test séparé ?**

Parce qu'on évalue hors échantillon.

---

**2. Question sans réponse ?**

---

### B. Second thème

**3. Qu'est-ce que le z-score ?**

(P − μ) / σ.

## 7. Autre section

**9. Ne doit pas être lue**

Réponse hors section.

## 8. Questions éclair

**Questions**

1. Quel est le seuil d'entrée ?
2. Quel est le coût ?

**Réponses**

1. −2.
2. 7 bps.

---
"""


def test_parser_exemple():
    qs = quiz.parser(EXEMPLE)
    assert [q.id for q in qs] == ["J1", "J3", "E1", "E2"]                     # sans réponse : écartée ; hors section : ignorée
    assert qs[0].theme == "A. Premier thème" and qs[1].theme == "B. Second thème"
    assert qs[0].reponse == "Parce qu'on évalue hors échantillon."
    assert qs[2].source == quiz.ECLAIR and qs[2].reponse == "−2." and qs[3].question == "Quel est le coût ?"
    assert quiz.themes(qs) == ["A. Premier thème", "B. Second thème", "Questions éclair"]


def test_format_inconnu_ou_fichier_absent_donne_une_liste_vide(tmp_path):
    assert quiz.parser("rien de reconnaissable") == []
    assert quiz.charger(tmp_path / "absent.md") == []


def test_le_vrai_fichier_de_revision_est_lu_en_entier():
    qs = quiz.charger()
    jury = [q for q in qs if q.source == quiz.JURY]
    eclair = [q for q in qs if q.source == quiz.ECLAIR]
    assert len(jury) == 46 and len(eclair) == 10
    assert len({q.id for q in qs}) == len(qs)                                  # identifiants uniques
    assert all(q.question.strip() and q.reponse.strip() for q in qs)           # aucune question ni réponse vide
    assert len(quiz.themes(qs)) == 10                                          # thèmes A à I + questions éclair


def test_ordre_reproductible_et_filtre_par_theme():
    qs = quiz.parser(EXEMPLE)
    assert quiz.ordre(qs, None, 7) == quiz.ordre(qs, None, 7)
    assert sorted(quiz.ordre(qs, None, 7)) == ["E1", "E2", "J1", "J3"]
    assert quiz.ordre(qs, "A. Premier thème", 1) == ["J1"]
    assert quiz.ordre(qs, "Inconnu", 1) == []
    assert any(quiz.ordre(qs, None, g) != quiz.ordre(qs, None, 0) for g in range(1, 20))   # la graine change bien l'ordre


def test_bilan_ne_compte_que_ce_que_l_utilisateur_a_declare():
    qs = quiz.parser(EXEMPLE)
    b = quiz.bilan({"J1": True, "J3": False, "E1": True, "Z9": True}, qs)
    assert b == {"vues": 3, "sues": 2, "a_revoir": 1, "total": 4, "ids_a_revoir": ["J3"]}
    assert quiz.bilan({"J1": True}, qs, "B. Second thème") == {"vues": 0, "sues": 0, "a_revoir": 0, "total": 1, "ids_a_revoir": []}
