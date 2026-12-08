# ADR 0004 : Les statistiques du classement sont calculées à la lecture

- **Statut** : acceptée
- **Date** : 8 décembre 2026

## Contexte

L'énoncé demande d'attribuer des points (3 pour une victoire, 1 pour un match nul, 0 pour une défaite) et d'afficher les buts marqués, les buts reçus et les points de chaque équipe. Les scores peuvent être saisis, corrigés ou supprimés après coup.

## Décision

- Seuls les **scores des matchs** sont enregistrés.
- Les statistiques et les points sont **calculés par la base de données au moment de la lecture**, en une seule requête : `Equipe.objects.classement()`.
- Le **barème est défini une seule fois**, sur le modèle `Match` (`POINTS_VICTOIRE`, `POINTS_NUL`, `POINTS_DEFAITE`).
- L'API et les pages utilisent ce même calcul : la vue et le serializer ne font que l'exposer.

## Conséquences

- Le classement suit toujours les scores, sans compteur à tenir à jour ni risque d'écart.
- Le coût d'une requête d'agrégation reste négligeable à l'échelle d'un tournoi.
- Si le volume l'exigeait, une vue matérialisée pourrait remplacer ce calcul sans changer l'API.
