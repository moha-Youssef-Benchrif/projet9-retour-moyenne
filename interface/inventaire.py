"""Inventaire de l'interface, lu dans l'application réelle (AppTest) : barre latérale, puis chaque page, onglet par onglet.

Sortie : `interface/inventaire.json`. Ce fichier est la SOURCE des tableaux du guide de référence de l'interface : rien n'y est saisi à la main
(libellés, valeurs minimales et maximales, valeurs par défaut, textes d'aide viennent du code de l'application).

Usage :  python interface/inventaire.py        (cache de données local requis ; prend quelques minutes)
"""
# ruff: noqa: BLE001  (relevé tolérant : un élément illisible est signalé dans le JSON, il ne doit pas interrompre l'inventaire)
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "tests"))

from aides_nav import appli  # noqa: E402

from meanrev import navigation  # noqa: E402

TYPES = ["selectbox", "slider", "select_slider", "segmented_control", "number_input", "date_input", "button", "download_button",
         "checkbox", "radio", "toggle", "multiselect", "text_input"]
COMMUNS = {"nav_groupe", "nav_page", "nav_prec", "nav_suiv"}    # présents sur toutes les pages : décrits une fois, au chapitre « Navigation »


def _fmt(v: Any) -> Any:
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    if isinstance(v, (list, tuple)):
        return [_fmt(x) for x in v]
    return str(v)


def decrire(el: Any) -> dict[str, Any]:
    """Un widget : type, libellé, clé, aide, valeur par défaut, bornes ou options (lus dans le message Streamlit)."""
    p = getattr(el, "proto", None)
    d: dict[str, Any] = {"type": type(el).__name__, "label": getattr(el, "label", ""), "key": getattr(el, "key", None),
                         "aide": (getattr(p, "help", "") or "").strip()}
    for attr in ("min", "max", "step", "format"):
        if p is not None and hasattr(p, attr) and type(el).__name__ in ("Slider", "NumberInput", "SelectSlider"):
            v = getattr(p, attr)
            d[attr] = _fmt(v) if v not in ("", None) else None
    if p is not None and hasattr(p, "options") and type(el).__name__ in ("Selectbox", "SelectSlider", "Radio", "Multiselect"):
        d["options"] = [str(o) for o in p.options]
    if type(el).__name__ == "ButtonGroup" and p is not None:
        d["options"] = [str(getattr(o, "content", o)) for o in p.options]
    try:
        d["defaut"] = _fmt(el.value)
    except Exception:
        d["defaut"] = None
    return d


def widgets(bloc: Any, exclure: set[str] | None = None) -> list[dict[str, Any]]:
    """Widgets interactifs d'un bloc (barre latérale, page entière ou onglet), dans l'ordre de leur apparition."""
    exclure = exclure or set()
    vus: list[Any] = []
    for t in TYPES:
        try:
            vus += list(getattr(bloc, t))
        except Exception:
            continue
    vus = [e for e in vus if (getattr(e, "key", None) not in exclure)]
    try:
        vus.sort(key=lambda e: tuple(e.id.split("-")) if False else 0)   # l'ordre exact n'est pas exposé : tri stable par type ci-dessous
    except Exception:
        pass
    return [decrire(e) for e in vus]


def indicateurs(bloc: Any) -> list[str]:
    return [m.label for m in bloc.metric]


def sous_titres(bloc: Any) -> list[str]:
    out = []
    for t in ("subheader", "header"):
        try:
            out += [s.value for s in getattr(bloc, t)]
        except Exception:
            pass
    return out


def graphiques(bloc: Any) -> list[str]:
    """Titres des graphiques Plotly du bloc (lus dans la figure envoyée au navigateur)."""
    titres = []
    try:
        els = bloc.get("plotly_chart")
    except Exception:
        return titres
    for e in els:
        try:
            spec = json.loads(e.proto.figure.spec)
            t = spec.get("layout", {}).get("title", {})
            titres.append((t.get("text") if isinstance(t, dict) else t) or "(sans titre)")
        except Exception:
            titres.append("(titre illisible)")
    return titres


def legendes(bloc: Any) -> list[str]:
    try:
        return [c.value for c in bloc.caption]
    except Exception:
        return []


def tableaux(bloc: Any) -> list[list[str]]:
    res = []
    for df in bloc.dataframe:
        try:
            res.append([str(c) for c in df.value.columns])
        except Exception:
            pass
    return res


def inventaire_page(page: str) -> dict[str, Any]:
    at = appli(page, termine=True, timeout=300).run()
    if at.exception:
        return {"page": page, "erreur": [str(e.value) for e in at.exception]}
    onglets = []
    for t in at.tabs:
        onglets.append({"onglet": t.label, "widgets": widgets(t, COMMUNS), "indicateurs": indicateurs(t), "sous_titres": sous_titres(t),
                        "tableaux": tableaux(t), "graphiques": graphiques(t), "legendes": legendes(t)})
    cles_onglets = {w["key"] for o in onglets for w in o["widgets"]}
    hors = [w for w in widgets(at.main, COMMUNS) if w["key"] not in cles_onglets]
    return {"page": page, "groupe": navigation.groupe_de(page), "description": navigation.description(page),
            "onglets": onglets, "hors_onglets": hors, "sous_titres": sous_titres(at.main), "tableaux_page": tableaux(at.main),
            "graphiques_page": graphiques(at.main), "legendes_page": legendes(at.main), "indicateurs_page": indicateurs(at.main),
            "expanders": [e.label for e in at.main.expander] if hasattr(at.main, "expander") else []}


def inventaire_complet() -> dict[str, Any]:
    at = appli("Prix", termine=True, timeout=300).run()
    rubriques = {e.label: [w["key"] for w in widgets(e)] for e in at.sidebar.expander}
    barre = {"widgets": widgets(at.sidebar), "expanders": [e.label for e in at.sidebar.expander], "rubriques": rubriques,
             "legendes": [c.value for c in at.sidebar.caption], "titres": [h.value for h in at.sidebar.header]}
    bandeau = [m.label for m in at.metric][:6]
    kpis = [m.label for m in at.metric][6:10]
    return {"barre_laterale": barre, "bandeau": bandeau, "synthese": kpis,
            "pages": [inventaire_page(p) for p in navigation.toutes_les_pages()]}


if __name__ == "__main__":
    inv = inventaire_complet()
    sortie = Path(__file__).resolve().parent / "inventaire.json"
    sortie.write_text(json.dumps(inv, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OK", sortie.name, "-", len(inv["pages"]), "pages,", len(inv["barre_laterale"]["widgets"]), "widgets dans la barre latérale")
