"""Aides communes aux tests d'interface : ouvrir une page précise par lien direct, comme le ferait un utilisateur."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from meanrev import navigation

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def appli(page=None, termine=False, timeout=90, **query):
    """AppTest prêt à être lancé. `page` ouvre cette page par lien direct (?nav_groupe=…&nav_page=…).

    `termine=True` masque l'introduction guidée ; `query` ajoute ou remplace des paramètres d'URL bruts.
    """
    at = AppTest.from_file(APP, default_timeout=timeout)
    if termine:
        at.session_state["onb_termine"] = True
    if page is not None:
        at.query_params["nav_groupe"] = navigation.groupe_de(page)
        at.query_params["nav_page"] = page
    for k, v in query.items():
        at.query_params[k] = v
    return at


def etat_nav(at):
    return at.session_state["nav_groupe"], at.session_state["nav_page"]


def cles(elements):
    return [e.key for e in elements]
