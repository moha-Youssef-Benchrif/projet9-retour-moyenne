"""Habillage de l'interface Streamlit : CSS, cartes KPI, tableaux et notes de lecture.

Le thème (couleurs, rayon, polices) est dans `.streamlit/config.toml`. Ce module ne contient que ce que le thème ne sait
pas faire : masquer l'habillage de Streamlit, cartes à contour, pastilles et notes de lecture. Les sélecteurs CSS
visent des attributs `data-testid` documentés et des classes `st-key-<clé>` (clés posées par nous), jamais les classes
générées (`css-xxxx`) qui changent à chaque version.
"""
from __future__ import annotations

import html
import re
from typing import Any, cast

import pandas as pd
import streamlit as st

ENCRE, GRIS, BORDURE, FOND, CARTE = "#111111", "#4A4A4A", "#E5E5E5", "#F9F9F6", "#FFFFFF"   # gris relevé : texte secondaire lisible (≈ 8,4:1 sur le fond)
BORDURE_CHAMP = "#85857F"   # contour des champs de saisie : ≥ 3:1 (WCAG 1.4.11), la bordure fine #E5E5E5 ne fait que 1,2:1
VERT, ROUGE = "#2F6F4F", "#A63D2F"
ORANGE, FOND_ORANGE = "#7A5416", "#F3EAD7"   # pastille « ouverte » : 5,65:1 (l'ancien #9A6B1F n'en faisait que 3,9)
FOND_VERT, FOND_ROUGE, FOND_NEUTRE = "#E6F0EA", "#F5E3E0", "#EEEEEA"

CSS = f"""
<style>
/* --- habillage Streamlit masqué : pied de page, menu, décoration (la barre latérale reste utilisable) --- */
footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {{ display: none !important; visibility: hidden; }}
[data-testid="stHeader"] {{ background: transparent; }}

/* --- typographie : titres en Instrument Serif (affichage), texte en Inter ; polices auto-hébergées (static/fonts) --- */
.stApp {{ -webkit-font-smoothing: antialiased; }}
h1 {{ letter-spacing: -0.02em; line-height: 1.02; }}
h1 em {{ color: #64748B; font-style: italic; }}          /* mot mis en valeur dans le titre */
h2, h3 {{ letter-spacing: -0.01em; line-height: 1.1; }}
[data-testid="stMain"] h3 {{ margin-top: .6rem; padding-bottom: .25rem; border-bottom: 1px solid {BORDURE}; }}
[data-testid="stSidebar"] h2 {{ font-size: 2.2rem; }}
[data-testid="stSidebar"] .stButton button p {{ font-size: .85rem; white-space: nowrap; }}

/* --- libellés et textes secondaires : plus gros, plus foncés, plus gras --- */
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label {{ color: {ENCRE}; font-weight: 600; font-size: .95rem; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: {GRIS}; font-size: .9rem; }}
[data-testid="stSliderThumbValue"], [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {{ color: {ENCRE}; font-weight: 600; font-size: .85rem; }}
[data-testid="stExpander"] summary {{ font-weight: 600; }}
[data-testid="stSidebar"] [data-testid="stExpander"] summary p {{ font-size: .92rem; }}

/* --- cartes : toute zone à clé « carte… » ou « kpi… » --- */
[class*="st-key-carte"], [class*="st-key-kpi"] {{
  background: {CARTE}; border: 1px solid {BORDURE}; border-radius: 8px; padding: 1rem 1.15rem;
  box-shadow: 0 1px 0 rgba(17,17,17,0.02); transition: border-color .15s ease;
}}
[class*="st-key-kpi"]:hover {{ border-color: #BDBDB5; }}
[class*="st-key-kpisynth"] {{ min-height: 10rem; }}   /* les quatre cartes de synthèse gardent la même hauteur, avec ou sans tendance */
[class*="st-key-kpi"] [data-testid="stMetricLabel"] p {{
  font-size: .78rem; letter-spacing: .07em; text-transform: uppercase; color: {GRIS}; font-weight: 700;
}}
/* grands chiffres de la synthèse en caractère d'affichage */
[class*="st-key-kpisynth"] [data-testid="stMetricValue"], [class*="st-key-kpisynth"] [data-testid="stMetricValue"] * {{
  font-family: "Instrument Serif", Georgia, serif; font-weight: 400; font-size: 3rem; letter-spacing: -0.01em; line-height: 1;
}}
/* les chiffres restent alignés d'une carte à l'autre ; le texte long (horodatage) peut passer à la ligne */
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
  font-variant-numeric: tabular-nums; white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; overflow-wrap: anywhere; line-height: 1.15;
}}
[data-testid="stMetricDelta"] {{ font-size: .9rem; font-weight: 600; }}
.kpi-contexte {{ color: {GRIS}; font-size: .85rem; line-height: 1.35; margin-top: .15rem; }}

/* --- boutons, onglets, champs --- */
.stButton > button, .stDownloadButton > button {{ border-radius: 8px; font-weight: 550; transition: all .15s ease; }}
.stButton > button[kind="secondary"] {{ background: {CARTE}; border: 1px solid {BORDURE}; color: {ENCRE}; }}
.stButton > button[kind="secondary"]:hover {{ border-color: {ENCRE}; }}
.stButton > button[kind="primary"]:hover {{ opacity: .88; }}
[data-baseweb="tab-list"] {{ gap: .25rem; border-bottom: 1px solid {BORDURE}; }}
[data-baseweb="tab"] {{ padding-left: .9rem; padding-right: .9rem; color: {GRIS}; font-size: .98rem; }}
[data-baseweb="tab"][aria-selected="true"] {{ color: {ENCRE}; font-weight: 600; }}
[data-baseweb="tab-highlight"] {{ background-color: {ENCRE}; height: 2px; }}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="base-input"] {{
  background: {CARTE}; border-color: {BORDURE_CHAMP}; border-radius: 8px;
}}
[data-testid="stExpander"] details {{ background: {CARTE}; border: 1px solid {BORDURE}; border-radius: 8px; }}
[data-testid="stAlert"] {{ border-radius: 8px; border: 1px solid {BORDURE}; }}
[data-testid="stDataFrame"] {{ border: 1px solid {BORDURE}; border-radius: 8px; overflow: hidden; }}
[data-testid="stSidebar"] [data-testid="stExpander"] details {{ background: {CARTE}; }}

/* --- en-tête : pastilles de méthode --- */
.hero-kicker {{ font-size: .78rem; letter-spacing: .12em; text-transform: uppercase; color: {GRIS}; font-weight: 700; }}
.hero-puces {{ display: flex; flex-wrap: wrap; gap: .4rem; margin: .35rem 0 .15rem; }}
.puce {{ display: inline-flex; gap: .4rem; align-items: baseline; background: {CARTE}; border: 1px solid {BORDURE};
  border-radius: 999px; padding: .25rem .8rem; font-size: .85rem; color: {ENCRE}; font-weight: 600; white-space: nowrap; }}
.puce b {{ color: {GRIS}; font-weight: 500; }}

/* --- notes de lecture et lectures de tableaux --- */
[class*="st-key-lecture"] {{ border-left: 3px solid {ENCRE}; background: {CARTE}; border-radius: 0 8px 8px 0;
  padding: .55rem 1rem; margin: .35rem 0 .75rem; font-size: .96rem; }}
[class*="st-key-lecture"] p strong:first-child {{ font-family: "Instrument Serif", Georgia, serif; font-weight: 400; font-size: 1.3rem; }}
[class*="st-key-lecture"] p {{ margin: .15rem 0; }}
[class*="st-key-note"] {{ color: {GRIS}; font-size: .85rem; }}

@media (max-width: 700px) {{
  [class*="st-key-carte"], [class*="st-key-kpi"] {{ padding: .75rem .85rem; }}
  .puce {{ white-space: normal; }}
}}
</style>
"""

