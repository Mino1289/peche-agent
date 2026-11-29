#!/usr/bin/env bash
# Régénère tout data/ dans un répertoire temporaire, puis publie atomiquement vers ./data/
# En cas d'échec, ./data/ existant est conservé.
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON="${PYTHON:-python3}"
STAGING="$(mktemp -d /tmp/peche-data-refresh.XXXXXX)"
DATA_ROOT="${STAGING}/data"
export DATA_DIR="${DATA_ROOT}"
PUBLISHED=0

publish_or_abort() {
  local rc=$?
  if [ "$rc" -eq 0 ] && [ "$PUBLISHED" -eq 1 ]; then
    echo "==> Publication vers ./data/…"
    mkdir -p data
    rsync -a --delete "${DATA_ROOT}/" ./data/
    echo "==> Terminé : ./data/ mis à jour."
  elif [ "$rc" -ne 0 ]; then
    echo "==> Échec (code $rc) : ./data/ inchangé."
  fi
  rm -rf "$STAGING"
  exit "$rc"
}
trap publish_or_abort EXIT

mkdir -p "$DATA_ROOT"

if [ -d data/cache ]; then
  echo "==> Pré-charge cache existant (RegPec, LCE, …)…"
  mkdir -p "${DATA_ROOT}/cache"
  rsync -a data/cache/ "${DATA_ROOT}/cache/"
fi

echo "==> Sync règlements RegPec (zones + index)…"
"$PYTHON" -m peche.reglements sync --skip-existing

echo "==> Extraction coords + index de recherche…"
"$PYTHON" -m peche.coords extract --build-index

echo "==> Sync stations Vigilance + Hydro-Québec…"
"$PYTHON" -m peche.hydromet sync-stations

echo "==> Matching plans ↔ stations…"
"$PYTHON" -m peche.hydromet match --all

echo "==> Sync stations marées (SHC / IWLS)…"
"$PYTHON" -m peche.tides sync

echo "==> Sync villes météo GeoMet (qc-*)…"
"$PYTHON" -m peche.weather sync || echo "    (météo ignorée si réseau indisponible)"

echo "==> Sync positions MétéoChicoutimi…"
"$PYTHON" -m peche.meteochicoutimi sync || echo "    (MétéoChicoutimi ignoré si réseau indisponible)"

echo "==> Sync stations IQBP…"
"$PYTHON" -m peche.iqbp sync || echo "    (IQBP ignoré si réseau indisponible)"

echo "==> Sync répertoire barrages CEHQ…"
"$PYTHON" -m peche.barrages sync

echo "==> Sync LCE (lacs et cours d'eau)…"
"$PYTHON" -m peche.lce sync

echo "==> Sync bassins hydrographiques…"
"$PYTHON" -m peche.bassins sync

echo "==> Liens RegPec ↔ LCE…"
"$PYTHON" -m peche.spatial link

echo "==> Sync polygones zones de pêche…"
"$PYTHON" -m peche.spatial zones-peche

echo "==> Sync guide consommation poisson (CKAN)…"
"$PYTHON" -m peche.guide_poisson sync || echo "    (guide-poisson ignoré si réseau indisponible)"

echo "==> Harvest plans RegPec offline (optionnel, réseau)…"
"$PYTHON" -m peche.spatial plans-regpec || echo "    (plans-regpec ignoré si réseau indisponible)"
"$PYTHON" -m peche.spatial tfs-sync || echo "    (TFS ignoré si réseau indisponible)"
"$PYTHON" -m peche.spatial chasse-interdite-sync || echo "    (chasse-interdite ignoré si réseau indisponible)"

echo "==> Récolte catalogue de couches…"
"$PYTHON" -m peche.catalog harvest

echo "==> Pré-charge GetCapabilities (découverte couches)…"
"$PYTHON" -m peche.catalog warm-caps || echo "    (warm-caps ignoré si réseau indisponible)"

PUBLISHED=1