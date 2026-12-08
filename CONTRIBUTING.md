# Contribuer

## Flux de travail

1. Chaque changement part d'un **ticket** (issue).
2. On crée une **branche** depuis `main` : `feat/<sujet>`, `fix/<sujet>`, `docs/<sujet>`, `chore/<sujet>`.
3. On ouvre une **pull request** qui référence le ticket (`Closes #12`).
4. La PR est fusionnée par **merge commit** une fois la CI au vert. Personne ne pousse directement sur `main`, ni ne la réécrit.

## Titres de pull request

Le titre de la PR devient le corps du message de fusion. On l'écrit donc **en langage courant**, jamais au format Conventional Commits. Sinon, release-please le lit comme un commit de plus, et le CHANGELOG compte deux fois les mêmes changements.

- Correct : `Équipes : modèle, API et formulaire`
- À éviter : `feat(equipes): ajouter le modèle Equipe`

Les Conventional Commits restent obligatoires pour les commits de la branche.

## Commits

On suit les [Conventional Commits](https://www.conventionalcommits.org/fr/v1.0.0/), et chaque commit est **signé**.

```
feat(equipes): limiter une équipe à 11 joueurs
fix(classement): corriger le départage des égalités
test(matchs): couvrir l'unicité des rencontres
```

Types utilisés : `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `build`, `ci`, `chore`.

## Qualité

Avant d'ouvrir une PR :

- les tests passent ;
- le lint et le formatage sont propres ;
- toute nouvelle règle métier est couverte par un test.

Les commandes exactes sont dans le [README](README.md).

### Hooks pre-commit sous Windows avec Smart App Control

Smart App Control bloque les petits exécutables non signés que pip génère pour certains hooks. On ne peut pas lui ajouter d'exception. Sur une machine concernée, on ignore ces hooks en local :

```powershell
$env:SKIP = "check-yaml,check-added-large-files"
```

La CI exécute tous les hooks sous Linux : c'est elle qui fait foi.

## Dépendances

Les dépendances directes se déclarent dans `requirements/base.in` (exécution) ou `requirements/dev.in` (outils), puis on recompile :

```bash
uv pip compile requirements/base.in --generate-hashes --universal --python-version 3.12 -o requirements.txt
uv pip compile requirements/dev.in --generate-hashes --universal --python-version 3.12 -o requirements-dev.txt
```
