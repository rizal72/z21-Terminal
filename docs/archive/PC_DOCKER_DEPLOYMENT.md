Historical, kept as a record. Not current.

# PC Docker Deployment - z21-Terminal

**Version**: 1.0.0
**Last Updated**: 2026-01-28
**Purpose:** Dockerize z21-Terminal for Windows/Linux PCs with optional GPU support and Tailscale HTTPS

---

## 🎯 Overview

Dockerize z21-Terminal to create a **standalone and portable** container that can run on any PC, with or without a GPU, while keeping the configured Tailscale HTTPS access.

### Goals

- ✅ **Portable**: Runs on any Windows/Linux PC without manual setup
- ✅ **Isolation**: Does not dirty the filesystem, easy cleanup
- ✅ **Optional GPU**: Fast with CUDA, works without it anyway (YOLO fallbacks)
- ✅ **Tailscale HTTPS**: Reachable via `https://hostname.tailXXXXXX.ts.net` without specifying a port
- ✅ **Frees the PC**: The container can run in the background, PC free for other tasks
- ✅ **Public Distribution**: Standalone container shareable via Docker Hub

---

## 🌐 Docker Distribution Strategy

### Vision: Standalone Container for Distribution

**Long-term goal**: Create a fully self-contained Docker container holding ALL of z21-Terminal, distributable to anyone with just Docker installed.

```
┌─────────────────────────────────────────────────┐
│  Repository GitHub (Privato)                    │
│  └─ rizal72/z21-Terminal                        │
│     └─ Codice sorgente completo                 │
│        ├─ backend/                              │
│        ├─ web/                                  │
│        ├─ scripts/                              │
│        └─ docs/                                 │
└─────────────────────────────────────────────────┘
                    │ docker build + push
                    ▼
┌─────────────────────────────────────────────────┐
│  Docker Hub (Pubblico)                          │
│  └─ rizal72/z21-terminal                        │
│     ├─ latest                                   │
│     ├─ v1.0.0                                   │
│     └─ v1.1.0                                   │
└─────────────────────────────────────────────────┘
                    │ docker pull + run
                    ▼
┌─────────────────────────────────────────────────┐
│  PC dell'utente (qualsiasi OS)                  │
│  ├─ Docker Desktop installato                   │
│  └─ Container z21-Terminal (tutto incluso)      │
│      ├─ Backend Python + FastAPI                │
│      ├─ Frontend React (dist/)                  │
│      ├─ YOLO models (.engine, .onnx, .pt)       │
│      ├─ Configurazioni default                  │
│      └─ Database SQLite (creato al primo run)   │
└─────────────────────────────────────────────────┘
```

### Repository Strategy

| Component | Visibility | Location | Access |
|------------|------------|----------|--------|
| **Source code** | 🔒 Private | GitHub - rizal72/z21-Terminal | Developers only |
| **Docker Container** | 🌍 Public | Docker Hub - rizal72/z21-terminal | Anyone |

**Why this strategy?**

✅ **Private code**: Protects IP, personal configurations, internal documentation
✅ **Public container**: Anyone can use z21-Terminal without seeing the code
✅ **Easy update**: `docker pull rizal72/z21-terminal:latest`
✅ **Semantic versioning**: Specific tags for stability (v1.0.0, v1.1.0, etc.)

### What the Standalone Container Includes

The Docker container includes **EVERYTHING** needed to run:

```
z21-terminal-container (~1.5-2GB)
├── Python 3.10 runtime
├── FastAPI + WebSocket
├── OpenCV, NumPy, Ultralytics YOLO
├── Frontend React (HTML/CSS/JS già buildato)
├── YOLO models (.engine per GPU, .onnx/.pt fallback)
├── Configurazioni default (config.json)
└── Database SQLite (creato vuoto al primo run)
```

**What is NOT needed on the host**:
- ❌ Python
- ❌ Node.js
- ❌ venv
- ❌ npm/node_modules
- ❌ YOLO models
- ❌ Source code

**Only Docker Desktop** = Everything else is in the container!

### Distribution Workflow

#### 1. **Development** (local Mac/PC)
```bash
# Sviluppo normale
git checkout develop
# ... modifica codice ...
git add .
git commit -m "feat: nuova feature"
git push origin develop
```

#### 2. **Build Container** (Mac)
```bash
# Dalla radice del repo
docker build -f test/docker/Dockerfile.pc -t rizal72/z21-terminal:v1.0.0 .

# Test locale
docker run --rm -p 8000:8000 rizal72/z21-terminal:v1.0.0
curl http://localhost:8000/api/status
```

#### 3. **Push to Docker Hub** (Mac)
```bash
# Login (prima volta)
docker login

# Push versionato
docker push rizal72/z21-terminal:v1.0.0

# Push latest (stabile)
docker tag rizal72/z21-terminal:v1.0.0 rizal72/z21-terminal:latest
docker push rizal72/z21-terminal:latest
```

