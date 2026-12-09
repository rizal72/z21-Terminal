# Memory Testing Suite - z21-Terminal

Complete suite for testing z21-Terminal's memory usage, designed to evaluate deployment on Jetson Orin Nano.

## Objective

Determine the minimum RAM and VRAM requirements to run z21-Terminal on:
- **Jetson Orin Nano** (8GB RAM) - Target deployment
- Comparison with **MacBook Pro** (16GB RAM) - Current development environment

## Monitored Components

### 1. Python Backend (FastAPI + YOLO)

**Processes**:
- `backend/main.py` - FastAPI server
- `tracking_daemon.py` - YOLO tracking daemon (if active)

**Metrics**:
- RSS (Resident Set Size) - Physical RAM used
- VMS (Virtual Memory Size) - Total virtual memory
- %RAM - Percentage of total RAM used
- CPU% - CPU usage
- Thread count - Number of active threads

**Script**: `backend_memory_monitor.py`

### 2. React Frontend (Browser)

**Metrics**:
- JavaScript Heap Size - Heap memory used by the browser
- DOM Node Count - Number of nodes in the DOM
- React Component Count - Number of mounted React components
- WebSocket Traffic - Size of exchanged messages

**Tools**:
- `frontend_memory_test.js` - JavaScript snippet for Chrome DevTools MCP
- `memory_test.html` - Dashboard for manual tests

### 3. YOLO Model (GPU/CPU)

**Metrics**:
- VRAM used (if TensorRT is active)
- RAM for model weights (PyTorch/ONNX)
- Inference time per frame

**Note**: Requires TensorRT GPU for accurate VRAM measurements

## Quick Start Guide

### Full Automatic Test

**IMPORTANT**: Tests must be run on the **PC server (gaming-pc)** via SSH, NOT on the Mac.

```bash
# SUL MAC (sviluppo)
# 1. Commit e push i test su GitHub
git add .
git commit -m "test: aggiorna memory test suite"
git push origin develop

# SUL PC (server) via SSH
# 2. Pull le modifiche
ssh riccardo@gaming-pc "cd C:/z21-Terminal && git pull"

# 3. Verifica che z21-Terminal sia in esecuzione
ssh riccardo@gaming-pc "z21-status"

# 4. Se non running, avvialo
ssh riccardo@gaming-pc "z21-start"

# 5. Esegui test memoria completo (10 minuti)
ssh riccardo@gaming-pc "cd C:/z21-Terminal/test/memory && ./run_full_memory_test.sh --duration 10"

# 6. Analizza i risultati (dal PC)
ssh riccardo@gaming-pc "cat C:/z21-Terminal/test/memory/results/backend_memory_*.csv"
ssh riccardo@gaming-pc "cat C:/z21-Terminal/test/memory/results/summary_report_*.md"
```

### Manual Frontend Test (Chrome DevTools MCP)

```bash
# 1. Apri la dashboard in Chrome
open http://localhost:5173

# 2. Apri il test dashboard HTML in un'altra tab
open test/memory/results/memory_test.html

# 3. Nel tuo AI coding agent (con Chrome DevTools MCP):
#    - Esegui snippet da frontend_memory_test.js
#    - Prendi snapshot memoria heap
#    - Analizza WebSocket traffic
```

## Results Analysis

### Backend (CSV)

The generated CSV file contains the columns:

| Column | Description |
|---------|-------------|
| `timestamp` | ISO timestamp of the measurement |
| `rss_mb` | Physical RAM used (MB) |
| `vms_mb` | Virtual memory (MB) |
| `percent` | % of total RAM |
| `num_threads` | Number of active threads |
| `cpu_percent` | CPU usage (%) |

**Analysis example**:

```bash
# Statistiche RAM min/max/media
awk -F, 'NR>1 {sum+=$2; count++} END {print "Avg RAM:", sum/count " MB"}' results/backend_memory_*.csv

# Trova picco massimo RAM
awk -F, 'NR>1 && $2>max {max=$2} END {print "Max RAM:", max " MB"}' results/backend_memory_*.csv
```

