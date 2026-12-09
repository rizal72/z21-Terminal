Historical, kept as a record. Not current.

# Jetson Orin Nano Deployment - z21-Terminal

**Version**: 1.0.0
**Last Updated**: 2026-01-28
**Purpose**: Deploy z21-Terminal as a standalone Docker container on NVIDIA Jetson Orin Nano

---

## 🎯 Overview

This guide explains how to deploy z21-Terminal on **NVIDIA Jetson Orin Nano** via a Docker container. The goal is to create a **standalone, optimized and reproducible** environment that can run anywhere.

### Why Docker?

| Advantage | Description |
|-----------|-------------|
| **Portability** | Runs anywhere (Linux, Mac, Jetson) with no manual setup |
| **CUDA Optimization** | PyTorch + TensorRT already configured in the L4T image |
| **Isolation** | Zero conflicts with other applications |
| **Updates** | Easy rollback, automatic deploys |

### Technology Stack

```
┌─────────────────────────────────────────────────┐
│         Docker Container (Jetson)                │
├─────────────────────────────────────────────────┤
│  React Frontend (Vite + Tailwind CSS)            │
│  FastAPI Backend + WebSocket                     │
│  YOLO Tracking (Ultralytics + TensorRT)          │
│  PyTorch + CUDA + cuDNN (da L4T image)           │
└─────────────────────────────────────────────────┘
            ↓
┌─────────────────────────────────────────────────┐
│     NVIDIA Jetson Orin Nano (8GB RAM)           │
│     - Ubuntu 20.04 LTS (JetPack 5.1+)            │
│     - GPU Ampere 1024 cores                      │
│     - TensorRT 8.5                               │
└─────────────────────────────────────────────────┘
```

---

## 📋 Hardware Prerequisites

### Recommended Jetson Orin Nano

| Model | RAM | YOLO FPS | Verdict |
|---------|-----|----------|----------|
| **8GB** | 8 GB | 60-90 | ✅ **Recommended** |
| **4GB** | 4 GB | 50-70 | ⚠️ Tight margins |

### Other Components

- **microSD card**: 32GB+ (Class 10) or NVMe SSD
- **Power supply**: original NVIDIA (required for MAX performance)
- **Network**: WiFi or Ethernet (for Z21 communication)
- **Camera**: RTSP IP camera (e.g. Tapo C100)

---

## 🚀 Quick Start (3 Step)

### Step 1: Resource Assessment 📊

Before deploying, check whether the Jetson has enough resources.

```bash
# SUL MAC
git add .
git commit -m "docs: aggiungi guide deployment Jetson"
git push origin develop

# SUL PC (via SSH)
ssh user@hostname "cd C:/z21-Terminal && git pull"
ssh user@hostname "cd C:/z21-Terminal/test/memory && ./run_full_memory_test.sh --duration 10"

# Analizza risultati
ssh user@hostname "cat C:/z21-Terminal/test/memory/results/summary_report_*.md"
```

**Expected result** (for Jetson 8GB):
- Backend RAM: ~1.5 GB
- VRAM TensorRT: ~1 GB
- **Total**: < 3 GB (✅ Sufficient)

> **Full documentation**: [test/memory/README_MEMORY.md](../../test/memory/README_MEMORY.md)

---

### Step 2: Build Docker Image 🐳

```bash
# SUL MAC
# 1. Commit e push codice
git add .
git commit -m "feat: prepara deployment Jetson"
git push origin develop

# SUL JETSON (via SSH)
# 2. Clone repository (prima volta solo)
ssh jetson@jetson-orin-nano
git clone https://github.com/rizal72/z21-Terminal.git
cd z21-terminal
git checkout develop

# 3. Configurazione
cp config.local.json.example config.local.json
nano config.local.json  # Inserisci credenziali camera RTSP

# 4. Build Docker image
docker build -f test/docker/Dockerfile.jetson -t z21-terminal:jetson .
```

**Build time**: ~10-15 minutes

> **Detailed Docker documentation**: [test/docker/README_JETSON_DOCKER.md](../../test/docker/README_JETSON_DOCKER.md)

---

### Step 3: Deploy & Run ▶️

```bash
# SUL JETSON
# 1. Avvia container con Docker Compose
docker-compose -f test/docker/docker-compose.jetson.yml up -d

# 2. Controlla log
docker-compose -f test/docker/docker-compose.jetson.yml logs -f

# 3. Verifica health
curl http://localhost:8000/api/status

# 4. Apri dashboard
# Dal Jetson: http://localhost:8000
# Da altro device: http://<JETSON_IP>:8000
```