#### 4. **User Deploy** (Any PC)
```bash
# Utente installa Docker Desktop (una tantum)

# Poi UN SOLO comando:
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  --restart unless-stopped \
  rizal72/z21-terminal:latest

# Finito! App funziona su http://localhost:8000
```

### Versioning Strategy

**Tag Docker Hub**:
```bash
latest          # Versione stabile più recente
v1.0.0          # Release major (features importanti)
v1.0.1          # Release patch (bugfix)
v1.1.0          # Release minor (nuove features backward compat)
develop         # Build da branch develop (testing)
```

**When to tag**:
- `vX.Y.Z` → When you merge `develop` → `main` (stable release)
- `latest` → Updated only with stable tags (NOT develop)
- `develop` → Automatic build from CI/CD for testing

### Update for the End User

```bash
# Utente controlla aggiornamenti
docker pull rizal72/z21-terminal:latest

# Se disponibile nuova versione
docker stop z21-terminal
docker rm z21-terminal
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  --restart unless-stopped \
  rizal72/z21-terminal:latest

# Oppure con docker-compose (più semplice)
docker-compose pull
docker-compose up -d
```

### Difference: Development vs Production

| Aspect | Development (with volumes) | Production (standalone) |
|--------|-------------------------|-------------------------|
| **Where the code lives** | Host (volume mount) | Inside the container |
| **Changes** | Live reload (no rebuild) | Requires a rebuild |
| **Config** | From the host | Inside the container |
| **Target** | Development/testing | Distribution |
| **Git workflow** | direct `git pull` | `docker pull` |
| **Updates** | Easy and fast | Slower but more robust |

For z21-Terminal:
- **Development**: Use volumes for easy debugging
- **Production/Distribution**: Standalone container with EVERYTHING inside

### Benefits of Container Distribution

| Benefit | Description |
|-----------|-------------|
| **Zero install** | Only Docker, no Python/node/venv |
| **Zero config** | Preset config, works right away |
| **Portability** | Windows, Mac, Linux - same image |
| **Isolation** | Does not pollute the host system |
| **Updates** | `docker pull` one-command |
| **Rollback** | `docker pull v1.0.0` if problems |
| **Distribution** | Public or private Docker Hub |
| **Documentation** | Docker Hub README with instructions |

---

## 🐳 Docker All-in-One Solution (Reference Architecture)

**Target Audience**: Technical DCC hobbyists with IT skills
**Purpose**: Fully self-contained standalone container with customization options

