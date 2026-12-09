"""Phase 6 : soutenance. Répétition, fiche d'une page, repli de démonstration, champs d'identité, cohérence avec REVISION.md et l'application."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "soutenance"))
sys.path.insert(0, str(RACINE / "dossier"))

import build_soutenance as bs  # noqa: E402
import identite  # noqa: E402
import repetition as rep  # noqa: E402

from meanrev import navigation  # noqa: E402

REVISION = (RACINE / "REVISION.md").read_text(encoding="utf-8")
DEMO = (RACINE / "DEMO.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------------------------------- répétition
def test_les_questions_du_jury_sont_toutes_lues():
    qs = rep.lire_questions()
    assert len(qs) >= 40
    assert [q.numero for q in qs] == list(range(1, len(qs) + 1)), "numérotation continue attendue (pas de question perdue par l'analyse)"
    assert {q.section for q in qs} == set("ABCDEFGHI")
    assert all(q.enonce.endswith("?") and len(q.reponse) > 40 for q in qs)


def test_le_nombre_de_questions_annonce_dans_les_documents_est_exact():
    n = len(rep.lire_questions())
    assert f"{n} réponses modèles" in DEMO or f"{n} questions-réponses" in DEMO


def test_les_reponses_ne_contiennent_ni_titre_ni_separateur():
    for q in rep.lire_questions():
        assert "###" not in q.reponse and not q.reponse.endswith("---")


def test_tirage_reproductible_et_filtre_de_section():
    qs = rep.lire_questions()
    a = rep.tirer(qs, 5, graine=11)
    assert [q.numero for q in a] == [q.numero for q in rep.tirer(qs, 5, graine=11)]
    assert len({q.numero for q in a}) == 5, "pas de doublon"
    h = rep.tirer(qs, 100, section="h", graine=1)
    assert h and {q.section for q in h} == {"H"}
    assert len(rep.tirer(qs, 1000)) == len(qs), "demander plus que le total renvoie tout"
    assert rep.tirer(qs, 3, section="Z") == []


def test_la_seance_minute_et_affiche_la_reponse_modele():
    qs = rep.lire_questions()[:2]
    sorties: list[str] = []
    saisies = iter(["", "", "", ""])
    instants = iter([0.0, 30.0, 100.0, 190.0])   # 30 s puis 90 s : la deuxième dépasse la cible de 60 s
    temps = rep.repeter(qs, 60, lire=lambda _: next(saisies), afficher=sorties.append, horloge=lambda: next(instants))
    assert [round(t) for _, t in temps] == [30, 90]
    texte = "\n".join(sorties)
    assert qs[0].reponse in texte and qs[1].reponse in texte
    assert texte.count("au-delà de la cible") == 1


def test_la_seance_peut_etre_arretee_et_ne_plante_pas_a_la_fin_de_saisie():
    qs = rep.lire_questions()[:3]
    reponses = iter(["", "q"])
    temps = rep.repeter(qs, 60, lire=lambda _: next(reponses), afficher=lambda _: None)
    assert len(temps) == 1, "« q » arrête après la première question"

    def fin_de_saisie(_: str) -> str:
        raise EOFError

    assert rep.repeter(qs, 60, lire=fin_de_saisie, afficher=lambda _: None) == []


def test_affichage_sur_console_windows_cp1252(monkeypatch):
    class Faux:
        encoding = "cp1252"
    monkeypatch.setattr(rep.sys, "stdout", Faux())
    assert rep.sur_console("−2 → −0,5") == "-2 -> -0,5"
    assert rep.sur_console("déjà vu · 84,1 %") == "déjà vu · 84,1 %", "ce que cp1252 sait écrire reste intact"


# ---------------------------------------------------------------------------------------------------- fiche d'une page
def test_les_chiffres_de_la_fiche_figurent_dans_la_fiche_de_revision():
    for actif, transactions, net, sharpe, perte, bh, perte_bh in bs.RESULTATS:
        ligne = next(entree for entree in REVISION.splitlines() if entree.startswith(f"| {actif} | {transactions} | {net} |"))
        for valeur in (sharpe, perte, bh, perte_bh):
            assert valeur in ligne, f"{actif} : {valeur} absent de REVISION.md §5"


def test_la_fiche_dit_ses_limites_et_son_statut_educatif(tmp_path):
    h = bs.html_fiche(identite.charger(tmp_path / "absent.json"))
    for attendu in ("pas un conseil en investissement", "La question", "La méthode", "Le résultat", "Les limites", "instructif, pas concluant", bs.DATE_COLLECTE):
        assert attendu.lower() in h.lower(), attendu


def test_la_fiche_et_le_repli_sont_des_pdf_a_jour():
    from pypdf import PdfReader
    assert len(PdfReader(str(RACINE / "Projet9_Fiche_1page.pdf")).pages) == 1, "la fiche tient sur UNE page"
    assert len(PdfReader(str(RACINE / "Projet9_Repli_demo.pdf")).pages) == len(bs.ETAPES)


# ---------------------------------------------------------------------------------------------------- repli de démonstration
def test_chaque_etape_du_repli_a_sa_capture_reelle():
    for fichier, *_ in bs.ETAPES:
        png = RACINE / "soutenance" / "repli" / f"{fichier}.png"
        assert png.exists() and png.stat().st_size > 20_000, f"capture absente ou vide : {fichier}"


def test_le_script_de_demo_a_huit_etapes_comme_le_repli():
    lignes = [ligne for ligne in DEMO.splitlines() if re.match(r"\| [1-8] \| \d:\d\d → \d:\d\d \|", ligne)]
    assert len(lignes) == len(bs.ETAPES) == 8
    assert lignes[-1].split("|")[2].strip().endswith("5:00"), "la démonstration tient en 5 minutes"
    fins = [ligne.split("|")[2].split("→")[1].strip() for ligne in lignes]
    debuts = [ligne.split("|")[2].split("→")[0].strip() for ligne in lignes]
    assert debuts[1:] == fins[:-1], "les minutages s'enchaînent sans trou ni chevauchement"


def test_les_adresses_directes_de_la_demo_visent_des_pages_qui_existent():
    trouvees = re.findall(r"nav_groupe=([^&`]+)&nav_page=([^&`]+)", DEMO)
    assert trouvees
    from urllib.parse import unquote
    for g, p in trouvees:
        g, p = unquote(g), unquote(p)
        assert navigation.groupe_de(p) == g, f"{g} › {p} n'existe pas dans l'application"


def test_les_chiffres_de_la_demo_sont_ceux_de_la_fiche_de_revision():
    for attendu in ("84,1 %", "35,6 %", "−7,3 %", "+179,9 %", "39,6 %"):
        assert attendu in DEMO and attendu in REVISION


# ---------------------------------------------------------------------------------------------------- identité
def test_identite_vide_reste_a_renseigner_jamais_inventee(tmp_path):
    assert set(identite.charger(tmp_path / "absent.json").values()) == {identite.MANQUANT}
    f = tmp_path / "i.json"
    f.write_text(json.dumps({"auteur": "  ", "annee": None, "encadrant": 3}), encoding="utf-8")
    assert set(identite.charger(f).values()) == {identite.MANQUANT}
    f.write_text("{pas du json", encoding="utf-8")
    assert set(identite.charger(f).values()) == {identite.MANQUANT}


def test_identite_renseignee_est_reprise_et_echappee(tmp_path):
    f = tmp_path / "i.json"
    f.write_text(json.dumps({"auteur": "A. Exemple <b>", "annee": "2026-2027"}), encoding="utf-8")
    ident = identite.charger(f)
    assert ident["auteur"] == "A. Exemple <b>" and ident["annee"] == "2026-2027" and ident["encadrant"] == identite.MANQUANT
    h = bs.html_fiche(ident)
    assert "A. Exemple &lt;b&gt;" in h and "<b>A. Exemple" not in h, "le HTML est échappé"


def test_le_fichier_identite_du_depot_est_valide_et_sans_donnee_inventee():
    brut = json.loads((RACINE / "identite.json").read_text(encoding="utf-8"))
    assert set(identite.CHAMPS) <= set(brut)
    for champ in identite.CHAMPS:
        assert brut[champ] is None or isinstance(brut[champ], str)


@pytest.mark.parametrize("fichier", ["rapport/build_rapport.py", "dossier/build_dossier.py", "presentation/build_pptx.js"])
def test_les_generateurs_lisent_le_fichier_identite(fichier):
    source = (RACINE / fichier).read_text(encoding="utf-8")
    assert "identite" in source.lower()
