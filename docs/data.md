# Data layout

`data/` is **not** in git. Generate it before running the app or building Docker images:

```bash
./scripts/refresh-data.sh   # réseau requis ; plusieurs minutes
```

The script writes everything under `/tmp/peche-data-refresh.*` first, then `rsync`s into `./data/` on success. A failed run leaves your previous `data/` untouched.

## Docker

```bash
./scripts/refresh-data.sh
docker compose up --build
```

The image bakes in whatever is in `./data/` at build time (see `.dockerignore`: only `data/cache/` and `data/runtime/` are omitted).

## Layout (after refresh)

| Path | Source |
|------|--------|
| `data/zones/`, `data/index.json` | `peche.reglements sync` |
| `data/locations/`, `data/search_index.json` | `peche.coords extract` |
| `data/hydromet/`, `data/tides/`, `data/barrages/` | hydromet / tides / barrages sync |
| `data/weather/` | GeoMet + MétéoChicoutimi |
| `data/iqbp/` | IQBP sync |
| `data/spatial/` | LCE, bassins, zones pêche, plans, TFS, … |
| `data/catalog/` | harvest + warm-caps |
| `data/guide_poisson/` | CKAN guide poisson |

## RegPec : forcer une mise à jour (contourner `--skip-existing`)

`./scripts/refresh-data.sh` exécute `peche.reglements sync --skip-existing` pour aller plus vite. En cas de **nouvelle saison de pêche**, ce mode peut conserver d’anciennes pages HTML (`data/cache/…`) ou sauter des zones déjà en JSON.

Pour tout réécrire :

```bash
python3 -m peche.reglements sync --force          # sans --skip-existing
python3 -m peche.coords extract --build-index
python3 -m peche.hydromet match --all             # si besoin
python3 -m peche.spatial link                     # si besoin
```

`--force` régénère les JSON même s’ils existent ; **ne pas** ajouter `--skip-existing` si tu veux retélécharger le HTML depuis RegPec. Alternative : supprimer les caches concernés sous `data/cache/<zone_id>/` puis `sync --force`.

Zone unique : `python3 -m peche.reglements sync --force --zone 21`.

## Runtime only (inside `data/`, not from refresh)

| Path | Description |
|------|-------------|
| `data/cache/` | HTML RegPec, sources téléchargées (reused by next refresh if present) |
| `data/runtime/` | Chat SQLite (Docker volume `peche-runtime`) |