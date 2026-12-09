# Jetson Orin Nano Docker Deployment - z21-Terminal

**Version**: 1.0.0
**Last Updated**: 2026-01-28
**Purpose**: Dockerize the existing z21-Terminal environment for Jetson Orin Nano

---

## Overview

This guide explains how to **dockerize z21-Terminal** for deployment on Jetson Orin Nano. The project is already complete and working on Mac/PC - here we focus ONLY on:

1. **CUDA/Jetson optimization** (not a setup from scratch)
2. **TensorRT integration** for YOLO
3. **Docker best practices** for embedded environments

## Prerequisites

### Hardware
- **Jetson Orin Nano** (8GB recommended, 4GB possible)
- 32GB+ microSD card (Class 10)
- Original NVIDIA power supply

### Software on Jetson
- **JetPack SDK** 5.1+ (includes Ubuntu 20.04 LTS)
- **Docker Engine** (already included in JetPack)
- **Docker Compose** (optional but recommended)

```bash
# Verifica installazione Docker
docker --version
docker-compose --version
```

## Quick Start

### 1. Deploy the Code on the Jetson

```bash
# SUL MAC (sviluppo)
# 1. Commit e push tutto su GitHub
git add .
git commit -m "feat: aggiorna per deployment Jetson"
git push origin develop

# SUL JETSON via SSH
# 2. Clone o pull del repository
ssh jetson@jetson-orin-nano
cd /home/jetson/z21-terminal
git pull origin develop

# Se è la prima volta:
# git clone https://github.com/rizal72/z21-Terminal.git
# cd z21-terminal
```

### 2. Configuration

```bash
# Sul Jetson (gia connessi via SSH)
cd /home/jetson/z21-terminal

# Crea config.local.json con credenziali camera
cp config.local.json.example config.local.json
nano config.local.json  # Inserisci username/password camera RTSP
```

### 3. Build Docker Image

```bash
# Opzione A: Dockerfile diretto
docker build -f test/docker/Dockerfile.jetson -t z21-terminal:jetson .

# Opzione B: Docker Compose (consigliato)
docker-compose -f test/docker/docker-compose.jetson.yml build
```

**Note**: It takes about 10-15 minutes to:
- Install Node.js and the Python dependencies
- Build the React frontend
- Prepare the YOLO environment

### 4. Container Start

```bash
# Opzione A: Docker run
docker run --gpus all -p 8000:8000 --network host \
  -v $(pwd)/config.local.json:/app/config.local.json \
  -v z21-data:/app/backend/data \
  --name z21-terminal \
  z21-terminal:jetson

# Opzione B: Docker Compose (consigliato)
docker-compose -f test/docker/docker-compose.jetson.yml up -d
```

### 5. Checking It Works

```bash
# Controlla log
docker-compose -f test/docker/docker-compose.jetson.yml logs -f

# Verifica health
curl http://localhost:8000/api/status

# Apri dashboard
# Dal Jetson: http://localhost:8000
# Da altro device: http://<JETSON_IP>:8000
```

## What the Dockerfile Does

The Dockerfile does **NOT recreate** z21-Terminal from scratch. It only:

1. **Starts from L4T-PyTorch** (PyTorch + CUDA + TensorRT already included)
2. **Installs Node.js** for the frontend build
3. **Installs the Python deps** from the existing requirements.txt files:
   - `backend/requirements.txt` (FastAPI, uvicorn, websockets)
   - `scripts/requirements.txt` (ultralytics, opencv)
4. **Copies the existing code** (backend, scripts, web, config)
5. **Builds the frontend** (React + Vite + Tailwind CSS)
6. **Copies the YOLO models** (existing .pt and .onnx)

**It does NOT** (because it is not needed):
- Install PyTorch (already in the L4T image)
- Configure CUDA (already configured)
- Train the YOLO model (best_obb.pt is already ready)
- Create the project from scratch (already existing)

## Jetson Optimizations

### 1. Power Mode (NVP Model)

The container sets MAX performance mode automatically:

