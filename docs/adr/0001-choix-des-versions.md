# ADR 0001 : Choix des versions

- **Statut** : acceptée
- **Date** : 8 décembre 2026

## Contexte

L'énoncé impose Python 3.9 ou plus, Django 4 et Django REST Framework. Les notes d'installation fournies avec le test suggèrent Django 4.2.6, DRF 3.14.0, Python 3.10 et PostgreSQL 14.

En vérifiant les matrices de compatibilité officielles (classifiers PyPI), on constate :

| Paquet | Version suggérée | Constat |
|---|---|---|
| Django | 4.2.6 | La branche 4.2 est la seule LTS de Django 4. Sa dernière version, **4.2.30**, contient des correctifs de sécurité absents de la 4.2.6. Django 4.2 supporte Python 3.8 à **3.12**. |
| DRF | 3.14.0 | Déclare Django 3.0 à **4.1**, pas 4.2. La 3.15 ajoute Django 4.2, et la **3.16.1** est la dernière version compatible avec la 4.2 (la 3.17 et les suivantes exigent Django 5.2). |
| django-filter | non précisé | La dernière version exige Django 5.2 ; la **25.1** est la dernière compatible avec la 4.2. |

## Décision

- **Python 3.12** : la plus récente que Django 4.2 supporte.
- **Django 4.2.30** : on respecte « Django 4 » de l'énoncé avec le dernier correctif de sécurité.
- **DRF 3.16.1** : la seule version à la fois officiellement compatible avec Django 4.2 et maintenue.
- **PostgreSQL 17** : version maintenue. La base s'appelle `tech_test` et l'utilisateur `candidat`, comme dans les notes d'installation.
- Les dépendances directes sont déclarées avec des plages bornées dans `requirements/*.in`, puis compilées par **uv** en `requirements.txt` et `requirements-dev.txt`, avec versions exactes et empreintes (`--generate-hashes`). L'installation reste un simple `pip install -r requirements.txt`, comme le suggèrent les notes.

## Conséquences

- L'installation est reproductible et vérifiée par empreintes : un paquet altéré sur PyPI est refusé.
- Le support de la branche Django 4.2 a pris fin en avril 2026. Hors du cadre de ce test, la suite naturelle serait de passer à **Django 5.2 LTS** (supportée jusqu'en avril 2028), avec DRF 3.17 ou plus et django-filter 26.
- Mettre à jour une dépendance revient à modifier son fichier `.in`, puis à recompiler.
- **Failles connues.** Les versions imposées par l'énoncé ne reçoivent plus de correctifs : les failles publiées depuis avril 2026 ne sont corrigées qu'à partir de Django 5.2 et DRF 3.17. Celles qui touchent des fonctions absentes du projet (GeoDjango, middleware de cache, jetons DRF, AdminRenderer) sont écartées dans Dependabot. Trois failles de DRF concernent l'API : un en-tête Accept trop coûteux à analyser, un encodage de corps choisi par l'appelant, et un contournement de la limite de taille du corps. Elles sont acceptées dans le cadre de ce test, sans exposition publique, et disparaissent avec le passage à Django 5.2 LTS décrit plus haut.
