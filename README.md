# Tournoi Football Django

Application web de gestion d'un tournoi de football : équipes, joueurs, matchs et classement. Elle propose une interface Bootstrap et une API REST.

> Projet en cours de construction. Ce README est complété à chaque jalon.

## Stack

- Python 3.12, Django 4.2 (LTS), Django REST Framework
- PostgreSQL 17
- Bootstrap 5.3 aux couleurs de Scanlitt, avec des composants dérivés (Sass, Node 20 ou plus)
- Elasticsearch pour la recherche avancée
- Docker et Docker Compose

Les choix de versions sont justifiés dans [l'ADR 0001](docs/adr/0001-choix-des-versions.md), l'organisation de l'interface dans [l'ADR 0002](docs/adr/0002-bootstrap-couleurs-scanlitt-et-composants-derives.md).

## Lancer le projet en local

Prérequis : Python 3.12, Node 20 ou plus et une base PostgreSQL. Le lancement complet avec Docker arrive dans un prochain jalon.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt

npm ci                             # Bootstrap et Sass, versions verrouillées
npm run build                      # compile le CSS dans static/dist (npm run watch pendant le développement)

cp .env.example .env               # puis renseigner DJANGO_SECRET_KEY et DATABASE_URL
python manage.py migrate
python manage.py runserver
```

| Adresse | Contenu |
|---|---|
| http://localhost:8000/ | Accueil |
| http://localhost:8000/api/docs/ | Documentation de l'API (Swagger) |
| http://localhost:8000/api/schema/ | Schéma OpenAPI |
| http://localhost:8000/health/ | État de l'application et de la base de données |
| http://localhost:8000/admin/ | Administration Django |
| http://localhost:8000/catalogue/ | Catalogue des composants (développement uniquement) |

## Tests et qualité

```bash
DJANGO_SETTINGS_MODULE=config.settings.test coverage run manage.py test
coverage report                    # échoue sous 90 % de couverture

ruff check . && ruff format --check .
pre-commit install                 # contrôles automatiques à chaque commit
```

## Organisation

```
config/          réglages (base, dev, test, prod), routes, WSGI/ASGI
apps/core/       accueil, santé, format d'erreur commun de l'API
frontend/        thème Bootstrap (SCSS), composants dérivés, scripts de compilation
templates/       gabarits HTML ; templates/components/ pour les composants
requirements/    dépendances déclarées (.in), compilées dans requirements*.txt
docs/adr/        décisions d'architecture
```

### Format des erreurs de l'API

Toutes les erreurs ont la même forme :

```json
{"error": {"status": 400, "code": "invalid", "message": "Les données envoyées ne sont pas valides.", "details": {"nom": ["Ce champ est obligatoire."]}}}
```

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md). Pour signaler une faille de sécurité, voir [SECURITY.md](SECURITY.md).

## Licence

[MIT](LICENSE)
