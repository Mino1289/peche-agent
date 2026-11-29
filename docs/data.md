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

## Runtime only (inside `data/`, not from refresh)

| Path | Description |
|------|-------------|
| `data/cache/` | HTML RegPec, sources téléchargées (reused by next refresh if present) |
| `data/runtime/` | Chat SQLite (Docker volume `peche-runtime`) |