✅ **Done!** z21-Terminal is now running on the Jetson.

---

## 📊 Docker Architecture

### Base Image: NVIDIA L4T-PyTorch

```dockerfile
FROM nvcr.io/nvidia/l4t-pytorch:r36.2.0-pth2.1-py3
```

**Already includes**:
- ✅ Python 3.10
- ✅ PyTorch 2.1 (ARM64 + GPU)
- ✅ CUDA 11.4
- ✅ cuDNN 8.6
- ✅ TensorRT 8.5

**NOT installed** (because already present):
- ❌ PyTorch (already in the L4T image)
- ❌ CUDA toolkit (already configured)
- ❌ TensorRT (already included)

### What the Dockerfile Does

The Dockerfile **does NOT rebuild** z21-Terminal from scratch. It only:

1. Install **Node.js** (for the frontend build)
2. Install **Python deps** from the existing requirements.txt:
   - `backend/requirements.txt` (FastAPI, uvicorn, websockets)
   - `scripts/requirements.txt` (ultralytics, opencv)
3. **Copy existing code** (backend, scripts, web, config)
4. **Build the frontend** (React + Vite + Tailwind CSS)
5. **Copy YOLO models** (.engine, .onnx, .pt)

### YOLO Model Priority

z21-Terminal uses the models in this order:

1. **best_obb.engine** (TensorRT) - PRIMARY, compiled for the specific GPU
2. **best_obb.onnx** (ONNX) - Fallback if .engine is not available
3. **best_obb.pt** (PyTorch) - Final fallback for export

If `.engine` is NOT present for the Jetson GPU:
- yolo_tracker.py will compile it automatically on first start
- Compilation time: ~5-10 minutes (first time only)
- The file persists in `scripts/models/`

---

## ⚙️ Jetson Optimizations

### 1. Power Mode (NVP Model)

The container automatically sets **MAX performance** mode:

```bash
# In docker-entrypoint.sh
sudo nvpmodel -m 0  # MAX performance mode (15W-20W)
sudo jetson_clocks  # Massimizza CPU/GPU/EMC clocks
```

### 2. Swap File

Adding swap is recommended to avoid OOM:

```bash
# Crea 4GB swap file
sudo fallocate -l 4G /mnt/4GB.swap
sudo chmod 600 /mnt/4GB.swap
sudo mkswap /mnt/4GB.swap
sudo swapon /mnt/4GB.swap

# Rendi permanente
echo '/mnt/4GB.swap none swap sw 0 0' | sudo tee -a /etc/fstab
```

### 3. Network Mode

Use `network_mode: host` for Z21 UDP communication:

```yaml
# In docker-compose.jetson.yml
network_mode: host  # Necessario per Z21 UDP broadcast
```

---

## 📈 Expected Performance

| Configuration | YOLO FPS | RAM Usage | VRAM Usage | Notes |
|----------------|----------|-----------|------------|------|
| Jetson Orin Nano 8GB (MAX performance) | 60-90 | ~1.5 GB | ~1 GB | ✅ Recommended |
| Jetson Orin Nano 4GB (MAX performance) | 50-70 | ~2.5 GB | ~1 GB | ⚠️ Tight margins |
| Jetson Orin Nano 8GB (15W mode) | 40-60 | ~1.2 GB | ~800 MB | ✅ Good trade-off |

### Minimum Requirements

Based on memory tests run on a Windows PC:

| Component | Min RAM | Max RAM | Notes |
|------------|---------|---------|------|
| Ubuntu 20.04 (base) | 500 MB | 800 MB | |
| Python runtime | 50 MB | 100 MB | |
| FastAPI + WebSocket | 100 MB | 200 MB | |
| YOLOv8 OBB (TensorRT) | 400 MB | 600 MB | |
| SQLite database | 10 MB | 50 MB | |
| MJPEG video feed | 50 MB | 100 MB | |
| System buffer | 500 MB | 1000 MB | |
| **TOTAL (Min)** | **1.6 GB** | **2.8 GB** | |
| **TOTAL (Recommended)** | **2.5 GB** | **4 GB** | |

**Verdict Jetson Orin Nano 8GB**: ✅ **More than adequate** (5.2 GB margin)

---

## 🔧 Troubleshooting

### Container does not start

