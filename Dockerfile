# Image d'exécution de l'application (sans la suite de tests ni les outils de développement).
# Construction : docker build -t projet9-retour-moyenne .
# Lancement    : docker run --rm -p 8501:8501 -v projet9-donnees:/app/data projet9-retour-moyenne
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Versions exactes testées (requirements.lock), installées avant le code pour profiter du cache des couches.
COPY requirements.lock .
RUN pip install -r requirements.lock

COPY .streamlit ./.streamlit
COPY static ./static
COPY meanrev ./meanrev
COPY app.py REVISION.md Sources.md LICENSE ./

# Les données Yahoo (cache et journal) vivent dans /app/data : un volume les garde d'un lancement à l'autre.
# Utilisateur sans privilèges ; le dossier de données lui appartient.
RUN useradd --create-home --uid 1000 appli && mkdir -p /app/data && chown -R appli:appli /app/data
USER appli
VOLUME ["/app/data"]

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=3).status == 200 else 1)"

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]
