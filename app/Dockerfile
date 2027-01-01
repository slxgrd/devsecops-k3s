# Etape 1 : installation des dependances dans un environnement virtuel
FROM python:3.13-alpine AS build
WORKDIR /app
COPY requirements.txt ./
RUN python -m venv --without-pip /venv \
 && pip install --no-cache-dir --target /venv/lib/python3.13/site-packages -r requirements.txt

# Etape 2 : image d'execution, sans pip, en utilisateur non-root
FROM python:3.13-alpine
RUN apk upgrade --no-cache \
 && pip uninstall -y pip \
 && rm -rf /usr/local/lib/python3.13/ensurepip \
 && adduser -D -H -u 10001 appuser
WORKDIR /app
COPY --from=build /venv /venv
COPY app.py ./
COPY templates ./templates
COPY static ./static
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD ["/venv/bin/python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/health', timeout=2)"]
CMD ["/venv/bin/python", "-m", "gunicorn", "--bind=0.0.0.0:8080", "--workers=2", "--worker-tmp-dir=/dev/shm", "--access-logfile=-", "app:app"]
