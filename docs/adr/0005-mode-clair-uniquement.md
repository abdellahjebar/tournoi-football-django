# ADR 0005 : Interface en mode clair uniquement

- **Statut** : acceptée
- **Date** : 8 décembre 2026
- **Remplace** : la partie « modes clair et sombre » de [l'ADR 0002](0002-style-heroui-accent-scanlitt-accessibilite.md)

## Contexte

L'interface suivait le réglage clair ou sombre du système. Chaque composant devait donc être conçu, vérifié et testé deux fois, et le contrôle de contraste portait sur deux palettes.

## Décision

- L'interface s'affiche **toujours en mode clair**.
- Le mode sombre de Bootstrap est désactivé (`$enable-dark-mode: false`).
- La palette sombre est retirée des tokens et du contrôle de contraste.
- La page déclare `color-scheme: light`, pour que les champs et les barres de défilement du navigateur restent clairs eux aussi.

## Conséquences

- Une seule apparence à concevoir et à vérifier, et un CSS plus léger.
- Le reste de l'ADR 0002 ne change pas : style HeroUI, accent bleu Scanlitt, contrastes WCAG AA vérifiés à chaque compilation, réglage « contraste renforcé » du système respecté.
- Réintroduire un mode sombre voudrait dire rétablir une seconde palette et ses paires de contraste.