### Complete Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  DOCKER HOST (Windows/Linux/Mac)                                            │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  Docker Volume: z21-data                                              │  │
│  │  ┌─────────────────────────────────────────────────────────────────┐  │  │
│  │  │  /var/lib/docker/volumes/z21-data/_data/                        │  │  │
│  │  │  └─ data.db                                                     │  │  │
│  │  │     ↑                                                            │  │  │
│  │  │     │ PERSISTISCE FUORI DAL CONTAINER                            │  │  │
│  │  │     │ (sopravvive a rimozione container)                         │  │  │
│  │  └─────────────────────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                    │ MOUNT                                   │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  Host Volume (opzionale): YOLO models custom                         │  │
│  │  ┌─────────────────────────────────────────────────────────────────┐  │  │
│  │  │  C:/z21-Terminal/models/ (o path equivalente)                   │  │  │
│  │  │  ├─ best_obb.engine  ← Modello custom addestrato               │  │  │
│  │  │  ├─ best_obb.onnx    ← Modello custom exportato                 │  │  │
│  │  │  └─ best_obb.pt      ← Modello custom PyTorch                  │  │  │
│  │  └─────────────────────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                    │ MOUNT (opzionale)                     │
│                                    ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  CONTAINER DOCKER: rizal72/z21-terminal:latest                       │  │
│  │                                                                       │  │
│  │  ┌────────────────────────────────────────────────────────────────┐  │  │
│  │  │  FRONTEND (/app/web/dist/)                                    │  │  │
│  │  │  ├─ index.html                                                │  │  │
│  │  │  ├─ assets/ (CSS/JS bundle)                                   │  │  │
│  │  │  └─ ... (React buildato, static files)                        │  │  │
│  │  └────────────────────────────────────────────────────────────────┘  │  │
│  │                              ▲ FastAPI serve static                  │  │
│  │                              ▼                                       │  │
│  │  ┌────────────────────────────────────────────────────────────────┐  │  │
│  │  │  BACKEND (/app/backend/)                                       │  │  │
│  │  │  ├─ main.py (FastAPI entrypoint)                              │  │  │
│  │  │  ├─ routers/ (API endpoints)                                  │  │  │
│  │  │  ├─ services/ (business logic)                                │  │  │
│  │  │  └─ websocket_handlers/ (real-time)                           │  │  │
│  │  └────────────────────────────────────────────────────────────────┘  │  │
│  │                              ▼                                       │  │
│  │  ┌────────────────────────────────────────────────────────────────┐  │  │
│  │  │  YOLO MODELS (/app/scripts/models/)                           │  │  │
│  │  │  ├─ best_obb.engine  ← Default (nell'immagine)                │  │  │
│  │  │  ├─ best_obb.onnx    ← Default (nell'immagine)                │  │  │
│  │  │  └─ best_obb.pt      ← Default (nell'immagine)                │  │  │
│  │  │          │                                                   │  │  │
│  │  │          └─ Se montato volume custom, questi vengono         │  │  │
│  │  │            SOVRASCRITTI dalla cartella dell'host              │  │  │
│  │  └────────────────────────────────────────────────────────────────┘  │  │
│  │                              ▼                                       │  │
│  │  ┌────────────────────────────────────────────────────────────────┐  │  │
│  │  │  CONFIGURAZIONE (/app/)                                        │  │  │
│  │  │  ├─ config.json (default, modificabile via mount)             │  │  │
│  │  │  └─ config.local.json (credaentials, mount obbligatorio)      │  │  │
│  │  └────────────────────────────────────────────────────────────────┘  │  │
│  │                              ▼                                       │  │
│  │  ┌────────────────────────────────────────────────────────────────┐  │  │
│  │  │  DATABASE (/app/backend/data/)                                │  │  │
│  │  │  └─ data.db  ← MOUNT da volume "z21-data"                    │  │  │
│  │  │               (persiste fuori dal container)                   │  │  │
│  │  └────────────────────────────────────────────────────────────────┘  │  │
│  │                                                                       │  │
│  │  Exposed Port: 8000 (FastAPI)                                       │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                    │                                       │
│                                    ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  HOST NETWORK                                                          │  │
│  │  Port 8000 mapped to container port 8000                               │  │
│  │  Accessibile via:                                                      │  │
│  │  - http://localhost:8000                                               │  │
│  │  - http://192.168.1.xxx:8000 (LAN)                                    │  │
│  │  - https://hostname.tailnet.ts.net (Tailscale Funnel, se configurato) │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Container Components

| Component | Path in Container | Source | Persistence |
|------------|-------------------|--------|-------------|
| **Frontend** | `/app/web/dist/` | Built into the image | ❌ No |
| **Backend** | `/app/backend/` | In the image | ❌ No |
| **YOLO Models (default)** | `/app/scripts/models/` | In the image | ❌ No |
| **YOLO Models (custom)** | `/app/scripts/models/` | Host volume (optional) | ✅ Yes |
| **Config (default)** | `/app/config.json` | In the image | ❌ No |
| **Config (local)** | `/app/config.local.json` | Host volume | ✅ Yes |
| **Database** | `/app/backend/data/data.db` | Docker volume | ✅ Yes |

### Deploy Scenarios

#### Scenario 1: Basic User (Default Models)

**User**: Wants to try z21-Terminal without any changes

```bash
# Pull immagine
docker pull rizal72/z21-terminal:latest

# Run con configurazione minima
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  --restart unless-stopped \
  rizal72/z21-terminal:latest

# Accesso
# http://localhost:8000
```

**What it includes**:
- ✅ Frontend React pre-built
- ✅ Backend FastAPI
- ✅ Pre-trained YOLO models (7 locomotives)
- ✅ Default configurations
- ❌ NO credentials (config.local.json)

**First-run configuration**:
```bash
# Copia template config
docker exec z21-terminal cat /app/config.local.json.example > /tmp/config.local.json

# Edit con le tue credenziali
nano /tmp/config.local.json

# Copia nel container
docker cp /tmp/config.local.json z21-terminal:/app/config.local.json

# Riavvia
docker restart z21-terminal
```

---

#### Scenario 2: Advanced User (Custom YOLO)

**User**: Has trained YOLO on their own locomotives

```bash
# 1. Prepara modelli custom sul host
mkdir -p ~/z21-custom/models
# Copia best_obb.engine, best_obb.onnx, best_obb.pt

# 2. Run con volume models
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  -v ~/z21-custom/models:/app/scripts/models:ro \
  -v ~/z21-custom/config.local.json:/app/config.local.json:ro \
  --restart unless-stopped \
  rizal72/z21-terminal:latest
```

**What happens**:
- The models in `~/z21-custom/models` OVERWRITE the default ones
- `:ro` = read-only for safety
- Models can be updated from the host without a rebuild

---

#### Scenario 3: Developer (YOLO Training + Deploy)

**User**: Wants to train YOLO and deploy

```bash
# STEP 1: Clone codice sorgente (per training)
git clone https://github.com/rizal72/z21-Terminal.git
cd z21-Terminal

# STEP 2: Setup ambiente training
python -m venv venv
source venv/bin/activate
pip install -r scripts/requirements.txt

# STEP 3: Addestra modello YOLO
cd scripts/utils/yolo
python train.py --epochs 100 --data locomotives.yaml

# STEP 4: Export modelli
yolo export model=runs/detect/train/weights/best.pt format=engine
yolo export model=runs/detect/train/weights/best.pt format=onnx

# STEP 5: Deploy container con modelli custom
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  -v $(pwd)/scripts/models:/app/scripts/models:ro \
  rizal72/z21-terminal:latest
```

---

### YOLO Training Workflow

#### Approach A: Training in the Container (Advanced)

```bash
# 1. Entra nel container
docker exec -it z21-terminal bash

# 2. Verifica dipendenze training (pre-installate)
pip list | grep -E "ultralytics|roboflow|torch"

# 3. Copia training data nel container
docker cp ~/yolo-training/data/ z21-terminal:/app/scripts/utils/yolo/data/

# 4. Avvia training
cd /app/scripts/utils/yolo
python train.py --epochs 100 --data locomotives.yaml

# 5. Export modelli
yolo export model=runs/detect/train/weights/best.pt format=engine
yolo export model=runs/detect/train/weights/best.pt format=onnx

# 6. Modelli salvati in /app/scripts/models/
# ma vanno persi se rimuovi il container!
```

**Pro**: Everything in the container, isolated
**Con**: Models lost if you remove the container

---

#### Approach B: Training on the Host + Volume Mount (Recommended)

```bash
# SULL'HOST (non Docker)

# 1. Clone repository
git clone https://github.com/rizal72/z21-Terminal.git
cd z21-Terminal

# 2. Setup environment
python -m venv venv
source venv/bin/activate
pip install -r scripts/requirements.txt

# 3. Training
cd scripts/utils/yolo
python train.py --epochs 100 --data locomotives.yaml

# 4. Export
yolo export model=runs/detect/train/weights/best.pt format=engine
yolo export model=runs/detect/train/weights/best.pt format=onnx
cp runs/detect/train/weights/best.pt scripts/models/best_obb.pt

# 5. Deploy con modelli custom
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  -v $(pwd)/scripts/models:/app/scripts/models:ro \
  rizal72/z21-terminal:latest
```

**Pro**: Models persist on the host, easily updated
**Con**: Requires local Python

---

### Database Management

#### Backup Database

```bash
# Backup periodico
docker cp z21-terminal:/app/backend/data/data.db \
  ~/backups/z21-terminal-$(date +%Y%m%d-%H%M).db

# Backup automatico (cron job)
0 2 * * * docker cp z21-terminal:/app/backend/data/data.db \
  ~/backups/z21-terminal-$(date +\%Y\%m\%d).db
```

#### Restore Database

```bash
# Stop container
docker stop z21-terminal

# Ripristina backup
docker cp ~/backups/z21-terminal-20260128.db \
  z21-terminal:/app/backend/data/data.db

# Riavvia
docker start z21-terminal
```

#### Migration from a Traditional Installation

```bash
# 1. Backup database attuale
cp C:/z21-Terminal/backend/data/data.db ~/data.db.backup

# 2. Avvia container (crea DB vuoto)
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  rizal72/z21-terminal:latest

# 3. Sostituisci DB vuoto con backup
docker stop z21-terminal
docker rm z21-terminal  # Volume rimane!
docker cp ~/data.db.backup \
  $(docker volume inspect z21-data -f '{{.Mountpoint}}')/data.db

# 4. Riavvia con DB migrato
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  rizal72/z21-terminal:latest
```

---

### Container Update

#### Standard Update

```bash
# 1. Pull nuova immagine
docker pull rizal72/z21-terminal:latest

# 2. Stop e rimuovi container vecchio
docker stop z21-terminal
docker rm z21-terminal

# 3. Avvia nuovo container (VOLUMI PRESERVATI!)
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  -v ~/z21-custom/models:/app/scripts/models:ro \
  rizal72/z21-terminal:latest
```

**Note**: The `z21-data` volume survives container removal!

#### Rollback to a Previous Version

```bash
# Problemi con la nuova versione? Rollback!

docker stop z21-terminal
docker rm z21-terminal
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  rizal72/z21-terminal:v1.0.0  # Versione precedente
```

---

### Docker Compose (Simplified)

```yaml
# docker-compose.yml
version: '3.8'

services:
  z21-terminal:
    image: rizal72/z21-terminal:latest
    container_name: z21-terminal
    ports:
      - "8000:8000"
    volumes:
      # Database (persistente)
      - z21-data:/app/backend/data

      # YOLO models custom (opzionale)
      - ./models:/app/scripts/models:ro

      # Config local (opzionale ma consigliato)
      - ./config.local.json:/app/config.local.json:ro

    restart: unless-stopped

    # GPU support (opzionale)
    # deploy:
    #   resources:
    #     reservations:
    #       devices:
    #         - driver: nvidia
    #           count: 1
    #           capabilities: [gpu]

volumes:
  z21-data:
    driver: local
```

```bash
# Avvio con compose
docker-compose up -d

# Aggiornamento
docker-compose pull
docker-compose up -d

# Stop
docker-compose down
```

---

### Specific Troubleshooting

#### Container does not start

```bash
# Controlla log
docker logs z21-terminal

# Container esiste ma non running?
docker ps -a

# Rimuovi e ricrea
docker rm -f z21-terminal
docker run -d --name z21-terminal -p 8000:8000 \
  -v z21-data:/app/backend/data \
  rizal72/z21-terminal:latest
```

#### Database does not persist

```bash
# Verifica volume montato
docker inspect z21-terminal | grep -A 10 Mounts

# Verifica dati nel volume
docker exec z21-terminal ls -lah /app/backend/data/

# Backup immediato se DB c'è
docker cp z21-terminal:/app/backend/data/data.db ~/emergency-backup.db
```

#### YOLO models not loaded

```bash
# Verifica modelli presenti
docker exec z21-terminal ls -lah /app/scripts/models/

# Se mount custom, verifica path host
docker inspect z21-terminal | grep models

# Test caricamento modello
docker exec z21-terminal python -c \
  "from ultralytics import YOLO; YOLO('/app/scripts/models/best_obb.pt')"
```

#### Configuration not applied

```bash
# Verifica config.local.json montato
docker exec z21-terminal cat /app/config.local.json

# Se mancante, montalo
docker run -d \
  --name z21-terminal \
  -p 8000:8000 \
  -v z21-data:/app/backend/data \
  -v ~/config.local.json:/app/config.local.json:ro \
  rizal72/z21-terminal:latest
```

---

### Technology Stack

```
┌─────────────────────────────────────────────────┐
│         Docker Container (PC)                    │
├─────────────────────────────────────────────────┤
│  React Frontend (Vite + Tailwind CSS)            │
│  FastAPI Backend + WebSocket                     │
│  YOLO Tracking (Ultralytics + TensorRT/ONNX/PT)  │
│  Python 3.10 + dipendenze                        │
└─────────────────────────────────────────────────┘
            ↓
┌─────────────────────────────────────────────────┐
│     Docker Engine (Windows/Linux)               │
│     - GPU Support (opzionale via nvidia-docker) │
│     - Network bridge (porta 8000)                │
└─────────────────────────────────────────────────┘
            ↓
┌─────────────────────────────────────────────────┐
│     Tailscale (Host)                            │
│     - HTTPS Funnel (443 → localhost:8000)        │
│     - Accessibile publicamente                   │
└─────────────────────────────────────────────────┘
```

---

## 📋 Requirements

### Hardware

| Component | Minimum | Recommended | Notes |
|------------|--------|--------------|------|
| **RAM** | 8 GB | 16 GB | For YOLO tracking |
| **GPU** | CPU only | NVIDIA CUDA 11.8+ | Optional, automatic fallback |
| **Storage** | 10 GB free | 20 GB SSD | For Docker images |
| **Network** | WiFi/Ethernet | Ethernet | For Tailscale + Z21 UDP |

### Software

#### Required
- **Docker Engine**: 20.10+ ([Install Windows](https://docs.docker.com/desktop/install/windows-install/))
- **Git**: To clone the repository
- **Tailscale**: Installed and configured on the host PC

#### Optional but Recommended
- **NVIDIA Docker Runtime**: For GPU support ([nvidia-docker](https://github.com/NVIDIA/nvidia-docker))
- **Docker Compose**: For simplified deployment

### Tailscale Configuration

The container does **NOT include Tailscale**. It uses the host:

1. **Tailscale installed on the host PC**
2. **Tailscale Funnel configured** to map HTTPS (443) → localhost:8000
3. **Container listens on 0.0.0.0:8000** (not localhost!)

```bash
# Verifica configurazione Tailscale
tailscale status
tailscale funnel status
```

**Access**:
```
https://hostname.tailXXXXXX.ts.net/     # Automatico, senza porta
```

---

## 🐳 Docker Image Design

### Base Image: `python:3.10-slim`

**Why this choice?**

| Factor | `python:3.10-slim` | Alternatives |
|---------|-------------------|-------------|
| **Size** | ✅ 125 MB | `python:3.10` = 1GB, `alpine` = 50MB |
| **Compatibility** | ✅ Debian (apt packages) | Alpine = musl (OpenCV problems) |
| **Python 3.10** | ✅ Matches the dev environment | |
| **GPU Support** | ✅ Installs CUDA afterwards | `nvidia/cuda` = 4GB+ |
| **YOLO Fallbacks** | ✅ .onnx/.pt work | |

### Alternatives Analyzed

❌ **`python:3.10-alpine`** (~50 MB)
- Problems: musl libc incompatible with Python wheels (OpenCV, YOLO)
- Manual compilation required

❌ **`python:3.10`** (Debian full, ~1 GB)
- Problems: 800MB more for nothing

❌ **`nvidia/cuda:12.0-runtime-ubuntu22.04`** (~4 GB)
- Problems: GPU only, no CPU fallback, too specific

✅ **`python:3.10-slim`** (125 MB)
- **Sweet spot**: Lightweight + Compatible + Flexible

### Optional GPU Support

**Same image, two modes:**

```bash
# Senza GPU (CPU-only)
docker run -p 8000:8000 z21-terminal:pc

# Con GPU (CUDA)
docker run --gpus all -p 8000:8000 z21-terminal:pc
```

**YOLO Model Priority** (automatic):
1. **best_obb.engine** (TensorRT) → If an NVIDIA GPU is present
2. **best_obb.onnx** (ONNX) → CPU-only (fallback)
3. **best_obb.pt** (PyTorch) → CPU-only (final fallback)

### Network Configuration

```dockerfile
# Container ascolta su tutte le interfacce
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Why `0.0.0.0`?**
- `localhost` = loopback only, Tailscale does not see it
- `0.0.0.0` = all interfaces, Tailscale sees it

**Port mapping**:
```bash
docker run -p 8000:8000 z21-terminal:pc
# Host:8000 → Container:8000
# Tailscale: 443 → Host:8000 → Container:8000
```

---

## 🚀 Quick Start

### Step 1: Build Docker Image

```bash
# SUL MAC
git add .
git commit -m "feat: aggiungi Docker per PC"
git push origin develop

# SUL PC (via SSH o diretto)
git pull origin develop
cd C:/z21-Terminal

# Build immagine
docker build -f test/docker/Dockerfile.pc -t z21-terminal:pc .
```

**Build time**: ~5-10 minutes

### Step 2: Run Container

```bash
# Con GPU (se disponibile)
docker run --gpus all -d \
  --name z21-terminal \
  -v C:/z21-Terminal/config.local.json:/app/config.local.json:ro \
  -v z21-data:/app/backend/data \
  --restart unless-stopped \
  z21-terminal:pc

# Senza GPU (CPU-only)
docker run -d \
  --name z21-terminal \
  -v C:/z21-Terminal/config.local.json:/app/config.local.json:ro \
  -v z21-data:/app/backend/data \
  --restart unless-stopped \
  z21-terminal:pc
```

### Step 3: Verify It Works

```bash
# Controlla log
docker logs -f z21-terminal

# Verifica health
curl http://localhost:8000/api/status

# Accesso via Tailscale (HTTPS, senza porta)
# https://hostname.tailXXXXXX.ts.net/
```

✅ **Done!** z21-Terminal is now running in Docker.

---

## 📊 Container Architecture

### Dockerfile Structure

```dockerfile
# 1. Base image leggera
FROM python:3.10-slim

# 2. System dependencies (Node.js, OpenCV)
RUN apt-get update && apt-get install -y ...

# 3. Python dependencies dai requirements.txt esistenti
COPY backend/requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/backend-requirements.txt

COPY scripts/requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/scripts-requirements.txt

# 4. Copia codice esistente
WORKDIR /app
COPY backend/ ./backend/
COPY scripts/ ./scripts/
COPY web/ ./web/
COPY config.json ./

# 5. Build frontend
RUN cd web && npm ci && npm run build

# 6. Copia YOLO models (.engine, .onnx, .pt)
COPY scripts/models/best_obb.engine ./scripts/models/ || true
COPY scripts/models/best_obb.onnx ./scripts/models/ || true
COPY scripts/models/best_obb.pt ./scripts/models/ || true

# 7. Configurazione
EXPOSE 8000

# 8. Entry point
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### What the Dockerfile Does

**Does NOT recreate** z21-Terminal from scratch. It only:

1. ✅ Installs Node.js (for the frontend build)
2. ✅ Installs Python deps from the existing requirements.txt
3. ✅ Copies the existing code (backend, scripts, web, config)
4. ✅ Builds the frontend (React + Vite + Tailwind CSS)
5. ✅ Copies the YOLO models (.engine, .onnx, .pt)

**Does NOT**:
- ❌ Install PyTorch CUDA (if present on the PC, nvidia-docker handles it)
- ❌ Configure Tailscale (handled by the host)
- ❌ Train the YOLO model (already ready)

---

## ⚙️ Tailscale Configuration

### How It Works

```
Internet (HTTPS)
    ↓ 443
Tailscale Cloud (Funnel)
    ↓ 443
Tailscale Client (Host PC)
    ↓ 443 → localhost:8000
Docker Port Forward
    ↓ 8000:8000
Container (FastAPI)
    ↓ 8000
z21-Terminal
```

### Setup Requirements

1. **Tailscale installed on the host PC**
2. **Tailscale Funnel enabled** for port 8000
3. **Container configured to listen on 0.0.0.0:8000**

### Verifying the Configuration

```bash
# Verifica Tailscale status
tailscale status

# Verifica Funnel status
tailscale funnel status

# Verifica porta 8000 accessibile
curl http://localhost:8000/api/status

# Verifica HTTPS accessibile
curl https://hostname.tailXXXXXX.ts.net/api/status
```

### Public Access

```bash
# Funzionamento attuale (senza Docker)
https://hostname.tailXXXXXX.ts.net/

# Con Docker - STESSO ACCESSO
https://hostname.tailXXXXXX.ts.net/

# Nessuna differenza per l'utente finale!
```

---

## 🔧 Container Management

### Useful Commands

```bash
# Avvia container
docker start z21-terminal

# Stop container
docker stop z21-terminal

# Riavvia container
docker restart z21-terminal

# Vedi log
docker logs -f z21-terminal

# Entra nel container (debug)
docker exec -it z21-terminal bash

# Rimuovi container
docker rm -f z21-terminal

# Rimuovi immagine
docker rmi z21-terminal:pc
```

### Container Update

```bash
# 1. Stop e rimuovi container vecchio
docker stop z21-terminal
docker rm z21-terminal

# 2. Pull nuovo codice
git pull origin develop

# 3. Ricostruisci immagine
docker build -f test/docker/Dockerfile.pc -t z21-terminal:pc .

# 4. Avvia nuovo container
docker run --gpus all -d \
  --name z21-terminal \
  -v C:/z21-Terminal/config.local.json:/app/config.local.json:ro \
  -v z21-data:/app/backend/data \
  --restart unless-stopped \
  z21-terminal:pc
```

### Data Persistence

```bash
# Volumes per persistenza dati
-v z21-data:/app/backend/data              # Database SQLite
-v C:/z21-Terminal/config.local.json:...   # Configurazione (read-only)

# I dati persistono anche se rimuovi il container
docker rm z21-terminal  # Dati VOLUMI rimangono
```

---

## 📈 Performance and Optimizations

### GPU vs CPU

| Configuration | YOLO FPS | RAM Usage | Setup |
|----------------|----------|-----------|-------|
| **GPU NVIDIA** (TensorRT) | 80-120 | ~1.5 GB | Requires nvidia-docker |
| **CPU only** (ONNX) | 10-15 | ~2.0 GB | Works right away |
| **CPU only** (PyTorch) | 5-10 | ~2.5 GB | Final fallback |

### RAM Requirements

Based on memory tests:

| Component | Min RAM | Max RAM |
|------------|---------|---------|
| Python runtime | 50 MB | 100 MB |
| FastAPI + WebSocket | 100 MB | 200 MB |
| YOLO (CPU) | 600 MB | 900 MB |
| YOLO (GPU) | 400 MB | 600 MB |
| SQLite database | 10 MB | 50 MB |
| MJPEG video feed | 50 MB | 100 MB |
| **TOTAL (CPU)** | **~1.5 GB** | **~2.5 GB** |
| **TOTAL (GPU)** | **~1.0 GB** | **~1.8 GB** |

**Windows PC verdict**: ✅ **More than adequate** (probably 16-32 GB RAM)

---

## 🐛 Troubleshooting

### Container does not start

```bash
# Controlla log
docker logs z21-terminal

# Verifica Docker attivo
docker ps
docker ps -a  # Vedi anche container stoppati
```

### Port 8000 already in use

```bash
# Verifica cosa usa la porta 8000
netstat -ano | findstr :8000  # Windows
netstat -tulpn | grep 8000    # Linux

# Stop o cambia porta
docker run -p 8001:8000 z21-terminal:pc
```

### Tailscale does not reach the container

```bash
# Verifica container ascolta su 0.0.0.0 (non localhost)
docker exec z21-terminal netstat -tulpn | grep 8000

# Verifica port forwarding
docker port z21-terminal

# Verifica Tailscale Funnel
tailscale funnel status
```

### GPU not detected in the container

```bash
# Verifica nvidia-docker installato
docker run --rm --gpus all nvidia/cuda:12.0-base-ubuntu22.04 nvidia-smi

# Verifica container ha accesso GPU
docker exec z21-terminal nvidia-smi

# Verifica PyTorch vede GPU
docker exec z21-terminal python -c "import torch; print(torch.cuda.is_available())"
```

### YOLO slow (CPU mode)

```bash
# Controlla quale modello sta usando
docker exec z21-terminal ls -lah /app/scripts/models/

# Se .engine manca, verifica GPU disponibile
# Se GPU mancante, YOLO userà .onnx o .pt (più lento)
```

### Frontend does not load

```bash
# Verifica build frontend completato
docker exec z21-terminal ls -lah /app/web/dist/

# Se vuoto, ricostruisci immagine
docker build -f test/docker/Dockerfile.pc --no-cache -t z21-terminal:pc .
```

### Database does not persist

```bash
# Verifica volumes montati
docker inspect z21-terminal | grep -A 10 Mounts

# Backup database prima di upgrade
docker cp z21-terminal:/app/backend/data/data.db ./data.db.backup
```

---

## 🔒 Security

### Read-Only Config

```bash
# Monta config.local.json in read-only
-v C:/z21-Terminal/config.local.json:/app/config.local.json:ro
```

### Do not expose unnecessary ports

```bash
# Esponi SOLO la porta 8000
-p 8000:8000

# NON usare -p 80:8000 (evita conflitti)
# NON usare --network host (evita conflitti con host)
```

### Isolated persistent volume

```bash
# Crea volume dedicato per database
docker volume create z21-data
-v z21-data:/app/backend/data
```

### Container Restart Policy

```bash
# Riavvia automatico se crasha
--restart unless-stopped

# Oppure sempre
--restart always
```

---

## 📚 Related Documentation

### Deployment
- **[test/docker/README_PC_DOCKER.md](../test/docker/README_PC_DOCKER.md)** - Detailed Dockerfile, docker-compose, troubleshooting

### Testing
- **[test/README.md](../test/README.md)** - Complete test suite
- **[test/memory/README_MEMORY.md](../test/memory/README_MEMORY.md)** - Memory testing for hardware requirements

### Computer Vision
- **[TENSORRT_OPTIMIZATION.md](./TENSORRT_OPTIMIZATION.md)** - TensorRT export workflow
- **[COMPUTER_VISION.md](./COMPUTER_VISION.md)** - YOLO training and tuning

### Other
- **[JETSON_DEPLOYMENT.md](./JETSON_DEPLOYMENT.md)** - Deployment on NVIDIA Jetson Orin Nano
- **[CHROME_DEVTOOLS_OPTIMIZATION.md](./CHROME_DEVTOOLS_OPTIMIZATION.md)** - Chrome DevTools MCP for testing

---

## 🔄 Migration from a Traditional Installation

### Before (Without Docker)
```
C:/z21-Terminal/
├── backend/           # Codice backend
├── scripts/           # YOLO scripts
├── web/               # Frontend
├── venv/              # Python virtual env
├── node_modules/      # Node dependencies
└── backend/data/      # Database
```

### After (With Docker)
```
C:/z21-Terminal/       # Solo codice sorgente
Docker volumes:
├── z21-data/          # Database (persiste fuori container)
Docker images:
└── z21-terminal:pc    # Tutto il resto (backend + frontend + deps)
```

### Migration Benefits

| Aspect | Without Docker | With Docker |
|--------|--------------|------------|
| **Setup** | Install Python, Node, deps | `docker run` |
| **Isolation** | Possible conflicts | Zero conflicts |
| **Cleanup** | Manual | `docker rm` |
| **Portability** | Hard-coded on the PC | Runs anywhere |
| **Updates** | Manual | Image rebuild |
| **Frees the PC** | App uses resources | Background container |

### Migration Steps

```bash
# 1. Backup database attuale
cp C:/z21-Terminal/backend/data/data.db ./data.db.backup

# 2. Stop installazione tradizionale
# (Ferma qualsiasi processo z21 running)

# 3. Build Docker image
docker build -f test/docker/Dockerfile.pc -t z21-terminal:pc .

# 4. Avvia container con database backup
docker run --gpus all -d \
  --name z21-terminal \
  -v C:/z21-Terminal/config.local.json:/app/config.local.json:ro \
  -v z21-data:/app/backend/data \
  z21-terminal:pc

# 5. Ripristina database nel volume
docker cp ./data.db.backup z21-terminal:/app/backend/data/data.db

# 6. Verifica funzionamento
docker logs -f z21-terminal
curl http://localhost:8000/api/status
```

---

## ⚠️ Important Notes

1. **PyTorch CUDA**: If you use a GPU, install nvidia-docker on the host, NOT in the container
2. **Tailscale**: Handled by the host, NOT in the container
3. **YOLO Models**: .engine/.onnx/.pt copied from the host, automatic fallback
4. **Network**: Container uses `0.0.0.0:8000` for Tailscale Funnel
5. **Persistence**: Database in a Docker volume, not lost if you remove the container
6. **Optional GPU**: Same image works with or without a GPU
7. **Use `git add .`**: Always, do not specify single paths

---

## 🚀 Next Steps

1. **Create Dockerfile.pc**: `test/docker/Dockerfile.pc`
2. **Create docker-compose.pc.yml**: For simplified deployment
3. **Test on the PC**: Build and run locally
4. **Verify Tailscale**: HTTPS access works
5. **Production Deploy**: Replace the traditional installation
