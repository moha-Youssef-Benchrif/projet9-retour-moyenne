"""Fabrique le guide de référence de l'interface (PDF) : chaque zone, chaque contrôle, chaque page.

Sources : interface/inventaire.json (relevé de l'application réelle par ``inventaire.py``), meanrev/navigation.py (pages et adresses),
guide/guide.md (explications des pages), guide/captures/*.png (captures réelles), interface/interface.md (texte rédigé à la main).
Tout ce qui est un libellé, une valeur, un défaut ou une aide est GÉNÉRÉ depuis l'inventaire : rien n'est recopié à la main.

Usage :  python interface/inventaire.py  puis  python interface/build_interface.py
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import markdown
from pypdf import PdfReader

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
BUILD = ICI / "build"
SORTIE = RACINE / "Projet9_Guide_interface.pdf"
sys.path.insert(0, str(RACINE / "guide"))
sys.path.insert(0, str(RACINE))

import build_guide as bg  # noqa: E402

from meanrev import __version__, navigation  # noqa: E402

DATE = "19 décembre 2026"
CSS = bg.CSS + """
figure img.large { max-height: 215mm; }
.cover .type { letter-spacing: .1em; }
h2 { break-before: auto; }
table td:nth-child(2) { min-width: 22mm; }
.mini { font-size: 8.4pt; color: #444; }
"""
TYPES = {"Slider": "Curseur", "SelectSlider": "Curseur à valeurs", "Selectbox": "Liste déroulante", "ButtonGroup": "Boutons de choix",
         "NumberInput": "Champ numérique", "Button": "Bouton", "DownloadButton": "Téléchargement", "Radio": "Choix unique",
         "TextInput": "Champ de texte", "DateInput": "Date", "Checkbox": "Case à cocher", "Toggle": "Interrupteur"}
COMMUNS: list[str] = []  # renseigné dans main() : indicateurs du bandeau et de la synthèse, communs à toutes les pages
VALEURS_INTERNES = {"long_only": "Long seulement"}


def esc(x: object) -> str:
    return html.escape(str(x))


def nombre(v: float) -> str:
    if float(v).is_integer():
        return str(int(v))
    return f"{v:g}".replace(".", ",")


def _horodatage(v: float) -> str:
    return datetime.fromtimestamp(v / 1e6, tz=UTC).strftime("%Y-%m-%d")


def valeurs(w: dict[str, Any]) -> str:
    if w.get("options"):
        return " · ".join(esc(o) for o in w["options"])
    if w.get("min") is not None and w.get("max") is not None:
        if w["min"] > 1e12:  # curseur de dates : l'inventaire contient des microsecondes
            return f"{_horodatage(w['min'])} → {_horodatage(w['max'])} (pas : 1 jour)"
        pas = f" (pas : {nombre(w['step'])})" if w.get("step") else ""
        return f"{nombre(w['min'])} → {nombre(w['max'])}{pas}"
    return {"Button": "clic", "DownloadButton": "clic"}.get(w["type"], "libre")


def defaut(w: dict[str, Any]) -> str:
    d = w.get("defaut")
    if w["type"] in ("Button", "DownloadButton") or d in (None, False, ""):
        return "—"
    if isinstance(d, list):
        return " → ".join(esc(x) for x in d)
    if isinstance(d, float):
        return nombre(d)
    return esc(VALEURS_INTERNES.get(d, d))


def tableau_controles(ws: list[dict[str, Any]], avec_cle: bool = True) -> str:
    lignes = [[f"<b>{esc(w['label'])}</b>", esc(TYPES.get(w["type"], w["type"])), valeurs(w), defaut(w),
               esc(w["aide"]) if w.get("aide") else '<span class="mini">pas de bulle</span>'] + ([f"<code>{esc(w['key'])}</code>"] if avec_cle else [])
              for w in ws]
    return bg._tableau(["Contrôle", "Type", "Valeurs possibles", "Défaut", "Bulle d'aide (?)"] + (["Clé"] if avec_cle else []), lignes)


# ---------------------------------------------------------------------------------------------------- chapitres générés
def chap_barre(d: dict[str, Any]) -> str:
    b = d["barre_laterale"]
    par_cle = {w["key"]: w for w in b["widgets"]}
    vus: set[str] = set()
    sortie = [f"<p>La barre latérale contient <b>{len(b['widgets'])} contrôles</b>. Chaque modification recalcule tout le site. "
              f"Titres relevés : « {esc(b['titres'][0])} » puis « {esc(b['titres'][1])} ».</p>"]
    haut = [w for w in b["widgets"] if not any(w["key"] in cles for cles in b["rubriques"].values())]
    sortie.append(f"<h2>3.1 Actif et période</h2>{tableau_controles([w for w in haut if w['key'] in ('ticker', 'periode', 'btn_maj')])}")
    vus |= {w["key"] for w in haut}
    for i, (rub, cles) in enumerate(b["rubriques"].items(), start=2):
        sortie.append(f"<h2>3.{i} Rubrique « {esc(rub)} »</h2>{tableau_controles([par_cle[c] for c in cles])}")
        vus |= set(cles)
    reste = [w for w in b["widgets"] if w["key"] not in vus]
    if reste:
        sortie.append(f"<h2>3.{len(b['rubriques']) + 2} Autres contrôles</h2>{tableau_controles(reste)}")
    return "".join(sortie)


def chap_navigation() -> str:
    lignes = []
    for g, pages in navigation.GROUPES:
        for p, desc in pages:
            url = esc(f"nav_groupe={g}&nav_page={p}")
            lignes.append([f"<b>{esc(g)}</b>", f"<b>{esc(p)}</b>", esc(desc), f"<code>{url}</code>"])
    return bg._tableau(["Section", "Page", "Rôle affiché sous la navigation", "Adresse directe (après http://localhost:8501/?)"], lignes)


def liste(titre: str, elems: list[str]) -> str:
    propres = [e for e in dict.fromkeys(elems) if e and "illisible" not in e]
    if not propres:
        return ""
    return f"<p><b>{titre}</b> : " + " · ".join(esc(e) for e in propres) + "</p>"


def fiche_zone(titre: str, widgets: list[dict[str, Any]], inds: list[str], sous: list[str], tabl: list[Any], grs: list[str]) -> str:
    out = []
    if widgets:
        out.append(f"<p><b>Contrôles</b></p>{tableau_controles(widgets, avec_cle=False)}")
    out.append(liste("Sous-titres", sous))
    out.append(liste("Indicateurs", inds))
    for t in tabl:
        cols = t if isinstance(t, list) else t.get("colonnes", []) if isinstance(t, dict) else []
        if cols:
            out.append(f'<p><b>Tableau</b> — colonnes : {" · ".join(esc(c) for c in cols)}</p>')
    out.append(liste("Graphiques", grs))
    return "".join(out)


def extrait_guide(page: str, guide: str) -> str:
    """Récupère, dans guide.md, la figure et les paragraphes « À quoi sert-elle ? », « Ce que vous voyez », « Ce que vous pouvez faire »."""
    m = re.search(rf"^## 4\.\d+ [^\n]*› {re.escape(page)}\n(.*?)(?=^## |^# )", guide, re.S | re.M)
    if not m:
        return ""
    corps = m.group(1)
    figures = re.findall(r"<figure>.*?</figure>", corps, re.S)
    paras = [p for p in re.findall(r"^\*\*(?:À quoi sert-elle \?|Ce que vous voyez\.|Ce que vous pouvez faire\.)[^\n]*", corps, re.M)]
    figs = "\n".join(re.sub(r"<b>Figure [\d.]+\.</b>\s*", "", f).replace('src="captures/', 'src="../guide/captures/') for f in figures)
    return figs + "\n\n" + "\n\n".join(paras)


def chap_pages(d: dict[str, Any]) -> str:
    guide = (RACINE / "guide" / "guide.md").read_text(encoding="utf-8")
    par_page = {p["page"]: p for p in d["pages"]}
    out: list[str] = []
    n = 0
    for g, pages in navigation.GROUPES:
        for p, desc in pages:
            n += 1
            fiche = par_page[p]
            url = esc(f"http://localhost:8501/?nav_groupe={g}&nav_page={p}")
            out.append(f"\n## 6.{n} {g} › {p}\n\n<p><b>Rôle affiché.</b> {esc(desc)}</p><p class=\"mini\">Adresse directe : <code>{url}</code></p>\n")
            out.append(extrait_guide(p, guide))
            out.append('\n<div markdown="0">')
            if fiche["onglets"]:
                out.append(f"<h3>Les {len(fiche['onglets'])} onglets de la page</h3>")
                for o in fiche["onglets"]:
                    out.append(f"<h4>Onglet « {esc(o['onglet'])} »</h4>"
                               + (fiche_zone(o["onglet"], o["widgets"], o["indicateurs"], o["sous_titres"], o["tableaux"], o["graphiques"])
                                  or '<p class="mini">Graphique et texte de lecture, sans contrôle propre.</p>'))
            hors = fiche_zone(p, fiche["hors_onglets"], [i for i in fiche["indicateurs_page"] if i not in COMMUNS],
                              [s for s in fiche["sous_titres"] if s], fiche["tableaux_page"], fiche["graphiques_page"])
            if hors:
                out.append("<h3>Éléments de la page hors onglets</h3>" + hors)
            if fiche["expanders"]:
                out.append(liste("Zones dépliables", [e for e in fiche["expanders"]]))
            out.append("</div>\n")
    return "\n".join(out)


def annexe_index(d: dict[str, Any]) -> str:
    lignes: list[list[str]] = []
    for w in d["barre_laterale"]["widgets"]:
        lignes.append([f"<b>{esc(w['label'])}</b>", "Barre latérale", esc(TYPES.get(w["type"], w["type"])), f"<code>{esc(w['key'])}</code>"])
    for p in d["pages"]:
        zones = [("", p["hors_onglets"])] + [(o["onglet"], o["widgets"]) for o in p["onglets"]]
        for onglet, ws in zones:
            for w in ws:
                lieu = f"{p['groupe']} › {p['page']}" + (f" › {onglet}" if onglet else "")
                lignes.append([f"<b>{esc(w['label'])}</b>", esc(lieu), esc(TYPES.get(w["type"], w["type"])), f"<code>{esc(w['key'])}</code>"])
    lignes.sort(key=lambda ligne: re.sub(r"<[^>]+>", "", ligne[0]).lower())
    return bg._tableau(["Contrôle", "Où le trouver", "Type", "Clé technique"], lignes) + f"<p class=\"mini\">{len(lignes)} contrôles au total.</p>"


# ---------------------------------------------------------------------------------------------------- assemblage
def corps_html(d: dict[str, Any]) -> str:
    md = (ICI / "interface.md").read_text(encoding="utf-8")
    blocs = {"{{BARRE}}": chap_barre(d), "{{NAVIGATION}}": chap_navigation(), "{{INDEX}}": annexe_index(d),
             "{{BANDEAU}}": liste("Six indicateurs du bandeau de données", d["bandeau"]), "{{SYNTHESE}}": liste("Quatre cartes de synthèse", d["synthese"])}
    for cle, bloc in blocs.items():
        assert cle in md, f"repère {cle} absent de interface.md"
        md = md.replace(cle, f'\n<div markdown="0">{bloc}</div>\n')
    assert "{{PAGES}}" in md
    md = md.replace("{{PAGES}}", chap_pages(d))
    return markdown.markdown(md, extensions=["extra", "md_in_html", "sane_lists"], output_format="html5")


def couverture(d: dict[str, Any]) -> str:
    nb_widgets = len(d["barre_laterale"]["widgets"]) + sum(len(p["hors_onglets"]) + sum(len(o["widgets"]) for o in p["onglets"]) for p in d["pages"])
    return ('<section class="cover"><div class="type">Guide de référence de l\'interface</div>'
            '<div class="titre">Chaque zone, chaque contrôle, chaque page</div>'
            '<div class="sous">Projet 9 : trading par retour à la moyenne. Ce que contient l\'écran, ce que fait chaque réglage, '
            'et ce que montre chacune des 17 pages.</div>'
            f'<table><tr><td>Version du projet</td><td>{esc(__version__)}</td></tr><tr><td>Rédigé le</td><td>{DATE}</td></tr>'
            f'<tr><td>Contrôles recensés</td><td>{nb_widgets} (relevés dans l\'application réelle)</td></tr>'
            '<tr><td>Pour qui</td><td>toute personne qui ouvre le site et veut savoir à quoi sert chaque élément de l\'écran</td></tr></table>'
            '<div class="mention">Projet éducatif d\'analyse historique. Ce document ne constitue pas un conseil en investissement : '
            'une performance passée ne garantit pas les performances futures.</div></section>')


def assembler(corps: str, pages: dict[str, int] | None, d: dict[str, Any]) -> str:
    entrees = bg.titres(corps)
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><base href="{ICI.as_uri()}/">'
            f"<title>Projet 9 : guide de référence de l'interface</title><style>{CSS}</style></head><body>"
            f"{couverture(d)}{bg.table_des_matieres(entrees, pages)}{corps}</body></html>")


def imprimer(contenu: str, pdf: Path) -> None:
    src = BUILD / "interface.html"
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
    d = json.loads((ICI / "inventaire.json").read_text(encoding="utf-8"))
    COMMUNS[:] = d["bandeau"] + d["synthese"]
    corps = corps_html(d)
    entrees = [t for _, t in bg.titres(corps)]
    pages: dict[str, int] | None = None
    brut = BUILD / "interface_brut.pdf"
    for passe in (1, 2, 3):
        imprimer(assembler(corps, pages, d), brut)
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
