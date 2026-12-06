# z21-Terminal

**Autonomous web-based DCC locomotive controller** with real-time YOLO tracking, automatic speed compensation, and multi-device sync via Z21 LAN protocol.

**Version**: v1.0.0

**Key Highlights**:
- 🚂 **JMRI-Independent**: Fully autonomous operations (roster, functions, speed tables managed in web UI)
- 🎯 **YOLO Tracking**: Custom-trained AI detection with GPU acceleration (TensorRT)
- 📱 **Modern Web UI**: Mobile-first PWA with real-time WebSocket sync (iPad, phone, desktop)
- ⚙️ **Complete Settings**: Edit locomotive functions F0-F28, speed tables CV67-94, consists — all in web UI
- 🔄 **Virtual Mode**: Automatic speed compensation based on real-time Δt feedback

---

## Features

### Web Dashboard
- Modern, mobile-first responsive UI (React + Vite + Tailwind)
- Real-time WebSocket synchronization across multiple devices
- **Function Editor**: Edit F0-F28 labels and lockable flags (accordion UI, hot reload)
- **Speed Table Editor**: View/edit CV67-94 speed curves (direct CV write, color-coded recommendations)
- **Consist Manager**: Full CRUD operations via web UI (create/edit/delete consists, gate assignment)
- **Picture picker**: locomotives and consists are chosen from a list with their picture (side view from the JMRI roster), on desktop and mobile
- **CV3/CV4 Editor**: Inline acceleration/deceleration editor
- Touch-optimized controls, PWA installable, wake-lock, emergency stop, track power & Z21 health monitoring

### YOLO Tracking
- Custom-trained YOLO object detection, GPU-accelerated (TensorRT, 2-5x faster)
- Gate timing detection (symmetric oval / asymmetric figure-8)
- Real-time video feed with gate overlays and Δt stats panel
- **Camera audio**: the layout's sound from the camera microphone, on demand (off by default, needs `ffmpeg`)
- Automatic speed compensation in Virtual Mode (Δt-based, bang-bang + decay)

### Virtual Consist Mode
- Automatic CV19 management (DCC ↔ Virtual toggle)
- Real-time Δt-based speed compensation
- Reference-loco strategy (never touch the stable reference loco)
- Transparent UX: single slider, dual locomotive control behind the scenes

### Analytics Dashboard
- Session tracking with automatic lifecycle
- Δt trends visualization (speed matching quality, color-coded thresholds)
- YOLO performance monitoring (FPS + per-locomotive confidence)
- Locomotive operating time (maintenance planning)
- Current vs overview views, intelligent downsampling

---

## Screenshots

<p align="center">
  <a href="Screenshots/Screenshot_1.png"><img src="Screenshots/thumbs/Screenshot_1.png" width="32%" alt="Live AI tracking: YOLO detection with gate timing overlays"></a>
  <a href="Screenshots/Screenshot_2.png"><img src="Screenshots/thumbs/Screenshot_2.png" width="32%" alt="Locomotive controller: Virtual Consist mode with function control"></a>
  <a href="Screenshots/Screenshot_3.png"><img src="Screenshots/thumbs/Screenshot_3.png" width="32%" alt="Analytics: session statistics and Δt trends"></a>
</p>
<p align="center">
  <a href="Screenshots/Screenshot_4.png"><img src="Screenshots/thumbs/Screenshot_4.png" width="32%" alt="Analytics: YOLO performance (FPS and confidence)"></a>
  <a href="Screenshots/Screenshot_5.png"><img src="Screenshots/thumbs/Screenshot_5.png" width="32%" alt="Analytics: speed tuning (CV67-94 curve)"></a>
</p>

*Click a thumbnail to view the full-size screenshot.*

---

## Requirements

- **Control Station**: Roco Z21 (White, Black, or Pro) connected to your network
- **Network**: Z21 and the computer on the same network (or via VPN)
- **Python** 3.11+ and **Node.js** 18+
- **PostgreSQL** 17: Docker (`deploy/docker-compose.yml`) or an instance you already run
- **Optional**: JMRI (initial decoder setup), IP camera with RTSP support (for YOLO tracking), `ffmpeg` (for camera audio), NVIDIA GPU with CUDA (for TensorRT acceleration)

---

## Installation / Quick Start

