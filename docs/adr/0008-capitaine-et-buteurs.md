# ADR 0008 : Capitaine et buteurs, les relations OneToOne et ManyToMany du tournoi

- **Statut** : acceptée
- **Date** : 9 décembre 2026

## Contexte

L'énoncé cite les relations OneToOne, ForeignKey et ManyToMany parmi les notions attendues. Le tournoi n'utilisait que des ForeignKey (joueur vers équipe, match vers ses deux équipes). Deux besoins du tournoi appellent les deux autres : le capitaine d'une équipe, et les buteurs d'un match.

## Décision

- **Capitaine** : `Equipe.capitaine`, OneToOne vers `Joueur`, facultatif. Le capitaine doit jouer dans l'équipe (règle du modèle, ADR 0003). Il perd le brassard quand il change d'équipe ; s'il est supprimé, le champ est vidé (`SET_NULL`).
- **Buteurs** : `Match.buteurs`, ManyToMany vers `Joueur`, par le modèle `But`. `But` garde la minute et l'équipe pour laquelle le but compte, déduite du buteur à la saisie : un but reste à son équipe si le joueur part ensuite.
- **Cohérence avec le score** : un but n'est accepté que pour un match joué, pour un joueur de l'une des deux équipes, tant que l'équipe a moins de buteurs que de buts. C'est vérifié de nouveau à l'enregistrement, sous verrou sur le match. Le score ne peut pas descendre sous les buteurs saisis, ni être effacé, et les équipes d'un match avec buteurs ne changent plus.
- **Pas de modification d'un but** : un but faux se supprime, puis se saisit de nouveau.
- **Buteur protégé** : un joueur qui a marqué ne peut pas être supprimé (`PROTECT`, 409 dans l'API), comme une équipe qui a des matchs.

## Conséquences

- Les buteurs ne contredisent jamais le score, et le classement des buteurs se calcule à la lecture, comme celui des équipes (ADR 0004).
- Le score reste saisi à part : les buteurs le détaillent mais ne le remplacent pas, et un match peut être joué sans buteurs saisis.
- Corriger un score à la baisse demande d'abord de supprimer des buteurs.
