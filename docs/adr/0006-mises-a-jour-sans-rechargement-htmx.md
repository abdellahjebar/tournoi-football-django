# ADR 0006 : Mises à jour sans rechargement avec htmx

- **Statut** : acceptée
- **Date** : 8 décembre 2026

## Contexte

L'application est rendue par le serveur : chaque action recharge la page entière (recherche, filtre, pagination, changement d'équipe). Les pages Matchs et Classement vont ajouter la saisie des scores et la mise à jour du classement, et la recherche Elasticsearch prévue doit répondre pendant la frappe. Une SPA obligerait à dupliquer l'interface et la validation côté client ; du JavaScript maison pour chaque échange serait plus de code à tester et à maintenir.

## Décision

- On utilise **htmx** : des attributs HTML demandent un fragment au serveur et l'insèrent dans la page.
- Les **mêmes vues Django** renvoient la page entière, ou seulement un fragment quand la requête vient de htmx (`django-htmx`, `request.htmx`). Les fragments sont des gabarits partiels inclus par la page entière.
- **Amélioration progressive** : chaque lien et chaque formulaire fonctionne sans JavaScript ; htmx ne fait qu'éviter le rechargement.
- Les URL restent à jour (`hx-push-url`) : le bouton Retour et les favoris fonctionnent.
- Les messages Django sont transmis comme notifications (en-tête `HX-Trigger`). Après chaque remplacement, le focus et l'annonce aux lecteurs d'écran sont gérés.
- htmx est servi depuis `static/dist`, comme Bootstrap, sans CDN.
- Pas de `hx-boost` global : htmx n'est utilisé que là où il apporte quelque chose.

## Conséquences

- Moins d'attente et de clignotement sur les actions fréquentes, sans framework JavaScript ni étape de compilation.
- Une seule source de vérité pour le rendu et la validation : les tests Django couvrent aussi les fragments.
- Les composants JavaScript (notifications, listes de choix) doivent s'initialiser aussi sur le contenu inséré.
- Une dépendance de plus à suivre (Dependabot).
