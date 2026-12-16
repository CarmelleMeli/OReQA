FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir -U pip setuptools \
 && pip install --no-cache-dir python-dotenv \
 && pip install --no-cache-dir \
      https://github.com/OSU-NLP-Group/HippoRAG/archive/refs/heads/main.zip

# Vérifie dès le build que l'import fonctionne (échoue vite si problème)
RUN python -c "from hipporag import HippoRAG; print('hipporag OK')"
# Corpus et index montés en volumes (voir la commande docker run fournie) :
#   /app/data     -> données (data/wiki_pages/*.txt)
#   /app/outputs  -> index sauvegardé
ENTRYPOINT ["python"]
