# ADR 0003 : Les règles métier vivent dans les modèles

- **Statut** : acceptée
- **Date** : 8 décembre 2026

## Contexte

Les mêmes données arrivent par deux chemins : les formulaires Django de l'interface et l'API REST. L'énoncé place explicitement certaines règles dans le modèle, comme la limite de 11 joueurs « avec une validation dans le modèle Equipe ». Si chaque chemin vérifie les règles à sa façon, elles finissent par diverger, et une donnée refusée par le formulaire peut être acceptée par l'API.

## Décision

- Une règle métier s'écrit **une seule fois, dans le modèle** :
  - dans `clean()` si elle porte sur plusieurs champs ou sur d'autres objets ;
  - sous forme de **contrainte en base** (`UniqueConstraint`, `CheckConstraint`) quand la base peut la garantir.
- Les **formulaires** l'appliquent déjà, puisque `ModelForm` appelle `full_clean()`.
- L'**API** l'applique grâce à `ModelCleanSerializerMixin`. Après les contrôles propres au serializer, celui-ci appelle `full_clean()` sur le modèle et renvoie ses erreurs, champ par champ, au format commun de l'API.
- La contrainte en base reste le **dernier rempart** contre les accès concurrents. Une règle qui dépend d'un comptage, comme la limite de 11 joueurs, est en plus protégée par un verrou sur la ligne concernée (`select_for_update`).

## Raisons

- **Une seule vérité** : formulaire, API et administration acceptent et refusent exactement les mêmes données.
- **Des erreurs cohérentes** : le même message, sur le même champ, quel que soit le chemin.
- **La conformité à l'énoncé** : la validation se trouve bien dans le modèle.
- **L'intégrité** : la base refuse ce que le code aurait laissé passer.

## Conséquences

- Le serializer construit une instance du modèle pour la valider. Les relations plusieurs-à-plusieurs, qui ne s'affectent pas avant l'enregistrement, devront être validées à part si le projet en utilise un jour.
- Une règle ajoutée dans `clean()` est couverte par un test du modèle, puis par un test de l'API qui vérifie que l'erreur arrive sur le bon champ.
- Les règles purement techniques de l'API (format, pagination, droits) restent dans le serializer et les vues.