def injecter_css() -> None:
    """À appeler une fois par exécution du script, tout en haut : le bloc CSS est ré-injecté à chaque relance.

    Remet aussi à zéro le compteur de clés : une clé identique d'une relance à l'autre évite de reconstruire les cartes.
    """
    st.session_state["_ui_n"] = 0
    st.html(CSS)
    # La page doit se déclarer en français (lecteurs d'écran, césure, correcteur) : Streamlit sert `lang="en"` par défaut.
    st.html("<script>document.documentElement.lang = 'fr';</script>", unsafe_allow_javascript=True)


def _cle(prefixe: str, texte: str) -> str:
    """Clé unique et sûre pour un conteneur (`st-key-…`) : lettres, chiffres et tirets bas uniquement."""
    slug = re.sub(r"[^a-z0-9]+", "_", texte.lower()).strip("_")[:24]
    st.session_state["_ui_n"] = st.session_state.get("_ui_n", 0) + 1
    return f"{prefixe}_{slug}_{st.session_state['_ui_n']}"


def carte(cle: str = "") -> Any:
    """Conteneur à contour fin sur fond blanc. À utiliser avec `with ui.carte(): …`."""
    return st.container(key=_cle("carte", cle))


def kpi(conteneur: Any, libelle: str, valeur: str, *, delta: str | None = None, delta_description: str | None = None,
        contexte: str | None = None, aide: str | None = None, delta_inverse: bool = False, synthese: bool = False) -> None:
    """Carte KPI : libellé en petites capitales, grande valeur, tendance +/− facultative, ligne de contexte.

    `delta` est un texte déjà formaté (« +14,1 pts ») dont le premier caractère donne le sens ; `delta_inverse`
    inverse les couleurs quand une hausse est défavorable ; `synthese` aligne la hauteur des cartes d'une rangée. Reste un `st.metric` : accessible, et lisible par les tests.
    """
    with conteneur:
        with st.container(key=_cle("kpisynth" if synthese else "kpi", libelle)):
            # Streamlit reconnaît le sens de la tendance au tiret ASCII, pas à la vraie marque moins « − ».
            delta = delta.replace("−", "-") if delta else None
            couleur: Any = "inverse" if delta_inverse else "normal"
            st.metric(libelle, valeur, delta=delta, delta_color=couleur, help=aide, delta_description=delta_description if delta else None)
            if contexte:
                st.html(f'<div class="kpi-contexte">{html.escape(contexte)}</div>')


