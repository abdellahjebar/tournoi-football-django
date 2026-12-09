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

## Versions

Les versions suivent [SemVer](https://semver.org/lang/fr/) et sont produites par [release-please](https://github.com/googleapis/release-please) (`.github/workflows/release-please.yml`) :

1. À chaque fusion sur `main`, release-please met à jour une **PR de release**. Elle contient le `CHANGELOG.md` et la version de `pyproject.toml`, déduits des commits : `feat` donne une version mineure, `fix` un correctif, `!` ou `BREAKING CHANGE` une version majeure.
2. Les sections « Fonctionnalités » et « Corrections » du CHANGELOG sont visibles. Les autres types de commits n'y figurent pas.
3. On fusionne la PR de release quand on veut publier. release-please crée alors le tag `vX.Y.Z` et la release GitHub. Les tags `v*` ne peuvent être ni déplacés ni supprimés.

Une PR ouverte par le jeton de GitHub Actions ne déclenche aucun workflow. Le workflow de release lance donc lui-même la CI sur la PR de release (`workflow_dispatch`), pour que les checks obligatoires passent.

## Qualité

Avant d'ouvrir une PR :

- les tests passent ;
- le lint et le formatage sont propres ;
- toute nouvelle règle métier est couverte par un test.

Les commandes exactes sont dans le [README](README.md).

### Intégration continue

Chaque PR déclenche le workflow [CI](.github/workflows/ci.yml). Ses quatre vérifications sont obligatoires pour fusionner :

| Vérification | Contenu |
|---|---|
| Lint | tous les hooks pre-commit (ruff, fichiers, secrets) |
| Interface | compilation du front, dont le contrôle des contrastes |
| Tests | migrations à jour, `check --deploy` des réglages de production, schéma OpenAPI sans avertissement, tests sur PostgreSQL 17 et Elasticsearch 9 avec 90 % de couverture minimum |
| Image Docker | construction de l'image, démarrage avec Compose, appel à `/health/` |

[CodeQL](.github/workflows/codeql.yml) analyse aussi le code Python et JavaScript à chaque PR et chaque semaine. Dependabot propose chaque semaine les mises à jour des actions, des paquets pip et npm, et des images Docker. Les actions sont épinglées par SHA, et le jeton des workflows est en lecture seule.

### Hooks pre-commit sous Windows avec Smart App Control

Smart App Control bloque les petits exécutables non signés que pip génère pour certains hooks. On ne peut pas lui ajouter d'exception. Sur une machine concernée, on ignore ces hooks en local :

```powershell
$env:SKIP = "check-yaml,check-added-large-files"
```

La CI exécute tous les hooks sous Linux : c'est elle qui fait foi.

## Interface

L'interface suit [l'ADR 0002](docs/adr/0002-style-heroui-accent-scanlitt-accessibilite.md) : une base Bootstrap au style HeroUI avec le bleu Scanlitt comme seul accent, des composants dérivés, puis les pages.

### Couleurs

- Les couleurs se déclarent uniquement dans `frontend/tokens/` (format DTCG) : `primitive.json` pour la palette, `light.json` pour les rôles (texte, fonds, accent, états), `contrast-more.json` pour le contraste renforcé. L'interface est en mode clair uniquement ([ADR 0005](docs/adr/0005-mode-clair-uniquement.md)).
- Chaque couleur utilisée pour du texte ou une bordure a ses paires dans `frontend/contrast-pairs.json` : 4,5:1 pour le texte, 3:1 pour les bordures et les éléments d'interface, 7:1 pour le contraste renforcé.
- `npm run build` vérifie toutes les paires et s'arrête sur la première non conforme. On corrige la couleur, jamais le seuil.
- Dans le SCSS, aucune couleur n'est écrite en dur : on passe par les variables Bootstrap ou les variables CSS `--app-*` de `frontend/scss/_custom-properties.scss`, qui se renforcent quand le système demande plus de contraste.

### Icônes

- On ajoute le nom de l'icône [Lucide](https://lucide.dev/icons/) dans `frontend/icons.json`, puis on relance `npm run build`.
- On l'affiche avec `{% include "components/icon.html" with name="plus" %}`. L'icône est décorative : le texte qui l'accompagne porte le sens.

### Composants dérivés

- On utilise d'abord les classes et les composants de Bootstrap.
- Un composant dérivé n'est créé que lorsqu'un écran en a besoin. Il comprend :
  1. un fichier `frontend/scss/components/_nom.scss`, importé dans `frontend/scss/main.scss` ;
  2. un gabarit `templates/components/nom.html`, qui documente ses paramètres en tête et s'inclut avec `{% include %}` ;
  3. une entrée dans la page catalogue (`templates/core/catalogue.html`), avec ses variantes, vérifiée en mode clair et avec le contraste renforcé ;
  4. un test de rendu.

## Dépendances

Les dépendances directes se déclarent dans `requirements/base.in` (exécution) ou `requirements/dev.in` (outils), puis on recompile :

```bash
uv pip compile requirements/base.in --generate-hashes --universal --python-version 3.12 -o requirements.txt
uv pip compile requirements/dev.in --generate-hashes --universal --python-version 3.12 -o requirements-dev.txt
```

Côté interface, les versions sont exactes (`npm install --save-exact`) et verrouillées dans `package-lock.json`. Les scripts d'installation des paquets sont refusés par défaut (`allowScripts` dans `package.json`).
