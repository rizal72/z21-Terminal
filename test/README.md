# Test Suite - z21-Terminal

This folder contains the testing scripts for z21-Terminal.

## Structure

```
test/
├── memory/                         # Test memoria (Backend + Frontend)
│   ├── backend_memory_monitor.py   # Monitoraggio processo Python
│   ├── frontend_memory_test.js     # Test Chrome DevTools MCP
│   ├── run_full_memory_test.sh     # Script orchestratore completo
│   ├── results/                    # Output dei test (gitignored)
│   └── README_MEMORY.md            # Documentazione specifica test memoria
├── docker/                         # Docker configuration for Jetson
│   ├── Dockerfile.jetson           # Dockerfile per Jetson Orin Nano
│   ├── docker-entrypoint.sh        # Startup script container
│   ├── docker-compose.jetson.yml   # Docker Compose configuration
│   ├── requirements-jetson.txt     # Python dependencies for Jetson
│   └── README_JETSON_DOCKER.md     # Guida completa Docker deployment
├── check_gate_first_passage.py     # Verifica offline: uno sfarfallio dentro il gate non sostituisce
│                                   # il primo passaggio (niente modello, telecamera o Z21)
├── check_consist_virtual_mode.py   # Verifica offline: il cambio virtuale/DCC dal Consist Manager
│                                   # aggiorna lo stato operativo (niente Z21, server o database)
├── check_reference_refresh.py      # Verifica offline: un nuovo pair reference/adjust arriva alla
│                                   # compensazione e al tracker (niente Z21, server o database)
└── README.md                       # Questo file
```

## Quick Start

### Full Memory Test

```bash
# SUL MAC (sviluppo)
# 1. Commit e push i test su GitHub
git add .
git commit -m "test: aggiungi suite memory testing"
git push origin develop

# SUL PC (server) via SSH
# 2. Pull le modifiche
ssh riccardo@gaming-pc "cd C:/z21-Terminal && git pull"

# 3. Esegui test memoria completo (10 minuti)
ssh riccardo@gaming-pc "cd C:/z21-Terminal/test/memory && ./run_full_memory_test.sh"

# 4. Altre opzioni
ssh riccardo@gaming-pc "cd C:/z21-Terminal/test/memory && ./run_full_memory_test.sh --duration 5"
ssh riccardo@gaming-pc "cd C:/z21-Terminal/test/memory && ./run_full_memory_test.sh --backend-only"
```

### Docker Build for Jetson

```bash
# Build immagine Docker per Jetson Orin Nano
docker build -f test/docker/Dockerfile.jetson -t z21-terminal:jetson .

# Oppure usa Docker Compose (consigliato)
docker-compose -f test/docker/docker-compose.jetson.yml build
docker-compose -f test/docker/docker-compose.jetson.yml up -d
```

### Prerequisites

```bash
# Sul PC server (gaming-pc)
pip install psutil

# Assicurati che l'app sia in esecuzione sul PC
ssh riccardo@gaming-pc "z21-status"
```

## Results

Test results are saved in `test/memory/results/`:

- `backend_memory_TIMESTAMP.csv` - Raw backend memory data
- `summary_report_TIMESTAMP.md` - Summary report
- `memory_test.html` - Frontend dashboard for manual tests

## Docker for Jetson Orin Nano

### What L4T (Linux for Tegra) Is

Unlike a normal PC, on Jetson **you cannot use the standard Docker images** for Python because they do not contain the drivers for the NVIDIA hardware.

The **L4T** images include:
- CUDA Toolkit
- cuDNN
- TensorRT

### Advantages of L4T Docker

| Feature | Without Docker | With L4T Docker |
|----------------|--------------|----------------|
| CUDA installation | Manual, risky | Already included |
| YOLO performance | CPU (2-3 FPS) | GPU TensorRT (60-90 FPS) |
| Portability | Hard-coded | Runs anywhere |

### Quick Deploy

```bash
# 1. Copia file sul Jetson
scp -r test/docker backend web scripts config.seed.json jetson@jetson-orin-nano:/home/jetson/z21-terminal/

# 2. Build e avvia sul Jetson
ssh jetson@jetson-orin-nano
cd /home/jetson/z21-terminal
docker-compose -f test/docker/docker-compose.jetson.yml up -d
```

## Documentation

### Memory Testing
- **[test/memory/README_MEMORY.md](memory/README_MEMORY.md)** - Complete memory testing documentation
- **[docs/MEMORY_TESTING.md](../docs/MEMORY_TESTING.md)** - Main memory testing guide

### Jetson Docker
- **[test/docker/README_JETSON_DOCKER.md](docker/README_JETSON_DOCKER.md)** - Complete Docker deployment guide

### Other
- **[Chrome DevTools Optimization](../docs/archive/CHROME_DEVTOOLS_OPTIMIZATION.md)** - MCP server setup
- **[TensorRT Optimization](../docs/TENSORRT_OPTIMIZATION.md)** - GPU acceleration
- **[Computer Vision](../docs/COMPUTER_VISION.md)** - YOLO training and deployment

## Troubleshooting

### Backend not found

```bash
# Verifica che il backend sia in esecuzione
ps aux | grep "python.*main.py"

# Avvia il backend
z21-backend
```

### Frontend not reachable

```bash
# Verifica che il frontend sia in esecuzione
curl http://localhost:5173

# Avvia il frontend
z21-frontend
```

### psutil not installed

```bash
pip install psutil
```

### Docker build fails on Jetson

```bash
# Verifica di essere sull'immagine corretta
docker pull nvcr.io/nvidia/l4t-pytorch:r36.2.0-pth2.1-py3

# Verifica GPU accessibile
docker run --rm --gpus all nvcr.io/nvidia/l4t-pytorch:r36.2.0-pth2.1-py3 nvidia-smi
```

## Notes

- The memory tests are **non-invasive** (they do not modify the database or the configuration)
- Results are automatically gitignored
- For tests on the Jetson Orin Nano, copy the whole `test/` folder to the device
- The Docker files were generated with the help of Google Gemini for the choice of the L4T base

## Resources

- [NVIDIA NGC L4T PyTorch](https://catalog.ngc.nvidia.com/orgs/nvidia/containers/l4t-pytorch)
- [Jetson Orin Nano Technical Overview](https://developer.nvidia.com/embedded/jetson-orin-nano)
- [Docker on Jetson](https://developer.nvidia.com/embedded/learn/tutorials/v/sensor-docker-camera)
