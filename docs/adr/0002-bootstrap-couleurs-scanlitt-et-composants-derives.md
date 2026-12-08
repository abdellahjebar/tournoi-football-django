# ADR 0002 : Bootstrap aux couleurs de Scanlitt et composants dérivés

- **Statut** : acceptée
- **Date** : 8 décembre 2026

## Contexte

L'énoncé impose Bootstrap 5 pour l'interface. L'application est réalisée pour Scanlitt et doit reprendre son identité visuelle. Ses écrans (équipes, matchs, classement, recherche) ont aussi besoin d'éléments d'interface que Bootstrap ne fournit pas tels quels.

## Décision

L'interface est organisée en trois couches :

1. **Une base Bootstrap 5.3** compilée avec la palette de couleurs de Scanlitt : bleu principal, bleu profond, navy du texte, accent citron et couleurs de retour. Les valeurs viennent d'un paquet de design tokens qui contrôle leurs contrastes selon les critères WCAG AA. La typographie, les arrondis et les ombres restent ceux de Bootstrap.
2. **Des composants dérivés**, propres au tournoi, construits à partir des classes, variables et mixins de Bootstrap. Chacun associe un fichier SCSS (`frontend/scss/components/`) et un gabarit Django réutilisable (`templates/components/`).
3. **Des pages** qui assemblent ces composants.

Un composant n'est créé que lorsqu'un écran en a besoin. Une page catalogue, disponible uniquement en développement, les présente avec leurs variantes.

## Raisons

- **L'identité** : les couleurs rattachent l'application à Scanlitt.
- **La cohérence** : les composants héritent des réglages de Bootstrap, et tout reste homogène.
- **L'accessibilité** : les contrastes sont vérifiés à la source, et les composants de Bootstrap apportent déjà le clavier, le focus et les attributs ARIA.
- **La réutilisation** : le HTML de chaque composant est écrit une seule fois, puis inclus partout où il sert.
- **La maintenance** : une couleur se change dans les tokens, puis se propage à la base et aux composants sans autre modification.

## Conséquences

- Le projet a besoin d'une étape de compilation Sass. Le CSS produit n'est pas commité : il est généré en local et pendant la construction de l'image Docker.
- Les tokens de couleur sont copiés dans le dépôt, avec un en-tête « fichier généré » et une commande de synchronisation.
- Tout nouveau composant passe par la page catalogue avant d'être utilisé dans une page.
- Mettre Bootstrap à jour reste simple, car on ne modifie pas son code source, seulement ses variables.
