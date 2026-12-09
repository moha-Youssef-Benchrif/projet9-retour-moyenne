"""Garde-fous d'accessibilité : contrastes de la palette, focus visible, textes alternatifs, caractères de contrôle."""
import re
from pathlib import Path

import pytest

from meanrev import ui, viz

RACINE = Path(__file__).resolve().parent.parent


def _lum(h: str) -> float:
    r, g, b = (int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("texte, fond", [
    (ui.ENCRE, ui.FOND), (ui.GRIS, ui.FOND), (ui.GRIS, ui.CARTE),
    (ui.VERT, ui.FOND_VERT), (ui.ROUGE, ui.FOND_ROUGE), (ui.ORANGE, ui.FOND_ORANGE),
    (ui.ENCRE, ui.FOND_NEUTRE), (ui.GRIS, ui.FOND_NEUTRE), (viz.ARDOISE, ui.FOND),
])
def test_texte_au_moins_4_5_pour_1(texte, fond):
    assert contraste(texte, fond) >= 4.5


@pytest.mark.parametrize("couleur", [viz.CLAIR, viz.ARDOISE, viz.VERT, viz.ROUGE, ui.BORDURE_CHAMP])
def test_graphiques_et_contours_de_champ_au_moins_3_pour_1(couleur):
    assert contraste(couleur, ui.FOND) >= 3.0 and contraste(couleur, ui.CARTE) >= 3.0


def test_le_css_ne_supprime_jamais_l_anneau_de_focus():
    assert not re.search(r"outline\s*:\s*(none|0)", ui.CSS)


def test_la_langue_de_la_page_est_declaree():
    source = (RACINE / "meanrev" / "ui.py").read_text(encoding="utf-8")
    assert "documentElement.lang" in source and "unsafe_allow_javascript=True" in source


def test_chaque_graphique_et_tableau_a_un_texte_alternatif():
    for chemin in (RACINE / "app.py", RACINE / "meanrev" / "ui.py"):
        source = chemin.read_text(encoding="utf-8")
        for m in re.finditer(r"ui\.(graphique|tableau)\(", source):
            appel = source[m.start(): m.start() + 600].split("\n\n")[0]
            assert "alt=" in appel, f"{chemin.name} : appel sans alt près de « {appel[:60]} »"


def test_aucun_caractere_de_controle_dans_les_sources():
    interdits = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")      # tabulation et fins de ligne exclues
    for chemin in list((RACINE / "meanrev").glob("*.py")) + [RACINE / "app.py"]:
        assert not interdits.search(chemin.read_text(encoding="utf-8")), chemin.name
