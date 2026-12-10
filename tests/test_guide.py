"""Guide d'utilisation et d'interprétation (PDF) : le texte reste cohérent avec l'application, les chiffres de REVISION.md et les fichiers fournis."""
from __future__ import annotations

import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "guide"))

import build_guide as bg  # noqa: E402

from meanrev import aide, config, navigation, partage  # noqa: E402

GUIDE = (RACINE / "guide" / "guide.md").read_text(encoding="utf-8")
REVISION = (RACINE / "REVISION.md").read_text(encoding="utf-8")
APP = (RACINE / "app.py").read_text(encoding="utf-8")


def _d1(x: float) -> str:
    """Un chiffre après la virgule, à la française : 2,0 ; 0,5."""
    return f"{x:.1f}".replace(".", ",")


def test_chaque_page_de_l_application_a_sa_fiche_dans_le_guide():
    for groupe, pages in navigation.GROUPES:
        for page, _ in pages:
            assert re.search(rf"^## 4\.\d+ {re.escape(groupe)} › {re.escape(page)}$", GUIDE, re.M), f"fiche absente : {groupe} › {page}"


def test_le_guide_n_a_pas_de_fiche_pour_une_page_inexistante():
    fiches = re.findall(r"^## 4\.\d+ (.+) › (.+)$", GUIDE, re.M)
    assert len(fiches) == len(navigation.toutes_les_pages()) == 17
    for groupe, page in fiches:
        assert navigation.groupe_de(page) == groupe, f"{groupe} › {page} n'existe pas dans l'application"


def test_les_captures_et_diagrammes_references_existent():
    for src in re.findall(r'<img src="([^"]+)"', GUIDE):
        if src.startswith("captures/"):
            assert (RACINE / "guide" / src).exists(), f"capture absente : {src}"
        else:
            assert src.startswith("build/"), src
            assert (RACINE / "guide" / "diagrammes" / (Path(src).stem + ".mmd")).exists(), f"diagramme source absent pour {src}"


def test_chaque_capture_est_utilisee_et_non_vide():
    utilisees = {Path(s).name for s in re.findall(r'<img src="captures/([^"]+)"', GUIDE)}
    fichiers = {p.name for p in (RACINE / "guide" / "captures").glob("*.png")}
    assert utilisees <= fichiers
    assert fichiers - utilisees <= {"p_cout.png"}, f"captures non utilisées : {fichiers - utilisees}"
    for nom in utilisees:
        assert (RACINE / "guide" / "captures" / nom).stat().st_size > 15_000, nom


def test_les_reperes_des_annexes_generees_sont_presents_une_fois():
    for repere in ("{{PAGES}}", "{{PARAMS}}", "{{GLOSSAIRE}}", "{{LIMITES}}"):
        assert GUIDE.count(repere) == 1, repere


def test_les_annexes_generees_suivent_le_code(monkeypatch):
    monkeypatch.setattr(bg, "rendre_equation", lambda cle, latex: None)   # pas de matplotlib ici : le test porte sur le contenu
    pages = bg.annexe_pages()
    assert pages.count("<tr>") - 1 == 17 and all(p in pages for p in navigation.toutes_les_pages())
    assert bg.annexe_glossaire().count("<tr>") - 1 == len(aide.GLOSSAIRE)
    assert bg.annexe_limites().count("<li>") == len(aide.LIMITES)
    assert bg.annexe_parametres().count("<tr>") - 1 == len(config.tableau_parametres(config.Params()))


