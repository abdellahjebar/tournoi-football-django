# ADR 0002 : Style HeroUI sur Bootstrap 5, accent Scanlitt, accessibilité AA

- **Statut** : acceptée ; partiellement remplacée par [l'ADR 0005](0005-mode-clair-uniquement.md) (mode clair uniquement)
- **Date** : 8 décembre 2026

## Contexte

L'énoncé impose Bootstrap 5. L'application est réalisée pour Scanlitt. Ses écrans (équipes, matchs, classement, recherche) affichent surtout des tableaux, des formulaires et des chiffres, et ont besoin d'éléments que Bootstrap ne fournit pas tels quels. Depuis le 28 juin 2025, l'European Accessibility Act s'applique en France, et le RGAA s'appuie sur le niveau AA des WCAG 2.1.

## Décision

**Le style.** Bootstrap 5.3 est configuré par ses variables Sass pour reprendre le langage visuel de HeroUI v3 :

- un fond gris clair ;
- des surfaces blanches arrondies avec des ombres fines ;
- des boutons sans bordure ;
- des en-têtes de tableau en pastille.

Les valeurs de couleur viennent de HeroUI (licence MIT). Le code source de Bootstrap n'est pas modifié.

**L'accent.** Le bleu Scanlitt (#124BFF) est la seule couleur d'accent. Il sert aux actions principales, aux liens et au focus. Le reste de l'interface est neutre.

**La typographie.** On utilise la police du système, sans fichier de police à charger. Les chiffres sont à chasse fixe dans les tableaux, pour que les scores et les points restent alignés.

**Les modes clair et sombre.** L'interface suit le réglage du système (`prefers-color-scheme`), sans bouton ni JavaScript.

**Les tokens.** Les couleurs sont décrites au format DTCG dans `frontend/tokens/` : primitives, clair, sombre et contraste renforcé. Style Dictionary les convertit en variables Sass à chaque compilation.

**L'accessibilité vérifiée.** Chaque compilation contrôle les paires de couleurs listées dans `frontend/contrast-pairs.json` :

- 4,5:1 pour le texte ;
- 3:1 pour les bordures et les éléments d'interface ;
- 7:1 quand l'utilisateur demande plus de contraste.

Une paire non conforme arrête la compilation. Les contours de champ restent visibles, et `prefers-contrast` et `prefers-reduced-motion` sont pris en compte.

**Les icônes.** Elles viennent de Lucide (licence ISC). Seules celles déclarées dans `frontend/icons.json` sont regroupées dans un sprite SVG, et elles sont masquées aux lecteurs d'écran.

**Les composants.** L'interface est organisée en trois couches :

1. la base Bootstrap thémée ;
2. des composants dérivés : un fichier SCSS dans `frontend/scss/components/` et un gabarit dans `templates/components/` ;
3. des pages qui les assemblent.

Un composant n'est créé que lorsqu'un écran en a besoin. Une page catalogue, disponible en développement uniquement, présente chaque composant avec ses variantes.

## Raisons

- **La lisibilité** : une interface neutre avec un seul accent met les données au premier plan. L'accent signale seulement ce qui est actionnable.
- **L'identité** : le bleu Scanlitt rattache l'application à son commanditaire, sans surcharger l'écran.
- **La conformité** : les contrastes sont vérifiés par la compilation, pas à l'œil. Une régression ne peut donc pas passer inaperçue.
- **Le confort** : le mode sombre et le contraste renforcé respectent les préférences déjà réglées par l'utilisateur.
- **La maintenance** : une couleur se change dans un token, puis se propage aux deux modes, à la base et aux composants. Mettre Bootstrap à jour reste simple.

## Conséquences

- La compilation du front enchaîne quatre étapes : tokens, contrastes, icônes, CSS. Le CSS et les tokens générés ne sont pas commités : ils sont produits en local et pendant la construction de l'image Docker.
- Toute nouvelle couleur s'accompagne de ses paires de contraste.
- Tout nouveau composant passe par la page catalogue avant d'être utilisé dans une page.
- Les composants HeroUI ne sont pas copiés : on ne reprend que des valeurs (couleurs, rayons, espacements), appliquées aux composants de Bootstrap.
