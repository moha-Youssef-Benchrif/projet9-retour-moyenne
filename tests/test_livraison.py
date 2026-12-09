"""Cohérence de la livraison : version, journal, dépendances épinglées, CI, Docker. Un oubli ici casserait l'installation ailleurs."""
import re
import tomllib
from pathlib import Path

import meanrev

RACINE = Path(__file__).resolve().parent.parent


def lire(nom: str) -> str:
    return (RACINE / nom).read_text(encoding="utf-8")


def noms_paquets(texte: str) -> set[str]:
    """Noms normalisés des paquets d'un fichier de dépendances (commentaires et options ignorés)."""
    noms = set()
    for ligne in texte.splitlines():
        ligne = ligne.split("#")[0].strip()
        if ligne and not ligne.startswith("-"):
            noms.add(re.split(r"[<>=!~\[ ]", ligne, maxsplit=1)[0].lower().replace("_", "-"))
    return noms


def test_la_version_est_la_meme_partout():
    pyproject = tomllib.loads(lire("pyproject.toml"))
    assert meanrev.__version__ == pyproject["project"]["version"]
    assert re.search(rf"^## \[{re.escape(meanrev.__version__)}\]", lire("CHANGELOG.md"), re.M)


def test_le_journal_ne_promet_rien_sans_limites():
    assert "### Limites connues" in lire("CHANGELOG.md")


def test_le_verrou_ne_contient_que_des_versions_exactes():
    lignes = [x.strip() for x in lire("requirements.lock").splitlines() if x.strip() and not x.startswith("#")]
    assert lignes and all(re.fullmatch(r"[A-Za-z0-9_.\-]+==[A-Za-z0-9_.!+]+", x) for x in lignes), [x for x in lignes if "==" not in x]


def test_le_verrou_couvre_les_dependances_d_execution():
    verrou = noms_paquets(lire("requirements.lock"))
    for paquet in noms_paquets(lire("requirements.txt")):
        assert paquet in verrou, f"{paquet} absent de requirements.lock"


def test_les_dependances_d_execution_n_embarquent_pas_les_outils_de_test():
    runtime = noms_paquets(lire("requirements.txt"))
    assert not runtime & {"pytest", "hypothesis", "ruff", "mypy", "pre-commit", "pytest-cov", "ipykernel"}
    assert {"pytest", "hypothesis", "ruff", "mypy", "pytest-cov"} <= noms_paquets(lire("requirements-dev.txt"))


def test_la_ci_lance_les_memes_controles_que_le_developpement():
    ci = lire(".github/workflows/ci.yml")
    for commande in ("ruff check .", "mypy", "pytest --cov"):
        assert commande in ci
    assert "requirements.lock" in ci
    assert "--cov-fail-under" in ci or "fail_under" in lire("pyproject.toml")


def test_le_dockerfile_copie_des_fichiers_qui_existent_et_pas_les_donnees():
    docker = lire("Dockerfile")
    copies = re.findall(r"^COPY (.+) \./?\S*$", docker, re.M)
    sources = [s for ligne in copies for s in ligne.split()]
    assert sources, "aucun COPY trouvé"
    for s in sources:
        assert (RACINE / s).exists(), f"COPY {s} : fichier absent du dépôt"
    assert "data/cache" in lire(".dockerignore")                          # les données Yahoo n'entrent jamais dans l'image
    assert "USER appli" in docker and "HEALTHCHECK" in docker


def test_le_cache_de_donnees_est_ignore_par_git_et_docker():
    gitignore = lire(".gitignore")
    assert "data/cache/" in gitignore and "data/trace.csv" in gitignore and ".hypothesis/" in gitignore


def test_la_version_s_affiche_dans_l_aide(cache_synthetique):
    from aides_nav import appli
    at = appli("Aide et sources", termine=True).run()
    assert not at.exception
    assert any(f"Version {meanrev.__version__}" in c.value for c in at.caption)


def test_les_fichiers_yaml_de_la_livraison_sont_valides():
    """Une erreur de syntaxe (par exemple « : » dans un nom d'étape non guillemeté) ferait échouer la CI en 0 seconde, sans message utile."""
    import yaml
    ci = yaml.safe_load(lire(".github/workflows/ci.yml"))
    etapes = ci["jobs"]["qualite-et-tests"]["steps"]
    assert any("pytest" in e.get("run", "") for e in etapes) and any("mypy" in e.get("run", "") for e in etapes)
    assert "push" in ci[True] and "pull_request" in ci[True]               # « on » est lu comme le booléen True par YAML 1.1
    assert yaml.safe_load(lire(".pre-commit-config.yaml"))["repos"]