def test_les_valeurs_par_defaut_du_tableau_de_la_barre_laterale_sont_celles_du_code():
    p = config.Params()
    attendus = [f"| **Fenêtre glissante** | 5 à 120 jours | {p.fenetre} |", f"| **Seuil d'entrée \\|z\\|** | 0,5 à 4 | {_d1(p.seuil_entree)}",
                f"| **Seuil de sortie \\|z\\|** | 0 à 2 | {_d1(p.seuil_sortie)}", f"| **Stop sur \\|z\\|** | 0 à 6 (0 = off) | {_d1(p.stop_z)}",
                f"| **Frais** | 0 à 100 bps | {p.frais_bps:g}", f"| **Slippage** | 0 à 100 bps | {p.slippage_bps:g}",
                f"| **Part Réglage** | 50 à 90 % | {p.part_reglage * 100:.0f} %", f"| **Taux sans risque annuel** | 0 à 20 % | {p.taux_sans_risque * 100:.0f} %",
                f"| **Durée maximale** | 0 à 120 jours (0 = off) | {p.duree_max}", f"| **Stop de perte** | 0 à 30 % (0 = off) | {p.stop_perte_pct * 100:.0f} %"]
    for a in attendus:
        assert a in GUIDE, f"valeur par défaut incohérente avec le code : {a}"


def test_les_plages_des_curseurs_du_guide_sont_celles_de_l_application():
    plages = {"Fenêtre glissante (jours)": (5, 120), "Seuil d'entrée |z|": (0.5, 4.0), "Seuil de sortie |z|": (0.0, 2.0),
              "Stop sur |z| (0 = désactivé)": (0.0, 6.0), "Durée maximale (jours, 0 = désactivé)": (0, 120)}
    for libelle, (lo, hi) in plages.items():
        m = re.search(rf'st\.slider\("{re.escape(libelle)}", ([\d.]+), ([\d.]+)', APP)
        assert m, libelle
        assert (float(m.group(1)), float(m.group(2))) == (float(lo), float(hi)), f"plage modifiée dans l'application : {libelle}"
    assert "| 5 à 120 jours |" in GUIDE and "0,5 à 4" in GUIDE and "0 à 6 (0 = off)" in GUIDE


def test_les_parametres_d_url_de_l_annexe_c_sont_ceux_de_l_application():
    for cle in partage.CLES_URL.values():
        assert f"`{cle}`" in GUIDE, f"paramètre d'URL absent de l'annexe C : {cle}"
    assert "`ticker`" in GUIDE and "nav_groupe" in GUIDE and "nav_page" in GUIDE


def test_les_chiffres_des_experiences_sont_ceux_de_la_fiche_de_revision():
    lignes = [ligne for ligne in GUIDE.splitlines() if re.match(r"\| [0-6] \| \*\*", ligne)]
    assert len(lignes) == 7
    for chiffre in ("84,1 %", "58,3 %", "73,6 %", "37,7 %", "35,6 %", "52,2 %", "−7,3 %", "40,7 %", "+179,9 %", "−24,5 %", "−10,5 %"):
        assert chiffre in GUIDE and chiffre in REVISION, f"{chiffre} absent du guide ou de REVISION.md"
    for ligne in lignes:
        assert re.search(r"\*\*[−\d]", ligne), ligne


def test_le_guide_dit_que_ce_n_est_pas_un_conseil_et_n_invente_pas_d_identite():
    assert "conseil en investissement" in GUIDE
    assert "[à renseigner]" not in GUIDE
    assert "Auteur" not in GUIDE


def test_le_pdf_du_guide_est_a_jour_et_complet():
    from pypdf import PdfReader
    pdf = RACINE / "Projet9_Guide_utilisation.pdf"
    assert pdf.exists()
    lecteur = PdfReader(str(pdf))
    assert 25 <= len(lecteur.pages) <= 60
    titres = []

    def parcourir(noeuds):
        for n in noeuds:
            titres.extend([] if isinstance(n, list) else [str(n.title)])
            if isinstance(n, list):
                parcourir(n)
    parcourir(lecteur.outline)
    chapitres = re.findall(r"^# (.+)$", GUIDE, re.M)
    assert len(chapitres) >= 13
    for titre in chapitres:
        assert titre in titres, f"chapitre absent du PDF : {titre}"
    texte = "\n".join(p.extract_text() or "" for p in lecteur.pages[:3])
    assert "Utiliser et interpréter le site" in texte and "Table des matières" in texte
