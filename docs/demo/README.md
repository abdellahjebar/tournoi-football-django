# Démonstration vidéo

Sources de la visite guidée et de la boucle du README, écrites avec [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache 2.0) : chaque plan est une page HTML animée avec GSAP, filmée image par image. Les images viennent de l'application elle-même, capturée pendant qu'elle tourne : aucune donnée n'est inventée.

| Fichier | Rôle |
|---|---|
| `index.html`, `compositions/tour-*.html` | La visite guidée (94,7 s), chapitre par chapitre ; voir [SPEC-tour.md](SPEC-tour.md) |
| `compositions/hook.html`, `compositions/end.html` | L'accroche et la fin de la visite ; voir [SPEC.md](SPEC.md) |
| `boucle/` | La boucle du README (10 s), un projet à part pour se rendre seule |
| `tour/` | Le kit commun des chapitres : fenêtre, caméra, curseur, saisies, légendes et réponses de l'API |
| `capture/` | Les scripts qui pilotent Edge pour capturer l'application, état par état |
| `boucle.webp` | La boucle rendue, affichée dans le README |

## Refaire les vidéos

Prérequis : l'application lancée sur le port 8000 avec Elasticsearch, Microsoft Edge, Node 20 ou plus et Docker.

```bash
python manage.py demo --reset && python manage.py search_index --rebuild -f
# Un second serveur sans Elasticsearch, pour filmer la recherche simplifiée :
ELASTICSEARCH_URL=http://localhost:59999 python manage.py runserver 8001 --noreload

cd docs/demo
node capture/tour.mjs                  # assets/tour : la visite guidée
# Remettre les données de démo à zéro, puis :
node capture/capture.mjs               # assets/captures : l'accroche et la boucle

npx hyperframes@0.10.29 render --docker --quality high -o renders/visite-guidee.mp4
cd boucle && npx hyperframes@0.10.29 render --docker --quality high -o renders/boucle.mp4
```

Les captures, les rendus et les planches de relecture ne sont pas versionnés.
