# SPEC : accroche, fin et boucle

Trois pièces filmées sur une autre tâche réelle, la victoire 2-1 de Nice à Antibes (`node capture/capture.mjs`) : l'accroche et la fin de la visite guidée (voir SPEC-tour.md), et la boucle du README.

LOOK:
- Fond : #E9E9EB uni, sans texture. L'application elle-même : son gris #F5F5F5 et ses cartes blanches, telles que capturées.
- Encre : #18181B. Accent : #124BFF (le bleu de l'application), seulement sur la ligne de Nice au moment clé et sur la carte de fin.
- Titres : Inter 700, 60 px, interlettrage -2 %, au plus 6 mots.
- Le produit : captures réelles à 2x dans une fenêtre de navigateur blanche (barre 44 px, rayon 16 px, ombre 0 30 px 80 px rgba(0,0,0,.16)), 1500 px de large au plan d'ensemble.
- Le curseur : flèche noire à contour blanc de 2 px, 60 px de haut (5,5 % de l'image), entre par le bord.

MOTION:
- Arrivées : expo.out ; déplacements de caméra : power2.inOut en 0,5 à 0,7 s ; balayages et sorties : power3.in.
- Changement d'état de l'interface : coupe franche (c'est l'application qui réagit), jamais un fondu.

SHOTS:
- Accroche (`compositions/hook.html`, 4,2 s) : carte du haut du classement à 2,2x ; Nice monte de la 2e à la 1re place à 0,9 s, ses points passent de 6 à 9. « Nice prend la tête ». À 3,0 s, balayage vers la gauche et « Comment ? ».
- Fin (`compositions/end.html`, 4 s) : « Tournoi Football », « v1.0.1 », la stack en une ligne discrète, puis la commande `docker compose up --build`, tenue jusqu'au bout.
- Boucle (`boucle/`, 10 s, sans texte) : sur la ligne Antibes – Nice, le curseur saisit 1 puis 2 et enregistre ; la caméra suit la notification ; balayage vers le classement, où Nice et Antibes échangent leurs places et la ligne de Nice prend l'accent ; balayage retour vers la ligne avant le score. La dernière image est la première.

BANNED: fond sombre ou dégradé, lueurs, particules, pastilles et puces, titre sur capture assombrie, logo dans un coin, anneaux de clic, tout en fondu et glissé vers le haut, titres qui bougent après leur arrivée.
