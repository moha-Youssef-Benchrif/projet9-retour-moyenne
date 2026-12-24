"""Fabrique le PDF « Concepts clés et interprétation » : les concepts du site, la lecture de chaque page, et le contenu de la présentation.

Sources (rien n'est recopié à la main, tout est extrait ou généré) :
  * meanrev/aide.py : glossaire (termes, définitions, formules) et limites ;
  * guide/guide.md : récapitulatif des concepts (chap. 7), méthode de jugement (chap. 5), interprétation de chaque page (chap. 4) ;
  * Projet9_Presentation.pptx : texte des diapositives et notes de l'orateur ;
  * concepts/concepts.md : texte rédigé à la main (introduction, avertissements).

Usage :  python concepts/build_concepts.py
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import markdown
from pypdf import PdfReader

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
BUILD = ICI / "build"
SORTIE = RACINE / "Projet9_Concepts_cles.pdf"
PPTX = RACINE / "Projet9_Presentation.pptx"
sys.path.insert(0, str(RACINE / "guide"))
sys.path.insert(0, str(RACINE))

import build_guide as bg  # noqa: E402

from meanrev import __version__, navigation  # noqa: E402

DATE = "24 décembre 2026"
CSS = bg.CSS + """
h2 { break-before: auto; }
h3.diapo { font-size: 10.5pt; margin: 12px 0 3px; }
.diapo-bloc { break-inside: avoid; margin-bottom: 4px; }
.oral { border-left: 3px solid #5b7083; background: #f4f6f8; padding: 3px 9px; font-size: 9pt; color: #333; margin: 3px 0 8px; }
.oral b { color: #12456e; }
.gloss td:first-child { min-width: 30mm; }
figure img.carte { max-height: 170mm; }
"""


def lire_guide() -> str:
    return (RACINE / "guide" / "guide.md").read_text(encoding="utf-8")


def section(guide: str, debut: str, fin: str) -> str:
    """Texte de guide.md entre deux repères de titre (début inclus, fin exclue)."""
    m = re.search(rf"^{re.escape(debut)}[^\n]*\n(.*?)(?=^{re.escape(fin)})", guide, re.S | re.M)
    assert m, f"section « {debut} » introuvable dans guide.md"
    return m.group(1)


# ---------------------------------------------------------------------------------------------------- guide : concepts et jugement
def chap_concepts(guide: str) -> str:
    texte = section(guide, "# 7. Récapitulatif des concepts", "# 8. Dépannage")
    texte = texte.replace('src="build/', 'src="../guide/build/').replace('<img ', '<img class="carte" ', 1)
    texte = re.sub(r"<b>Figure 7\.1\.</b>\s*", "", texte)
    for ancien, nouveau in (("## 7.1 ", "## 3.1 "), ("## 7.2 ", "## 3.2 "), ("## 7.3 ", "## 3.3 "), ("## 7.4 ", "## 3.4 "), ("## 7.5 ", "## 3.5 ")):
        assert ancien in texte, ancien
        texte = texte.replace(ancien, nouveau)
    return texte


def chap_jugement(guide: str) -> str:
    texte = section(guide, "# 5. Comment juger un résultat", "# 6. Sept expériences")
    texte = re.sub(r"<figure>.*?</figure>", "", texte, flags=re.S)
    return texte.replace("## 5.1 ", "## 5.1 ")


# ---------------------------------------------------------------------------------------------------- guide : interprétation page par page
SAUF = ("**Ce que vous voyez", "**Ce que vous pouvez faire")


def interpretation_page(page: str, guide: str) -> str:
    m = re.search(rf"^## 4\.\d+ [^\n]*› {re.escape(page)}\n(.*?)(?=^## |^# )", guide, re.S | re.M)
    assert m, f"page {page} absente de guide.md"
    corps = re.sub(r"<figure>.*?</figure>", "", m.group(1), flags=re.S)
    blocs = [b.strip() for b in re.split(r"\n\s*\n", corps) if b.strip()]
    return "\n\n".join(b for b in blocs if not b.startswith(SAUF))


def chap_pages(guide: str) -> str:
    sortie: list[str] = []
    n = 0
    for groupe, pages in navigation.GROUPES:
        for page, desc in pages:
            n += 1
            sortie.append(f"\n## 4.{n} {groupe} › {page}\n\n*{desc}*\n\n{interpretation_page(page, guide)}\n")
    return "\n".join(sortie)


# ---------------------------------------------------------------------------------------------------- présentation (pptx)
def _paragraphes(xml: str) -> list[str]:
    sortie = []
    for p in re.findall(r"<a:p>.*?</a:p>|<a:p [^>]*>.*?</a:p>", xml, re.S):
        t = html.unescape("".join(re.findall(r"<a:t>(.*?)</a:t>", p, re.S))).strip()
        if t:
            sortie.append(t)
    return sortie


def lire_pptx() -> list[dict[str, object]]:
    z = zipfile.ZipFile(PPTX)
    noms = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.findall(r"\d+", n)[0]))
    diapos = []
    for i, nom in enumerate(noms, start=1):
        lignes = _paragraphes(z.read(nom).decode("utf-8"))
        if lignes and lignes[-1] == str(i):  # numéro de diapositive
            lignes = lignes[:-1]
        fusion: list[str] = []
        retenue = ""
        for ligne in lignes:  # un chiffre-clé isolé est rattaché à la ligne suivante
            if re.fullmatch(r"[\d  .,%+−-]{1,9}", ligne) and not retenue:
                retenue = ligne
                continue
            fusion.append(f"{retenue} — {ligne}" if retenue else ligne)
            retenue = ""
        rels = z.read(f"ppt/slides/_rels/slide{i}.xml.rels").decode("utf-8")
        notes = re.search(r"notesSlides/(notesSlide\d+\.xml)", rels)
        oral = ""
        if notes:
            lignes_n = _paragraphes(z.read(f"ppt/notesSlides/{notes.group(1)}").decode("utf-8"))
            oral = " ".join(x for x in lignes_n if not re.fullmatch(r"\d+", x))
        diapos.append({"n": i, "titre": fusion[0] if fusion else f"Diapositive {i}", "lignes": fusion[1:], "oral": oral})
    return diapos


def chap_presentation() -> str:
    diapos = lire_pptx()
    sortie = [f'<p class="mini">{len(diapos)} diapositives lues dans <code>{PPTX.name}</code> : le texte de chaque diapositive, puis, quand il existe, les notes de l\'orateur.</p>']
    for d in diapos:
        lignes = "".join(f"<li>{html.escape(str(x))}</li>" for x in d["lignes"])  # type: ignore[attr-defined]
        oral = f'<div class="oral"><b>À l\'oral.</b> {html.escape(str(d["oral"]))}</div>' if d["oral"] else ""
        sortie.append(f'<div class="diapo-bloc"><h3 class="diapo">Diapositive {d["n"]} · {html.escape(str(d["titre"]))}</h3><ul>{lignes}</ul>{oral}</div>')
    return "".join(sortie)


# ---------------------------------------------------------------------------------------------------- assemblage
def corps_html() -> str:
    md = (ICI / "concepts.md").read_text(encoding="utf-8")
    md = md.replace("{{NB_TERMES}}", str(len(bg.aide.GLOSSAIRE)))
    guide = lire_guide()
    blocs = {"{{CONCEPTS}}": chap_concepts(guide), "{{JUGEMENT}}": chap_jugement(guide), "{{PAGES}}": chap_pages(guide)}
    htmls = {"{{PRESENTATION}}": chap_presentation(), "{{GLOSSAIRE}}": f'<div class="gloss">{bg.annexe_glossaire()}</div>', "{{LIMITES}}": bg.annexe_limites()}
    for cle, bloc in blocs.items():
        assert cle in md, cle
        md = md.replace(cle, bloc)
    for cle, bloc in htmls.items():
        assert cle in md, cle
        md = md.replace(cle, f'\n<div markdown="0">{bloc}</div>\n')
    return markdown.markdown(md, extensions=["extra", "md_in_html", "sane_lists"], output_format="html5")


def couverture() -> str:
    return ('<section class="cover"><div class="type">Concepts clés et interprétation</div>'
            '<div class="titre">Comprendre le site et lire ses résultats</div>'
            '<div class="sous">Projet 9 : trading par retour à la moyenne. Les concepts utilisés, la façon d\'interpréter chaque page, '
            'et ce que dit la présentation.</div>'
            f'<table><tr><td>Version du projet</td><td>{html.escape(__version__)}</td></tr><tr><td>Rédigé le</td><td>{DATE}</td></tr>'
            f'<tr><td>Sources</td><td>glossaire du site ({len(bg.aide.GLOSSAIRE)} termes), guide d\'utilisation, présentation (25 diapositives)</td></tr>'
            '<tr><td>Pour qui</td><td>toute personne qui doit expliquer ou défendre la méthode : jury, relecteur, lecteur du rapport</td></tr></table>'
            '<div class="mention">Projet éducatif d\'analyse historique. Ce document ne constitue pas un conseil en investissement : '
            'une performance passée ne garantit pas les performances futures.</div></section>')


def assembler(corps: str, pages: dict[str, int] | None) -> str:
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><base href="{ICI.as_uri()}/">'
            f"<title>Projet 9 : concepts clés et interprétation</title><style>{CSS}</style></head><body>"
            f"{couverture()}{bg.table_des_matieres(bg.titres(corps), pages)}{corps}</body></html>")


def imprimer(contenu: str, pdf: Path) -> None:
    src = BUILD / "concepts.html"
    src.write_text(contenu, encoding="utf-8")
    if pdf.exists():
        pdf.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([bg.navigateur(), "--headless", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                        f"--user-data-dir={Path(tmp) / 'profil'}", f"--print-to-pdf={pdf}", src.as_uri()],
                       capture_output=True, text=True, timeout=300, check=False)
    if not pdf.exists():
        sys.exit("ÉCHEC : PDF non créé")


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    corps = corps_html()
    entrees = [t for _, t in bg.titres(corps)]
    pages: dict[str, int] | None = None
    brut = BUILD / "concepts_brut.pdf"
    for passe in (1, 2, 3):
        imprimer(assembler(corps, pages), brut)
        sig = bg.signets(brut)
        nouveau = {t: sig.get(t.strip(), 0) for t in entrees if t.strip() in sig}
        print(f"passe {passe} : {len(PdfReader(str(brut)).pages)} pages, {len(nouveau)}/{len(entrees)} titres repérés")
        if nouveau == pages:
            break
        pages = nouveau
    shutil.copyfile(brut, SORTIE)
    print("OK", SORTIE.name, ":", len(PdfReader(str(SORTIE)).pages), "pages")


if __name__ == "__main__":
    main()
