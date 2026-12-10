# SPEC : visite guidée du tournoi

GOAL: en un visionnage sans son, le relecteur voit chaque domaine de l'application et ses règles métier, en suivant une équipe qui rejoint le tournoi : Biot Sophia FC.
OUTPUT: HyperFrames, 1920 x 1080, 30 fps, racine `index.html`. Captures réelles dans `assets/tour/` (`node capture/tour.mjs`), positions, adresses et réponses dans `assets/tour/data.js`.
TIME: 94,7 s ; pas de musique.

LOOK: celui du film court (voir SPEC.md) : fond #E9E9EB, fenêtre de navigateur blanche, captures à 2x, accent #124BFF seulement sur une ligne à la fois.
- Légendes : cartouche encre #18181B en bas à gauche, à 96 px des bords. Une petite ligne de chapitre (« 03 · Joueurs », Inter 700, 28 px, #A1A1AA), puis la phrase (Inter 700, 48 px, blanc).
- Code : carte blanche, JetBrains Mono 28 px, réponse réelle de l'API.

KIT: `tour/tour.js` construit la fenêtre, la caméra, le curseur, les saisies et les légendes de chaque chapitre ; `tour/tour.css` les habille. Chaque chapitre ne décrit que ses gestes, aux positions mesurées dans les captures.

MOTION: changement d'état de l'interface en coupe franche ; caméra power2.inOut en 0,6 s ; curseur qui entre par le bord, clic marqué par une légère pression ; saisie révélée lettre à lettre depuis la capture suivante.

SHOTS:
0. 0,0 à 4,2 : accroche du film court (`hook`). « Nice prend la tête », puis « Comment ? ».
1. 4,2 à 9,2 : Accueil. Plan d'ensemble, poussée lente sur les chiffres. « Biot Sophia FC rejoint le tournoi ».
2. 9,2 à 18,2 : Équipes. Saisie du nom et de la ville, création, la ligne arrive avec sa notification ; clic sur l'équipe, sa page. « Chaque équipe, ses joueurs et ses matchs ».
3. 18,2 à 32,2 : Joueurs. Création de Lucas Ferrero, filtre Gardien, Jordan Tosello affecté à Biot depuis le menu de sa ligne, Lucas passé Milieu ; puis l'équipe complète grisée dans la liste. « Créer, filtrer, affecter, modifier », puis « 11 joueurs au plus par équipe ».
4. 32,2 à 38,2 : Capitaine. Choix de Lucas Ferrero, enregistrement, l'étiquette Capitaine sur sa ligne. « Un seul capitaine, choisi parmi ses joueurs ».
5. 38,2 à 49,2 : Matchs. Biot – Nice ajouté, calendrier généré, filtre sur Biot, Biot – Vence supprimé après confirmation. « Le calendrier se génère en un clic », puis « Filtrer, supprimer après confirmation ».
6. 49,2 à 59,2 : Score et buteurs. Biot 2 – 1 Nice saisi sur la ligne, notification ; la page du match, trois buteurs (21e, 55e, 88e). « Un score, sans rechargement », puis « Les buteurs, minute par minute ».
7. 59,2 à 64,2 : Classement. Le tableau, la ligne de Biot prend l'accent. « Recalculé à chaque score ».
8. 64,2 à 73,2 : Recherche. « biot », filtre Joueurs ; « nicce » trouve Nice ; même recherche sur un serveur sans Elasticsearch, bandeau « Recherche simplifiée ». « Équipes et joueurs, pendant la frappe », « Une faute de frappe, tolérée », « Sans Elasticsearch, une recherche simplifiée ».
9. 73,2 à 80,2 : Suppression. La fenêtre « Suppression impossible », puis la réponse 409 de l'API. « Une équipe qui a joué ne peut pas être supprimée ».
10. 80,2 à 87,2 : API. Swagger, puis la réponse de `GET /api/equipes/129/` (capitaine, 11 joueurs). « Toutes les données, documentées dans Swagger ».
11. 87,2 à 90,7 : retour à l'accueil, 7 équipes et 75 joueurs. Sans légende.
12. 90,7 à 94,7 : fin du film court (`end`).

BANNED: ceux du film court ; jamais de donnée inventée : chaque image, chaque adresse et chaque réponse vient de l'application.

QA: un instant par chapitre, au moment où son état final et sa légende sont à l'écran.