```bash
# Controlla log
docker logs z21-terminal-jetson

# Verifica GPU accessibile
docker run --rm --gpus all nvcr.io/nvidia/l4t-pytorch:r36.2.0-pth2.1-py3 nvidia-smi
```

### Out of Memory (OOM)

```bash
# Controlla RAM libera
free -h

# Controlla swap
swapon --show

# Aumenta swap (vedi sezione 2 sopra)
```

### YOLO slow on CPU

```bash
# Verifica che TensorRT stia usando GPU
docker exec z21-terminal-jetson nvidia-smi

# Controlla log per errori TensorRT
docker logs z21-terminal-jetson | grep -i tensorrt

# Verifica che .engine sia stato generato
docker exec z21-terminal-jetson ls -lah /app/scripts/models/
```

### Frontend does not load

```bash
# Verifica che il build sia andato a buon fine
docker exec z21-terminal-jetson ls -lah /app/web/dist/

# Se non presente, ricostruisci immagine
docker-compose -f test/docker/docker-compose.jetson.yml build --no-cache
```

### Z21 Not Reachable

```bash
# Verifica network mode (deve essere "host")
docker inspect z21-terminal-jetson | grep NetworkMode

# Verifica che Z21 sia raggiungibile dal Jetson
ping 192.168.1.111

# Test UDP communication
nc -u -z 192.168.1.111 21105
```

---

## 🔄 Updating the Container

```bash
# SUL MAC (sviluppo)
# 1. Commit e push modifiche
git add .
git commit -m "feat: aggiornamento codice"
git push origin develop

# SUL JETSON via SSH
# 2. Pull ultime modifiche
ssh jetson@jetson-orin-nano "cd /home/jetson/z21-terminal && git pull"

# 3. Ricostruisci e riavvia container
ssh jetson@jetson-orin-nano "cd /home/jetson/z21-terminal && docker-compose -f test/docker/docker-compose.jetson.yml down"
ssh jetson@jetson-orin-nano "cd /home/jetson/z21-terminal && docker-compose -f test/docker/docker-compose.jetson.yml build --no-cache"
ssh jetson@jetson-orin-nano "cd /home/jetson/z21-terminal && docker-compose -f test/docker/docker-compose.jetson.yml up -d"
```

---

## 🔒 Security

### Do not mount config.local.json as writable

```yaml
# In docker-compose.jetson.yml
volumes:
  - ./config.local.json:/app/config.local.json:ro  # Read-only!
```

### Limit resources if needed (4GB model)

```yaml
deploy:
  resources:
    limits:
      memory: 3.5G
```

### Persistent volume for the database

```yaml
volumes:
  z21-data:  # Database SQLite persiste
```

---

## 📚 Related Documentation

### Deployment
- **[Docker Jetson in Detail](../../test/docker/README_JETSON_DOCKER.md)** - Dockerfile, docker-compose, troubleshooting
- **[Test Suite](../../test/README.md)** - Memory and performance testing

### Computer Vision
- **[TensorRT Optimization](./TENSORRT_OPTIMIZATION.md)** - TensorRT export workflow
- **[Computer Vision](./COMPUTER_VISION.md)** - YOLO training and tuning
- **[YOLO Model Priority](../../test/docker/README_JETSON_DOCKER.md#2-tensorrt-engine)** - .engine → .onnx → .pt

### Other
- **[Chrome DevTools Optimization](./CHROME_DEVTOOLS_OPTIMIZATION.md)** - MCP server for frontend testing
- **[Backend Architecture](archive/REFACTOR_PLAN.md)** - Modular architecture design

---

## 🔗 External Resources

- [NVIDIA NGC L4T PyTorch](https://catalog.ngc.nvidia.com/orgs/nvidia/containers/l4t-pytorch)
- [Jetson Orin Nano Technical Overview](https://developer.nvidia.com/embedded/jetson-orin-nano)
- [TensorRT Documentation](https://docs.nvidia.com/deeplearning/tensorrt/)
- [Docker on Jetson](https://developer.nvidia.com/embedded/learn/tutorials/v/sensor-docker-camera)

---

## ⚠️ Important Notes

1. **PyTorch is already included** in the L4T image - do NOT reinstall it
2. **The TensorRT .engine** is specific to each GPU - it is generated on the Jetson
3. **Always use `git add .`** - do not specify single paths
4. **Network mode host** is required for Z21 UDP broadcast
5. **MAX power mode** is recommended for optimal YOLO performance
6. **Memory testing** is an assessment tool, not the final goal
