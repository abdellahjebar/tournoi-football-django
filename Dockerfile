# syntax=docker/dockerfile:1

# Stage 1: interface assets (tokens, contrast check, icons, CSS). A failing contrast pair stops the build.
FROM node:24.23.0-slim AS assets
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts
COPY frontend ./frontend
RUN npm run build

# Stage 2: the application, served by gunicorn and whitenoise as an unprivileged user.
FROM python:3.12.16-slim-trixie AS app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod

WORKDIR /app

COPY requirements.txt ./
RUN pip install --require-hashes -r requirements.txt

COPY . .
COPY --from=assets /app/static/dist ./static/dist

# collectstatic needs settings to load, not a real secret or database.
RUN DJANGO_SECRET_KEY=collectstatic-only DATABASE_URL=sqlite:///:memory: \
    python manage.py collectstatic --noinput \
 && useradd --system --no-create-home --uid 10001 app \
 && install --directory --owner=app --mode=700 /var/lib/tournoi

USER app
EXPOSE 8000

# No control socket: nothing uses it, and the app user has no home directory to hold it.
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--access-logfile", "-", "--no-control-socket"]
