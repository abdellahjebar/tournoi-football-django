# Tournoi Football Django

[![CI](https://github.com/abdellahjebar/tournoi-football-django/actions/workflows/ci.yml/badge.svg)](https://github.com/abdellahjebar/tournoi-football-django/actions/workflows/ci.yml)
[![CodeQL](https://github.com/abdellahjebar/tournoi-football-django/actions/workflows/codeql.yml/badge.svg)](https://github.com/abdellahjebar/tournoi-football-django/actions/workflows/codeql.yml)
[![Version](https://img.shields.io/github/v/release/abdellahjebar/tournoi-football-django?label=version)](https://github.com/abdellahjebar/tournoi-football-django/releases)

Application web de gestion d'un tournoi de football : équipes, joueurs, matchs et classement. Elle propose une interface Bootstrap et une API REST, une recherche Elasticsearch et un tournoi de démonstration prêt à charger.

Les changements de chaque version sont dans le [CHANGELOG](CHANGELOG.md).

## Stack

- Python 3.12, Django 4.2 (LTS), Django REST Framework
- PostgreSQL 17
- Bootstrap 5.3 au style HeroUI, accent bleu Scanlitt, mode clair, contrastes WCAG AA vérifiés à la compilation (Sass, Node 20 ou plus)
- htmx : recherche, filtres, pagination et changement d'équipe sans recharger la page, tout en restant utilisable sans JavaScript
- Elasticsearch 9 pour la recherche d'équipes et de joueurs, facultatif : sans lui, l'application fonctionne normalement
- Docker et Docker Compose

Les choix de versions sont justifiés dans [l'ADR 0001](docs/adr/0001-choix-des-versions.md), l'organisation de l'interface dans [l'ADR 0002](docs/adr/0002-style-heroui-accent-scanlitt-accessibilite.md), l'emplacement des règles métier dans [l'ADR 0003](docs/adr/0003-regles-metier-dans-les-modeles.md), le calcul du classement dans [l'ADR 0004](docs/adr/0004-classement-calcule-a-la-lecture.md), le choix du mode clair seul dans [l'ADR 0005](docs/adr/0005-mode-clair-uniquement.md), les mises à jour sans rechargement dans [l'ADR 0006](docs/adr/0006-mises-a-jour-sans-rechargement-htmx.md), la recherche avec Elasticsearch dans [l'ADR 0007](docs/adr/0007-recherche-elasticsearch-index-facultatif.md), le capitaine et les buteurs dans [l'ADR 0008](docs/adr/0008-capitaine-et-buteurs.md).

## Lancer le projet avec Docker

Prérequis : Docker et Docker Compose.

```bash
cp .env.example .env               # puis renseigner DJANGO_SECRET_KEY
docker compose up --build
```

Le fichier Compose s'appelle `compose.yaml`, le nom recommandé par la spécification Compose ; il tient lieu du `docker-compose.yml` de l'énoncé, et `docker compose` le trouve sans option.

L'application répond sur http://localhost:8000/. Compose démarre PostgreSQL 17 et Elasticsearch 9, applique les migrations, reconstruit l'index de recherche, puis lance l'application avec les réglages de production (gunicorn, whitenoise, utilisateur non privilégié). Les données sont conservées dans des volumes : `docker compose down -v` les efface. Elasticsearch demande environ 1 Go de mémoire en plus.

Pour développer dans les conteneurs (code monté, rechargement automatique, page catalogue) :

```bash
docker compose -f compose.yaml -f compose.dev.yaml up --build
```

Sous Windows, les modifications d'un dossier monté ne sont pas signalées au conteneur : Django se recharge quand même, mais pour recompiler le CSS à chaque modification, on lance `npm run watch` sur la machine hôte.

## Lancer le projet sans Docker

Prérequis : Python 3.12, Node 20 ou plus et une base PostgreSQL.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt

npm ci                             # outils du front, versions verrouillées
npm run build                      # tokens, contrôle des contrastes, icônes, CSS dans static/dist
                                   # (npm run watch pendant le développement)

cp .env.example .env               # puis renseigner DJANGO_SECRET_KEY et DATABASE_URL
python manage.py migrate
python manage.py runserver
```

Pour la recherche avec Elasticsearch (facultatif), on lance un serveur 9.x, on renseigne `ELASTICSEARCH_URL` dans `.env`, puis on construit l'index :

```bash
docker run -d --name elasticsearch -p 9200:9200 -e discovery.type=single-node   -e xpack.security.enabled=false -e ES_JAVA_OPTS="-Xms512m -Xmx512m"   docker.elastic.co/elasticsearch/elasticsearch:9.6.0
python manage.py search_index --rebuild    # à relancer si l'index a pris du retard sur la base
```

### Données de démonstration

Pour voir l'application remplie, une commande crée un tournoi complet. Il compte six équipes de la Côte d'Azur avec leurs joueurs et leur capitaine, et trois joueurs sans équipe. Le calendrier compte une journée par semaine à partir du 6 mars 2027 ; les trois premières journées sont jouées, avec leurs buteurs. Les noms des équipes et des joueurs sont inventés. Le tirage est fixe, donc on obtient toujours le même tournoi.

```bash
python manage.py demo                      # refusé si la base contient déjà des équipes ou des joueurs
python manage.py demo --reset              # efface d'abord les équipes, joueurs, matchs et buts
docker compose exec web python manage.py demo    # avec Docker
```

Les équipes et les joueurs sont indexés au fil de la création si Elasticsearch répond ; sinon, `search_index --rebuild` rattrape l'index.

| Adresse | Contenu |
|---|---|
| http://localhost:8000/ | Accueil : chiffres clés, avancement des matchs, podium et cinq derniers résultats |
| http://localhost:8000/equipes/ | Équipes : liste avec leur effectif, recherche par nom et création |
| http://localhost:8000/equipes/{id}/ | Une équipe : rang, points, bilan et buts, effectif et choix du capitaine, matchs avec leur résultat, modification ; suppression après confirmation (refusée si l'équipe a des matchs) |
| http://localhost:8000/joueurs/ | Joueurs : liste, recherche par nom, filtre par poste, création et affectation à une équipe ; menu « ⋯ » de chaque ligne pour modifier ou supprimer le joueur, après confirmation (refusée si le joueur a marqué) |
| http://localhost:8000/matchs/ | Matchs : liste par état (à jouer, joués) et par équipe, saisie du score sur la ligne, création, génération du calendrier ; menu « ⋯ » de chaque ligne pour ouvrir le match ou le supprimer après confirmation |
| http://localhost:8000/matchs/{id}/ | Un match : ses buteurs (ajout parmi les joueurs des deux équipes, avec la minute, et retrait), modification des équipes, de la date et du score, suppression après confirmation |
| http://localhost:8000/classement/ | Classement : rang, matchs joués, victoires, nuls, défaites, buts marqués et reçus, différence et points ; les dix meilleurs buteurs, à égalité de buts au même rang |
| http://localhost:8000/recherche/ | Recherche d'équipes et de joueurs pendant la frappe (Elasticsearch), filtre par poste ; recherche simplifiée en base si Elasticsearch est indisponible. Le raccourci « / » y mène depuis toute page |
| http://localhost:8000/api/docs/ | Documentation de l'API (Swagger) |
| http://localhost:8000/api/equipes/ | Équipes : liste paginée, création, consultation, modification (dont le capitaine), suppression ; `?ville=`, `?search=`, `?ordering=` (dont `nb_joueurs`) |
| http://localhost:8000/api/equipes/{id}/joueurs/ | Joueurs d'une équipe |
| http://localhost:8000/api/equipes/classement/ | Classement : points (3, 1, 0), victoires, nuls, défaites, buts marqués et reçus ; tri par points puis buts marqués |
| http://localhost:8000/api/joueurs/ | Joueurs : mêmes opérations ; `?equipe=`, `?poste=`, `?sans_equipe=true`, `?search=`, `?ordering=` ; suppression refusée (409) si le joueur a marqué |
| http://localhost:8000/api/joueurs/buteurs/ | Classement des buteurs : nombre de buts, du plus grand au plus petit |
| http://localhost:8000/api/matchs/ | Matchs : mêmes opérations ; `?equipe=` (domicile ou extérieur), `?joue=true\|false`, `?search=`, `?ordering=date` |
| http://localhost:8000/api/buts/ | Buts : ajout, liste, consultation, suppression ; `?match=`, `?joueur=`, `?equipe=`. Chaque match liste aussi ses buteurs |
| http://localhost:8000/api/matchs/generer/ | `POST` : ajoute les matchs manquants pour que chaque équipe rencontre chaque autre une fois |
| http://localhost:8000/api/recherche/equipes/?q= | Recherche d'équipes avec Elasticsearch : nom ou ville, début de mot, sans accents, une faute de frappe tolérée ; 503 si Elasticsearch est indisponible |
| http://localhost:8000/api/recherche/joueurs/?q=&poste= | Recherche de joueurs : nom, poste ou nom de l'équipe, et filtre sur un poste |
| http://localhost:8000/api/schema/ | Schéma OpenAPI |
| http://localhost:8000/health/ | État de l'application, de la base de données et d'Elasticsearch |
| http://localhost:8000/admin/ | Administration Django |
| http://localhost:8000/catalogue/ | Catalogue des composants (développement uniquement) |

## Tests et qualité

```bash
DJANGO_SETTINGS_MODULE=config.settings.test coverage run manage.py test
coverage report                    # échoue sous 90 % de couverture
```

Les tests de la recherche utilisent un vrai Elasticsearch, dans des index préfixés `test-tournoi` : ils sont ignorés quand `ELASTICSEARCH_URL` n'est pas défini.

```bash

ruff check . && ruff format --check .
pre-commit install                 # contrôles automatiques à chaque commit
```

## Interprétation de l'énoncé

Les points que l'énoncé laisse ouverts, et le choix retenu :

| Point | Choix | Raison |
|---|---|---|
| Nom d'équipe | Unique sans tenir compte des majuscules | « AS Nice » et « as nice » désignent la même équipe |
| Joueur sans équipe | Autorisé | L'énoncé crée les joueurs (étape 2) avant de les affecter (étape 3) |
| Suppression d'une équipe | Ses joueurs deviennent sans équipe ; refusée si l'équipe a des matchs (409 dans l'API) | Aucune donnée, ni aucun résultat, n'est perdu par accident |
| Limite de 11 joueurs | Vérifiée dans le modèle `Equipe`, puis de nouveau sous verrou à l'enregistrement | Deux ajouts simultanés ne peuvent pas créer un 12e joueur |
| « Chaque équipe affronte les autres de façon unique » | Une seule rencontre par paire d'équipes, quelle que soit l'équipe à domicile : si A–B existe, B–A est refusé | Un tournoi en aller simple ; la base de données le garantit |
| Match à jouer | Un match peut être créé sans score, puis le score saisi plus tard ; vider le score remet le match à jouer | Le calendrier se prépare avant les résultats (bouton « Générer le calendrier », `/api/matchs/generer/`) |
| « Stockez et affichez les statistiques » | Les scores sont enregistrés ; buts marqués, buts reçus et points en sont calculés à la lecture | Le classement ne peut pas diverger des scores ([ADR 0004](docs/adr/0004-classement-calcule-a-la-lecture.md)) |
| Égalité de points et de buts marqués | Les équipes partagent leur rang et sont listées par nom | L'énoncé ne prévoit pas d'autre critère |
| Relations OneToOne et ManyToMany (notions attendues) | Le capitaine d'une équipe (OneToOne vers un joueur de l'équipe) ; les buteurs d'un match (ManyToMany vers les joueurs, par le modèle `But` qui garde la minute et l'équipe) | Deux besoins du tournoi : un capitaine par équipe, et des buts attribués à leurs auteurs |
| Capitaine qui change d'équipe | Il perd le brassard ; supprimé, le champ est vidé | Le capitaine joue toujours dans son équipe |
| Buteurs et score | Un match joué ne peut pas avoir plus de buteurs que de buts, ni un score inférieur aux buteurs saisis ; un but reste à l'équipe pour laquelle il a été marqué, même si le joueur part | Les buteurs ne contredisent jamais le score ; un but faux se supprime puis se saisit de nouveau |

## Organisation

```
config/          réglages (base, dev, test, prod), routes, WSGI/ASGI
apps/core/       accueil, santé, format d'erreur commun de l'API, validation des serializers par le modèle
apps/tournoi/    domaine du tournoi : équipes, joueurs, matchs et classement (modèles, API, pages, administration)
apps/recherche/  recherche avec Elasticsearch : documents indexés, synchronisation après validation, service, page et API
frontend/        tokens de couleur (DTCG), paires de contraste, icônes, thème et composants (SCSS), JavaScript des notifications, scripts de compilation
templates/       gabarits HTML ; templates/components/ pour les composants
requirements/    dépendances déclarées (.in), compilées dans requirements*.txt
docs/adr/        décisions d'architecture
Dockerfile       image de l'application ; compose.yaml (production locale), compose.dev.yaml (développement)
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

## Crédits

- [Bootstrap](https://getbootstrap.com/) : licence MIT
- [HeroUI](https://heroui.com/) : valeurs de couleur et de style, licence MIT
- [hexui](https://hexui.sh/) : mise en page du pied de page (bloc footer-2), licence MIT, © 2026 Rion
- [Lucide](https://lucide.dev/) : icônes, licence ISC
- [htmx](https://htmx.org/) : licence 0BSD
- [Elasticsearch](https://www.elastic.co/elasticsearch) : image Docker sous Elastic License 2.0, seulement référencée par Compose et la CI
