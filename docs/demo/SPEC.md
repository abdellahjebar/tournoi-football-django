# SPEC : accroche et fin de la visite guidée

Les deux plans qui encadrent la visite (voir SPEC-tour.md). L'accroche est filmée sur une autre tâche réelle, la victoire 2-1 de Nice à Antibes (`node capture/capture.mjs`).

LOOK:
- Fond : #E9E9EB uni, sans texture. L'application elle-même : son gris #F5F5F5 et ses cartes blanches, telles que capturées.
- Encre : #18181B. Accent : #124BFF (le bleu de l'application), seulement sur la version de l'écran de fin.
- Titres : Inter 700, 60 px, interlettrage -2 %, au plus 6 mots.

MOTION:
- Arrivées : expo.out ; balayages et sorties : power3.in.
- Changement d'état de l'interface : coupe franche (c'est l'application qui réagit), jamais un fondu.

SHOTS:
- Accroche (`compositions/hook.html`, 4,2 s) : carte du haut du classement à 2,2x ; Nice monte de la 2e à la 1re place à 0,9 s, ses points passent de 6 à 9. « Nice prend la tête ». À 3,0 s, balayage vers la gauche et « Comment ? ».
- Fin (`compositions/end.html`, 4 s) : « Tournoi Football », « v1.0.1 », la stack en une ligne discrète, puis la commande `docker compose up --build`, tenue jusqu'au bout.

BANNED: fond sombre ou dégradé, lueurs, particules, pastilles et puces, titre sur capture assombrie, logo dans un coin, anneaux de clic, tout en fondu et glissé vers le haut, titres qui bougent après leur arrivée.