def hero(puces: list[tuple[str, str]], kicker: str = "Projet éducatif · analyse historique") -> None:
    """Bandeau de méthode : un mot-clé et une rangée de pastilles reflétant les hypothèses courantes."""
    pastilles = "".join(f'<span class="puce"><b>{html.escape(k)}</b> {html.escape(v)}</span>' for k, v in puces)
    st.html(f'<div class="hero-kicker">{html.escape(kicker)}</div><div class="hero-puces">{pastilles}</div>')


def graphique(fig: Any, alt: str) -> None:
    """Graphique Plotly avec le thème du projet (`viz.TEMPLATE`) : `theme=None` pour que Streamlit ne l'écrase pas."""
    st.plotly_chart(fig, theme=None, width="stretch", alt=alt, config={"displaylogo": False})


def lecture(*paragraphes: str) -> None:
    """Note de lecture sous un graphique ou un tableau (markdown) : trait d'encre à gauche, texte sur fond blanc."""
    with st.container(key=_cle("lecture", "txt")):
        for p in paragraphes:
            st.markdown(p)


def puces_lecture(titre: str, phrases: list[str]) -> None:
    """Section « Ce que montrent les chiffres » sous un tableau : liste de faits calculés."""
    if not phrases:
        return
    with st.container(key=_cle("lecture", titre)):
        st.markdown(f"**{titre}**")
        st.markdown("\n".join(f"- {p}" for p in phrases))


# ---------------------------------------------------------------------------------------------------- tableaux
def _couleur_signe(v: Any) -> str:
    if pd.isna(v) or not isinstance(v, (int, float)):
        return ""
    return f"color: {VERT}; font-weight: 600" if v > 0 else (f"color: {ROUGE}; font-weight: 600" if v < 0 else "")


_PASTILLES = {  # texte de cellule -> style de pastille
    "OK": f"background-color: {FOND_VERT}; color: {VERT}; font-weight: 600",
    "ÉCHEC": f"background-color: {FOND_ROUGE}; color: {ROUGE}; font-weight: 600",
    "non applicable": f"background-color: {FOND_NEUTRE}; color: {GRIS}",
    "● Suffisant": f"background-color: {FOND_VERT}; color: {VERT}; font-weight: 600",
    "○ Fragile": f"background-color: {FOND_ROUGE}; color: {ROUGE}; font-weight: 600",
    "hypothèse saisie": f"background-color: {FOND_NEUTRE}; color: {ENCRE}",
    "a_jour": f"background-color: {FOND_VERT}; color: {VERT}; font-weight: 600",
    "cache": f"background-color: {FOND_NEUTRE}; color: {ENCRE}",
    "aucune": f"background-color: {FOND_ROUGE}; color: {ROUGE}; font-weight: 600",
    "clôturée": f"background-color: {FOND_NEUTRE}; color: {ENCRE}",
    "secours": f"background-color: {FOND_ORANGE}; color: {ORANGE}; font-weight: 600",
    "ouverte": f"background-color: {FOND_ORANGE}; color: {ORANGE}; font-weight: 600",
}


def _pastille(v: Any) -> str:
    return _PASTILLES.get(v, "") if isinstance(v, str) else ""


def tableau(df: pd.DataFrame, *, alt: str, formats: dict | None = None, signe: list[str] | None = None,
            pastilles: list[str] | None = None, colonnes: dict | None = None, hauteur: Any = None, selection: str | None = None) -> Any:
    """Tableau interactif : formats français par colonne (`formats` : colonne -> fonction), gain en vert / perte en rouge
    (`signe`), pastilles de statut (`pastilles`) et configuration native (`colonnes` : barres de progression, etc.).

    Les valeurs restent numériques sous le formatage : le tri se fait sur les nombres, pas sur le texte affiché.
    `selection` : clé du widget ; si elle est fournie, une ligne peut être cliquée et l'événement de sélection est renvoyé
    (`.selection.rows` = positions des lignes dans le tableau d'origine). Sans `selection`, la fonction renvoie None.
    """
    sty = df.style.format(formats or {}, na_rep="n/d")
    cols_signe = [c for c in (signe or []) if c in df.columns]
    if cols_signe:
        sty = sty.map(_couleur_signe, subset=cast(Any, cols_signe))
    cols_pastille = [c for c in (pastilles or []) if c in df.columns]
    if cols_pastille:
        sty = sty.map(_pastille, subset=cast(Any, cols_pastille))
    kw = {"height": hauteur} if hauteur else {}
    if selection:
        return st.dataframe(sty, hide_index=True, width="stretch", alt=alt, column_config=colonnes or {}, on_select="rerun",
                            selection_mode="single-row", key=selection, **kw)
    st.dataframe(sty, hide_index=True, width="stretch", alt=alt, column_config=colonnes or {}, **kw)
    return None
