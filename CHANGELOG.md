# Changelog

## [1.1.0](https://github.com/abdellahjebar/tournoi-football-django/compare/v1.0.1...v1.1.0) (2026-12-10)


### Fonctionnalités

* **config:** lire la clé secrète dans un fichier à défaut de variable ([f0ae614](https://github.com/abdellahjebar/tournoi-football-django/commit/f0ae6140890f7c1731c7dfdf7302f6b520cb03e2))
* **demo:** charger le tournoi de démonstration seulement si la base est vide ([c750a85](https://github.com/abdellahjebar/tournoi-football-django/commit/c750a859dd21d4c6162c8bb921116c9bf5aed3b8))
* **docker:** lancer l'application et sa démo en une seule commande ([6058006](https://github.com/abdellahjebar/tournoi-football-django/commit/6058006906455ad09ef70bd2f2a51b7e30098250))


### Corrections

* **docker:** désactiver le socket de contrôle de gunicorn ([45dbe6e](https://github.com/abdellahjebar/tournoi-football-django/commit/45dbe6e381e2b22b53ad3c9b169b8f34c9cea061))

## [1.0.1](https://github.com/abdellahjebar/tournoi-football-django/compare/v1.0.0...v1.0.1) (2026-12-10)


### Corrections

* **api:** nommer chaque type d'objet qui bloque une suppression ([a92a6ed](https://github.com/abdellahjebar/tournoi-football-django/commit/a92a6ede5b21bff70c3a10bd4561e79403443e59))

## [1.0.0](https://github.com/abdellahjebar/tournoi-football-django/compare/v0.1.0...v1.0.0) (2026-12-09)


### Fonctionnalités

* **accueil:** résumé du tournoi sur la page d'accueil ([7c927d5](https://github.com/abdellahjebar/tournoi-football-django/commit/7c927d57f27a2393cb60a0190eea87ad9aca3331))
* **api:** lister et gérer les joueurs, et lister les joueurs d'une équipe ([e0e6fba](https://github.com/abdellahjebar/tournoi-football-django/commit/e0e6fba0ca8c7edfc519e5a45874529c584c970e))
* **api:** lister, créer et gérer les équipes par l'API REST ([d0d6c60](https://github.com/abdellahjebar/tournoi-football-django/commit/d0d6c60dd3e4dab984ef72c2ff45cd50d3d6aafc))
* **api:** gérer les matchs, générer le calendrier et lire le classement ([883aad2](https://github.com/abdellahjebar/tournoi-football-django/commit/883aad2dcdf1a4e154875ee74fa4b9625e5ac10c))
* **api:** recherche d'équipes et de joueurs, état d'Elasticsearch dans /health/ ([e3d2154](https://github.com/abdellahjebar/tournoi-football-django/commit/e3d2154986185b2ce712ae60b297cba7dee3d058))
* **classement:** page du classement ([d1b7b84](https://github.com/abdellahjebar/tournoi-football-django/commit/d1b7b840cd9e279f953fc3b7742b2f88ebf4ff2b))
* **core:** squelette du projet Django, contrôle de santé et erreurs d'API uniformes ([f62a9f6](https://github.com/abdellahjebar/tournoi-football-django/commit/f62a9f6f8cca10c80c6fde33b6dfc2986867992e)), closes [#3](https://github.com/abdellahjebar/tournoi-football-django/issues/3)
* **demo:** commande manage.py demo pour un tournoi de démonstration ([fee3455](https://github.com/abdellahjebar/tournoi-football-django/commit/fee3455a73a2c8bd8115645620806d8b10e14fdb))
* **equipes:** lister, rechercher et créer des équipes depuis l'interface ([557f8f0](https://github.com/abdellahjebar/tournoi-football-django/commit/557f8f0787b6dca04bd8d9e373d97fe97b8526b0))
* **equipes:** page d'une équipe, avec capitaine, modification et suppression ([ce0e156](https://github.com/abdellahjebar/tournoi-football-django/commit/ce0e1562c2a44be8590a9f26c8eac0ae722d63f9))
* **equipes:** effectif de chaque équipe affiché ([9e0a547](https://github.com/abdellahjebar/tournoi-football-django/commit/9e0a547bc396f9e1e9807c38185fff11084a71f0))
* **joueurs:** affecter un joueur à une équipe depuis la liste ([a7508a5](https://github.com/abdellahjebar/tournoi-football-django/commit/a7508a5144ed62592ac53f872f1a9191e5e9cf72))
* **joueurs:** changer l'équipe d'un joueur depuis un menu ([ed52cae](https://github.com/abdellahjebar/tournoi-football-django/commit/ed52cae3edda7de4918d037ed9ab418763a36a42)), closes [#25](https://github.com/abdellahjebar/tournoi-football-django/issues/25)
* **joueurs:** lister, filtrer et créer des joueurs depuis l'interface ([0444123](https://github.com/abdellahjebar/tournoi-football-django/commit/0444123a0f77d7b752be810cff9fb747c21b4cd0))
* **joueurs:** modifier ou supprimer un joueur depuis la liste ([60efcd7](https://github.com/abdellahjebar/tournoi-football-django/commit/60efcd79b17c0c933791464409ed5ec4853154a6))
* **matchs:** page de match avec ses buteurs, et meilleurs buteurs au classement ([d838c2f](https://github.com/abdellahjebar/tournoi-football-django/commit/d838c2f4465f67c9c4fa5907fd9eadf0ac843afd))
* **matchs:** page des matchs avec saisie du score sur la ligne ([46294ce](https://github.com/abdellahjebar/tournoi-football-django/commit/46294ce0b65b6c687f3c326a0dcbb2012e000bc9))
* **recherche:** index Elasticsearch des équipes et des joueurs, mis à jour après validation ([8f6b747](https://github.com/abdellahjebar/tournoi-football-django/commit/8f6b7479a6ff506f5e75b0e3263dd83201147b1e))
* **recherche:** page Recherche pendant la frappe, loupe et raccourci « / » ([d6eb826](https://github.com/abdellahjebar/tournoi-football-django/commit/d6eb826407a34e6a43d3ab22143c568fe037d28b))
* **tournoi:** modèle Equipe, au nom unique sans tenir compte de la casse ([92a09dd](https://github.com/abdellahjebar/tournoi-football-django/commit/92a09ddb952e274620260ed4b7ce9f20ecd2eb4f))
* **tournoi:** modèle Joueur, avec son poste et une équipe facultative ([63ecc58](https://github.com/abdellahjebar/tournoi-football-django/commit/63ecc58b422e55247bb3e07497369a0ad57a9405))
* **tournoi:** modèle Match, chaque paire d'équipes se rencontrant une fois ([d3f109d](https://github.com/abdellahjebar/tournoi-football-django/commit/d3f109de8a5c4d47961362d7b6f5361fb7220eba))
* **tournoi:** capitaine des équipes et buteurs des matchs ([293635a](https://github.com/abdellahjebar/tournoi-football-django/commit/293635ab95fd2d8e09808fb608dbf47b420ec9ee))
* **tournoi:** classement calculé à la lecture ([2f3ef59](https://github.com/abdellahjebar/tournoi-football-django/commit/2f3ef591b3da55534c1e2a9df95d5b58e0909e55))
* **tournoi:** générer les matchs manquants du tournoi ([5cd9f20](https://github.com/abdellahjebar/tournoi-football-django/commit/5cd9f20c5887c3cac2371e478b5e0c08cfbb86e5))
* **tournoi:** 11 joueurs au plus par équipe, même avec des requêtes simultanées ([107bcbf](https://github.com/abdellahjebar/tournoi-football-django/commit/107bcbf43e10fa4f549e9554aa2eaaef380d630e))
* **ui:** menu déroulant et ombre de défilement ([fb86723](https://github.com/abdellahjebar/tournoi-football-django/commit/fb86723154240119ce43b7385c297d72771916be))
* **ui:** gabarit de base, en-tête de page, pages d'erreur et catalogue de composants ([559b2ab](https://github.com/abdellahjebar/tournoi-football-django/commit/559b2abac70bfe33a1c44a3a4ef587e81f2cb54c))
* **ui:** composants champ de formulaire, champ de recherche, pagination et état vide ([dc57286](https://github.com/abdellahjebar/tournoi-football-django/commit/dc57286c1f7d2e442d7ba0fa2cfe47bf539e050b))
* **ui:** icônes Lucide et variantes de composants dérivées ([71d9322](https://github.com/abdellahjebar/tournoi-football-django/commit/71d932258c2d977dcb679a1de373ee82a4d4d6cc))
* **ui:** composants jauge, pastille et contrôle segmenté ([bb74372](https://github.com/abdellahjebar/tournoi-football-django/commit/bb743725ac68e990fe6245f6dc893c7f20513478))
* **ui:** thème sur une base inspirée de HeroUI, avec le bleu Scanlitt en accent ([153af56](https://github.com/abdellahjebar/tournoi-football-django/commit/153af56a76cfde5a30fc774dd947453543e7be87))
* **ui:** en-tête fixé et centré, pied de page avec les liens du site ([51cfa54](https://github.com/abdellahjebar/tournoi-football-django/commit/51cfa54ee171880dd94ed3e8b2face8690c9167e))
* **ui:** listes de choix au style du menu déroulant ([63eb386](https://github.com/abdellahjebar/tournoi-football-django/commit/63eb3866fa266022c40efa06e3dacedbdf63e4ce))
* **ui:** listes mises à jour sans recharger la page (htmx) ([b811414](https://github.com/abdellahjebar/tournoi-football-django/commit/b811414c47f99d0624b2c81bd5168b5c5ab2a71e))
* **ui:** nouveau style du gabarit de base, des pages et du catalogue de composants ([1878a0f](https://github.com/abdellahjebar/tournoi-football-django/commit/1878a0f76300d2384bc8ec08678df602f03f28b5))
* **ui:** messages affichés en notifications dans le coin inférieur droit ([b9ad64d](https://github.com/abdellahjebar/tournoi-football-django/commit/b9ad64d38aa03e9bf773a397f7ae6c1efa48d90c))
* **ui:** interface en mode clair uniquement ([dc7da96](https://github.com/abdellahjebar/tournoi-football-django/commit/dc7da96fb0d42fd4ef77fa9488fdc4b81bf8bb5f))
* **ui:** thème Bootstrap aux couleurs Scanlitt, tirées des design tokens ([ee496db](https://github.com/abdellahjebar/tournoi-football-django/commit/ee496db7981dc493cf7c3b7839dbcf65bfa512ae))


### Corrections

* **api:** erreurs de modèle sans champ rangées sous non_field_errors ([615e33a](https://github.com/abdellahjebar/tournoi-football-django/commit/615e33a5833042fe163b524f60a1ede770b902c7))
* **api:** équipes toujours triées par nom quand on compte leurs joueurs ([4c64bed](https://github.com/abdellahjebar/tournoi-football-django/commit/4c64bedfb9565887bc8b71342dc2afa0db1dc55d))
* **frontend:** source map de Bootstrap fournie pour que collectstatic réussisse ([e3ecc31](https://github.com/abdellahjebar/tournoi-football-django/commit/e3ecc3140cb28f062919a06d14965780ca31b225))
* **joueurs:** adresse de retour construite à partir de la route du site ([3e11a98](https://github.com/abdellahjebar/tournoi-football-django/commit/3e11a98442674c4862cb0fdc9d94e27c038c6d23))
* **joueurs:** adresse de retour vérifiée à l'endroit même de la redirection ([064c04d](https://github.com/abdellahjebar/tournoi-football-django/commit/064c04d87eb954e9f30096be0750b23bacad12d9))