### Frontend (Snapshots)

JavaScript snapshots are saved in `window.__memory_snapshots__` and include:

```json
{
  "label": "baseline",
  "timestamp": "2026-01-28T10:30:00",
  "used_mb": "45.23",
  "percent": "0.45"
}
```

**Recommended thresholds**:
- **Idle**: < 50 MB heap
- **Active**: < 100 MB heap
- **Leak warning**: > 10% growth between snapshots

## Test Scenarios

### 1. Idle (App started, no tracking)

**Conditions**:
- Backend running, no WebSocket connected
- Frontend loaded, no interaction
- YOLO daemon not active

**Expected**:
- Backend: ~150-250 MB RAM (Python + FastAPI)
- Frontend: ~30-50 MB heap
- Total: < 300 MB

### 2. Active (Dashboard open, tracking active)

**Conditions**:
- 1+ WebSockets connected
- YOLO tracking running (30 FPS)
- Analytics chart with data

**Expected**:
- Backend: ~500-800 MB RAM (YOLO model loaded)
- Frontend: ~50-80 MB heap
- VRAM: ~500 MB (TensorRT OBB model)

### 3. Peak (Everything at maximum load)

**Conditions**:
- 3+ WebSocket connections (multi-device)
- YOLO tracking 30 FPS + video feed
- Analytics chart with 500+ events

**Expected**:
- Backend: ~1-1.5 GB RAM
- Frontend: ~80-120 MB heap
- VRAM: ~600-800 MB

## Jetson Orin Nano Requirements

### Preliminary Estimate (to be confirmed with tests)

Based on the technology stack:

| Component | Estimated RAM | Estimated VRAM |
|------------|-------------|--------------|
| Ubuntu 20.04 (base) | ~500 MB | - |
| Python runtime | ~50 MB | - |
| FastAPI + WebSocket | ~100 MB | - |
| YOLOv8 OBB (PyTorch) | ~400 MB | ~600 MB |
| SQLite Database | ~10 MB | - |
| Video Feed (MJPEG) | ~50 MB | - |
| **TOTAL** | **~1.1 GB** | **~600 MB** |

**Margins**:
- System buffer: +500 MB
- Temporary peaks: +300 MB

**Recommendation**:
- **Minimum RAM**: 2 GB (4 GB recommended for stability)
- **Minimum VRAM**: 1 GB (TensorRT OBB model)

### Jetson Orin Nano (8GB)

**Verdict**: **More than adequate**

The 8GB Orin Nano has more than enough margin for:
- Operating system + applications
- YOLO tracking with TensorRT
- Multi-device WebSocket connections
- Future expansions (e.g., TensorRT for other models)

## Troubleshooting

### psutil not installed

```bash
pip install psutil
```

### Chrome DevTools MCP does not connect

```bash
# Verifica che il server MCP sia in esecuzione
# Vedi: docs/archive/CHROME_DEVTOOLS_OPTIMIZATION.md
```

### Backend crash during the test

```bash
# Controlla log
tail -f backend/z21-terminal.log

# Riduci intervallo sampling
./run_full_memory_test.sh --interval 10  # 10 secondi invece di 5
```

## Next Steps

1. **Run the full tests** on the Mac (current environment)
2. **Analyze the results** and confirm the estimates
3. **Create the Jetson environment** and repeat the tests
4. **Compare** Mac vs Jetson performance
5. **Create** `docs/JETSON_DEPLOYMENT.md` with a complete setup guide

## Related Resources

- [Chrome DevTools Optimization](../../docs/archive/CHROME_DEVTOOLS_OPTIMIZATION.md)
- [Computer Vision - TensorRT](../../docs/TENSORRT_OPTIMIZATION.md)
- [Backend Architecture](../../docs/archive/REFACTOR_PLAN.md)
