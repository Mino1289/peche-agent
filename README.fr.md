# peche-agent

Carte interactive et assistant conversationnel pour la pêche sportive au Québec.

Carte OpenLayers (UI principale) + chat Gemini pour règlements, météo, hydrométrie, marées et pilotage de la carte. Données RegPec hors ligne incluses ; couches OGC publiques du Québec.

**English:** [README.md](README.md)

## Démarrage rapide (Docker)

```bash
git clone https://github.com/VOTRE_USER/peche-agent.git
cd peche-agent
cp .env.example .env   # optionnel : GEMINI_API_KEY côté serveur
./scripts/refresh-data.sh   # obligatoire une fois (réseau) ; hors git

docker compose up --build
```

Trois conteneurs démarrent par défaut : **frontend** (port 8000), **backend** (API interne), **mcp** (port 8001).

Ouvrir **http://127.0.0.1:8000**

### Clé personnelle (BYOK)

Si `GEMINI_API_KEY` n'est pas définie sur le serveur, ouvrez **Assistant → Paramètres** et collez une clé gratuite [Google AI Studio](https://aistudio.google.com/app/apikey). Elle reste dans votre navigateur.

## Fonctionnalités

| Couche | Techno |
|--------|--------|
| Front | Vite + TypeScript + OpenLayers |
| API | FastAPI + SSE |
| Agent | Gemini `3.5-flash-lite` (+ repli `3.1-flash-lite`) |
| Données | RegPec offline + OGC QC + SQLite |

- Catalogue hybride (~30 couches curées + GetCapabilities)
- Clip zone RegPec, filtre pente LiDAR, points utilisateur partagés avec le chat
- Sync chat ↔ carte (`MapState` + `map_action` SSE)
- UI : français par défaut, bascule EN (FR \| EN)
- 26 outils agent (+ MCP)

## Développement local

```bash
uv pip install --python .venv/bin/python -r requirements.txt
cd web && npm install && npm run build && cd ..
cp .env.example .env

.venv/bin/python -m peche.api
cd web && npm run dev
```

Données dérivées (obligatoire au clone ; hors git) :

```bash
./scripts/refresh-data.sh
```

`refresh-data.sh` appelle RegPec avec `--skip-existing` (réutilise le HTML dans `data/cache/` et les `data/zones/*.json` déjà présents). Pour une **nouvelle saison** ou une resynchronisation complète, lancer RegPec à la main avant (sans `--skip-existing`) :

```bash
.venv/bin/python -m peche.reglements sync --force
.venv/bin/python -m peche.coords extract --build-index
./scripts/refresh-data.sh   # optionnel : pipeline complet
```

Une seule zone : `peche.reglements sync --force --zone 21`. Détails : [docs/data.md](docs/data.md).

## MCP (Cursor, Claude Desktop, agents custom)

### Option A — stdio (recommandé)

```json
{
  "mcpServers": {
    "peche-agent": {
      "command": "/CHEMIN/.venv/bin/python",
      "args": ["-m", "peche.mcp"],
      "env": {
        "GEMINI_API_KEY": "AIza...",
        "DATA_DIR": "/CHEMIN/peche-agent/data"
      }
    }
  }
}
```

- **Cursor :** `.cursor/mcp.json`
- **Claude Desktop :** `claude_desktop_config.json`

### Option B — HTTP (conteneur MCP Docker)

Avec `docker compose up`, le MCP écoute déjà sur **http://127.0.0.1:8001/mcp** (Streamable HTTP).

Pour monter `/mcp` sur l'API monolithique (dev sans nginx) : `MCP_ENABLED=1` + `python -m peche.api`.

**Sécurité :** le MCP n'a pas d'authentification. Ne pas exposer le port 8000 sur Internet sans reverse-proxy. Le MCP utilise la clé **serveur**, pas le BYOK navigateur.

## Variables d'environnement

Voir [README.md](README.md) (tableau EN).

## Tests

```bash
.venv/bin/python -m pytest tests/ -v
```

## Données

Voir [docs/data.md](docs/data.md).

## Licence

MIT — voir [LICENSE](LICENSE).