1. Clone the repository and install the dependencies:
   ```sh
   git clone https://github.com/rizal72/z21-Terminal.git
   cd z21-Terminal
   pip install -r backend/requirements.txt
   cd web && npm install && cd ..
   ```
2. Start the database, empty, and copy the connection string:
   ```sh
   cd deploy && docker compose up -d && cd ..
   cp deploy/.env.example backend/.env
   ```
3. Configure `config.seed.json` (the seed for an empty database) and `config.local.json` for machine
   credentials. After the first start, the dashboard edits the database, not the file.
4. Build the frontend, then start the backend:
   ```sh
   cd web && npm run build && cd ..
   python backend/main.py
   ```

The first install also pulls PyTorch, because the tracking stack needs it; expect a large download
once. The tables are created at the first start. Using an existing Postgres instead of Docker: set
`DATABASE_URL` in `backend/.env` and skip step 2, as described in `docs/DATABASE_POSTGRES.md`.

Access the dashboard at:
- **Local**: `http://localhost:5173` (dev) / `http://localhost:8000` (production)
- **LAN**: `http://192.168.X.X:5173` (dev) / `http://192.168.X.X:8000` (production)
- **Remote (optional, via VPN/Tailscale)**: `https://<hostname>.tailXXXXXX.ts.net`

---

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌────────────┐
│  Frontend   │◀──▶│   Backend    │────▶│    Z21     │
│ React PWA   │     │ FastAPI + WS │     │ Controller │
│  (port 5173)│     │  (port 8000) │     │   (UDP)    │
└─────────────┘     └───────┬──────┘     └────────────┘
                            │
                     ┌──────┴────────┐
                     │               │
                ┌────▼─────┐   ┌─────▼──────┐
                │ Postgres │   │ YOLO Daemon│
                │  (z21)   │   │ (Tracking) │
                └──────────┘   └────────────┘
```

- `backend/` — FastAPI backend (routers, services, WebSocket handlers, tracking)
- `web/` — React frontend (Vite + Tailwind)
- `scripts/` — CLI utilities and YOLO training pipeline
- `config.seed.json` — the seed configuration for an empty database (consists, gates, thresholds)

---

## Deployment

z21-Terminal can be deployed on a single host that also runs the Z21-control network.

### Development
- Backend on port **8000**, frontend dev server on port **5173** (Vite HMR)

### Production
- Backend serves the built frontend on port **8000**
- Optional NVIDIA GPU for TensorRT-accelerated YOLO inference
- The backend runs as a **background service** (survives sessions, restarts on demand)

For multi-locomotive tracking, the system uses a camera (RTSP) and a trained YOLO model. See `docs/COMPUTER_VISION.md` for training details.

---

## Configuration

The configuration lives in the database, as one document shared by every machine: consists,
gates, tracking thresholds, YOLO parameters, analytics, locomotives. The dashboard reads and
writes it, so nothing has to be copied when you move from one host to another.

### config.seed.json
The **seed**: read once, when the database has no configuration yet. It is never written at
runtime, so editing it by hand counts only after
`python scripts/db/load_config.py` (which refuses once a document is stored: `--force` replaces it).

### config.local.json
Machine-specific values: camera credentials, debug mode. Merged on top of the stored document,
gitignored, never committed, never stored in the database.

### Adding a locomotive
`python scripts/utils/import_single_locomotive.py <address>`, then reload the roster from the
dashboard. It writes the database, so every machine sees it.

---

## JMRI Relationship

z21-Terminal is **autonomous for daily operations**, but **JMRI is needed for initial decoder setup** (one-time per locomotive):

- **Initial setup** (JMRI/DecoderPro): configure decoder address (CV1), function mapping, decoder settings
- **Daily operations** (z21-Terminal, no JMRI needed): functions, speed tables, consists, control, compensation

---

## Documentation

[`docs/index.md`](docs/index.md) is the index: every document by subject, with the question it answers.
What changed and why: [`CHANGELOG.md`](CHANGELOG.md).

## Notes

- **YOLO Training**: DCC address must be the class prefix (e.g., `7_E656_239`). Do **not** change a locomotive's CV1 address after training — it breaks the class mapping.
- **Virtual Mode** provides real-time compensation without writing CVs. CV Profiles (hotkey `T`) offer a TEST/NORMAL toggle for instant speed response (writes CV3/CV4).

---

## License

This project is released under the MIT License. See the [LICENSE](LICENSE) file for details.