```bash
# Nel docker-entrypoint.sh
sudo nvpmodel -m 0  # MAX performance mode (15W-20W)
sudo jetson_clocks  # Massimizza CPU/GPU/EMC clocks
```

### 2. TensorRT Engine

The TensorRT file (`.engine`) is **specific to each GPU**.

**Model priority in z21-Terminal**:
1. **best_obb.engine** (TensorRT) - PRIMARY, compiled for the specific GPU
2. **best_obb.onnx** (ONNX) - Fallback if .engine is not available
3. **best_obb.pt** (PyTorch) - Final fallback for export

**Automatic workflow**:
1. On the first start, yolo_tracker.py looks for `best_obb.engine` for the current GPU
2. If it is missing (or for a different GPU), it compiles it automatically from the first available one (.onnx → .pt)
3. Compilation time: **5-10 minutes** (only on the first start)
4. The `.engine` file is saved in `scripts/models/` and persists

**Note**: We do not precompile `.engine` in the Docker build because:
- The build could run on Mac (x86_64) and the Jetson is ARM64
- The engine is specific to each GPU (Orin Nano has a different GPU than Orin NX, etc.)
- yolo_tracker.py already has the automatic compilation logic

### 3. Swap File

The Jetson has limited RAM. Adding swap is recommended:

```bash
# Crea 4GB swap file
sudo fallocate -l 4G /mnt/4GB.swap
sudo chmod 600 /mnt/4GB.swap
sudo mkswap /mnt/4GB.swap
sudo swapon /mnt/4GB.swap

# Rendi permanente
echo '/mnt/4GB.swap none swap sw 0 0' | sudo tee -a /etc/fstab
```

## Troubleshooting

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

# Aumenta swap (vedi sezione 3 sopra)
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

## Updating the Container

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

## Expected Performance

| Configuration | YOLO FPS | RAM Usage | VRAM Usage | Notes |
|----------------|----------|-----------|------------|------|
| Jetson Orin Nano 8GB (MAX performance) | 60-90 | ~1.5 GB | ~1 GB | Recommended |
| Jetson Orin Nano 4GB (MAX performance) | 50-70 | ~2.5 GB | ~1 GB | Reduced margins |
| Jetson Orin Nano 8GB (15W mode) | 40-60 | ~1.2 GB | ~800 MB | Good compromise |

## Security

### Do not mount config.local.json as writable

```yaml
# In docker-compose.jetson.yml
volumes:
  - ./config.local.json:/app/config.local.json:ro  # Read-only!
```

### Use the host network for Z21 UDP

```yaml
# Z21 protocol usa UDP broadcast
network_mode: host  # Necessario per Z21 communication
```

### Limit resources if needed (4GB model)

```yaml
deploy:
  resources:
    limits:
      memory: 3.5G
```

## Related Documentation

- **[Docker Performance](../docs/DOCKER_PERFORMANCE.md)** - Advanced Docker optimizations
- **[TensorRT Optimization](../docs/TENSORRT_OPTIMIZATION.md)** - TensorRT export workflow
- **[Computer Vision](../docs/COMPUTER_VISION.md)** - YOLO training and tuning
- **[Test Suite](../test/README.md)** - Memory and performance testing

## External Resources

- [NVIDIA NGC L4T PyTorch](https://catalog.ngc.nvidia.com/orgs/nvidia/containers/l4t-pytorch)
- [Jetson Orin Nano Technical Overview](https://developer.nvidia.com/embedded/jetson-orin-nano)
- [TensorRT Documentation](https://docs.nvidia.com/deeplearning/tensorrt/)
- [Docker on Jetson](https://developer.nvidia.com/embedded/learn/tutorials/v/sensor-docker-camera)

## Important Notes

1. **PyTorch is already included** in the L4T image - do NOT reinstall it
2. **The TensorRT .engine** is specific to each GPU - it is generated on the Jetson
3. **Use the existing requirements.txt files** - do not recreate them from scratch
4. **Network mode host** is required for Z21 UDP broadcast
5. **MAX power mode** is recommended for optimal YOLO performance
