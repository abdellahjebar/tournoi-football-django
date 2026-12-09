# ADR 0007 : Recherche avec Elasticsearch, index facultatif synchronisé après validation

- **Statut** : acceptée
- **Date** : 9 décembre 2026

## Contexte

Le bonus de l'énoncé demande une recherche d'équipes et de joueurs par nom et par poste avec Elasticsearch, et une API DRF qui en renvoie les résultats. La base PostgreSQL reste la source des données : l'index n'en est qu'une copie, optimisée pour la recherche.

Le processeur fourni par django-elasticsearch-dsl indexe dans `post_save`, immédiatement et sans gestion d'erreur. Si Elasticsearch est arrêté, un enregistrement échoue (erreur 500, voire annulation de la transaction). Si une transaction est annulée, l'index peut contenir une donnée qui n'existe pas. Enfin, les modifications en masse (`bulk_create`, `update()`, passage des joueurs à « sans équipe » quand leur équipe est supprimée) ne déclenchent aucun signal.

Les tips du test citent Elasticsearch 8.11, elasticsearch-dsl 8.11 et django-elasticsearch-dsl 8.0 (2023). django-elasticsearch-dsl 9.0 accepte Django 4.2, et elasticsearch-dsl fait désormais partie du client officiel.

## Décision

- **Versions** : serveur Elasticsearch 9.6, client `elasticsearch` 9.3, django-elasticsearch-dsl 9.0. Le client et le serveur ont la même version majeure, et un client fonctionne avec les versions mineures suivantes du serveur. Le client s'arrête à 9.3 : à partir de 9.4, django-elasticsearch-dsl 9.0 indexe des documents vides.
- **Facultatif** : sans `ELASTICSEARCH_URL`, la recherche Elasticsearch est désactivée et l'application fonctionne normalement.
- **Synchronisation après validation** : un processeur propre au projet indexe après la validation de la transaction (`transaction.on_commit`). Une erreur d'Elasticsearch est journalisée et ne bloque jamais un enregistrement. Le renommage ou la suppression d'une équipe réindexe ses joueurs.
- **Rattrapage** : `search_index --rebuild` reconstruit l'index depuis la base. Docker Compose le lance après les migrations.
- **Index** : nom des équipes et des joueurs en `search_as_you_type`, sans accents (`asciifolding`) ; poste du joueur (code et libellé) ; nom de son équipe.
- **Elasticsearch indisponible** : la page Recherche se replie sur une recherche en base et l'indique ; l'API de recherche répond 503, car elle annonce des résultats Elasticsearch.
- **Surlignage** : le texte renvoyé par Elasticsearch est échappé avant d'insérer les marques de surlignage.
- Les pages Équipes et Joueurs gardent leur filtre en base : ce sont des filtres de liste, pas la recherche avancée.

## Conséquences

- Un enregistrement ne dépend jamais de la disponibilité d'Elasticsearch, et l'index ne contient que des données validées.
- L'index peut être en retard sur la base si Elasticsearch était arrêté au moment d'une modification. La reconstruction le remet à jour.
- Un service de plus à lancer (Docker Compose, CI), avec environ 512 Mo de mémoire.
- L'image Docker d'Elasticsearch est sous Elastic License 2.0 ; le dépôt ne fait que la référencer.
