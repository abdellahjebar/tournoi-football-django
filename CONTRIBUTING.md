# Contribuer

## Flux de travail

1. Chaque changement part d'un **ticket** (issue).
2. On crée une **branche** depuis `main` : `feat/<sujet>`, `fix/<sujet>`, `docs/<sujet>`, `chore/<sujet>`.
3. On ouvre une **pull request** qui référence le ticket (`Closes #12`).
4. La PR est fusionnée par **merge commit** une fois la CI au vert. Personne ne pousse directement sur `main`, ni ne la réécrit.

## Commits

On suit les [Conventional Commits](https://www.conventionalcommits.org/fr/v1.0.0/), et chaque commit est **signé**.

```
feat(equipes): limiter une équipe à 11 joueurs
fix(classement): corriger le départage des égalités
test(matchs): couvrir l'unicité des rencontres
```

Types utilisés : `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `build`, `ci`, `chore`.

Le corps du merge commit reste neutre (sans préfixe `feat:`), pour que le CHANGELOG ne compte pas deux fois les mêmes changements.

## Qualité

Avant d'ouvrir une PR :

- les tests passent ;
- le lint et le formatage sont propres ;
- toute nouvelle règle métier est couverte par un test.

Les commandes exactes sont dans le [README](README.md).
