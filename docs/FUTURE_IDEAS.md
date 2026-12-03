# Future Feature Ideas 💡

**Status**: Brainstorming - Ideas not prioritized or scheduled

This document lists potential enhancements for z21-Terminal. None of these are planned or in the roadmap—just ideas for future consideration.

---

## ✅ Already Implemented (Moved from Future)

The following features were in this document but have since been implemented:

### Session Statistics Dashboard ✅
**Status**: Implemented as **Analytics Dashboard** (2026-01-14)
- Hotkey `A` toggles Analytics panel
- Session tracking with lifecycle management
- Real-time statistics: Δt events, YOLO performance, locomotive operating time
- See [docs/ANALYTICS.md](ANALYTICS.md) for details

### Δt Trends Visualization ✅
**Status**: Implemented in **Analytics Tab** (2026-01-14)
- Time-series chart with color-coded zones (SYNCED/WARNING/CRITICAL)
- Current vs Overview views (last N events vs full session)
- Intelligent downsampling (LTTB + critical event preservation)
- Configurable `max_chart_events` via Settings UI

### YOLO Performance Monitoring ✅
**Status**: Implemented in **Analytics Tab** (2026-01-14)
- Real-time FPS chart with average FPS badge
- Per-locomotive confidence display
- Detection stats tracked in the database (events table, event_type='yolo_performance')

### Historical Session Database ✅
**Status**: Implemented in the events table (2026-01-17)
- SQLite database with tables: sessions, events, locomotive_stats, locomotive_speed_table, consist_state
- Event types: delta_t, speed_setting, loco_operating_time, yolo_performance
- Auto-pruning not yet implemented (manual VACUUM for now)
- See [docs/DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) for complete schema

### CV3/CV4 Acceleration/Deceleration Editor ✅
**Status**: Implemented (2026-01-20)
- Settings > Locomotives tab, inline editor for CV3 (Accel) and CV4 (Decel)
- Values saved to config.json (normal profile), applied on hotkey T toggle
- Compact 2-row design with bordered box before Functions list
- See [docs/CV3_CV4_EDITOR.md](CV3_CV4_EDITOR.md) for complete guide

---

## 📊 Analytics & Monitoring (Future)

## 🔔 Notifications & Alerts

### Telegram/Email Integration
**Obiettivo**: Notifiche remote per eventi critici

**Features**:
- **Derailment detection**: Nessun gate crossing per X minuti (consist fermo/deraiato)
- **Critical Δt alert**: |Δt| > 2.0s per più di 30s (speed matching fallito)
- **Backend crash**: Service restart notifications
- **Track power loss**: Z21 segnala power off inatteso

**Setup**:
- Config: Telegram bot token + chat ID (o SMTP settings per email)
- UI: Enable/disable notifications per event type
- Test notification button

**Privacy**:
- Credentials in `config.local.json` (gitignored)
- Optional feature (disabled by default)

---

### Mobile Push Notifications
**Obiettivo**: PWA notifications su smartphone

**Features**:
- Browser Push API (service worker)
- Notifiche anche quando dashboard non in foreground
- Vibrazione per eventi critici (mobile)

**Use case**:
- User allontanato dal plastico ma vuole essere avvisato di problemi
- Multi-tasking (dashboard in background, notification pop-up)

---

## 💾 Data Logging & Export (Future)

### Session Replay Mode
**Obiettivo**: Visualizzare session passate come se fosse live

**Features**:
- Time slider (scrub through session timeline)
- Play/Pause controls
- Speed controls (1x, 2x, 5x replay)
- Overlay Δt panel + locomotive positions (se Track Map implementata)

**Use case**:
- Debugging: "cosa è successo quando Δt è saltato a +3.0s?"
- Training: mostrare ad altri come funziona Virtual Mode
- Analisi: confrontare before/after tuning

---

### Sync Speed Table z21 → JMRI Roster
**Obiettivo**: Mantenere il roster JMRI sincronizzato con le modifiche CV fatte via z21-Terminal, senza programming track

**Contesto/Problema**:
- z21-Terminal scrive i CV via POM (operations mode) e li salva nel DB (`locomotive_speed_table`)
- La Hornby TXS (loco 7) NON supporta la lettura CV via POM → per sincronizzare il roster JMRI serve il programming track (scomodo)
- Le altre loco (ESU) si possono rileggere al volo via POM

**Proposta**: Script `sync_speed_table_to_jmri.py` (lanciato su Mac, dove sta il roster)
- Legge i valori CV67-94 dal DB z21 **via SSH dal PC** (query remota con Python del venv PC, output JSON — nessun trasferimento file)
- Li scrive nel file XML del roster JMRI (`<CVvalue name="N" value="V" />`)
- Backup automatico del file XML prima della scrittura
- Uso: `python sync_speed_table_to_jmri.py 7` (singola loco) o senza argomenti (tutte)

**Pro**:
- Elimina il programming track per la loco 7 (il problema principale)
- Nessun trasferimento file: i valori vengono letti via SSH dal DB del PC (sempre fresco)
- Il roster JMRI resta coerente con "Re-import from JMRI" (niente sovrascritture con valori vecchi)
- Funziona per tutte le loco, non solo la 7
- Scrive solo CV67-94, non tocca il resto del file

**Contro**:
- JMRI deve essere chiuso durante il sync (potrebbe sovrascrivere il file)
- Richiede SSH funzionante Mac → PC (già usato per il deploy)
- Il PC deve avere Python accessibile (venv già presente)

**Status**: Idea - non pianificata (2026-08-26)

---

## 🎮 Advanced Control Features

### Autopilot Mode
**Obiettivo**: Automated speed control con ramping graduale

**Features**:
- **Gradual acceleration**: Invece di 0→60 istantaneo, rampa progressiva (10 step/sec)
- **Gradual deceleration**: Smooth stop (no jerk)
- **Configurable profiles**: "Aggressive" (fast ramp), "Smooth" (slow ramp), "Realistic" (simula inerzia treno)

**UI**:
- Toggle "Autopilot" per consist
- Speed target slider (autopilot raggiunge target gradualmente)
- Profile selector dropdown

**Benefits**:
- Più realistico (treni veri non accelerano istantaneamente)
- Riduce stress meccanico su ingranaggi
- Migliore estetica operazioni

---

### Virtual Stations & Scheduled Stops
**Obiettivo**: Gate-based triggers per stop automatici

**Setup**:
- Assign gates as "stations" (e.g., Gate 1 = "Stazione Centrale")
- Route planning: "Consist 11 → stop at Gate 1 for 10s → continue to Gate 2"

**Features**:
- Automatic stop quando loco passa gate-station
- Timer countdown (10s wait)
- Automatic resume a velocità precedente
- UI: Route builder (drag-drop gates in sequence)

**Use case**:
- Operazioni simulate (pickup/drop passeggeri)
- Demo mode (show visitors automatic operations)
- Stress test (cycle consist around track for hours)

---

### Speed Limit Zones
**Obiettivo**: Auto-throttle basato su posizione tracciato

**Setup**:
- Define zones via gates (e.g., "Between Gate 1 and Gate 2 = max 30%")
- YOLO position → determina zona corrente → enforce limit

**Features**:
- Speed cap per zone (UI warning se user prova superare)
- Automatic slow-down quando entra zona limitata
- UI: Zone visualizer su Track Map (se implementata)

**Use case**:
- Safety: curve strette = speed limit
- Realism: tunnel = slow down
- Prevent derailment: zone problematiche = cautela

---

## 👥 Multi-User Features

### Consist Lock Mechanism
**Obiettivo**: Prevent control conflicts con multiple devices

**Problema**:
- User A (iPad) controlla Consist 11
- User B (Phone) prova controllare Consist 11
- Conflict: chi ha controllo?

**Soluzione**:
- Backend lock system: 1 consist = 1 controller owner
- UI: "Consist locked by User A's iPad" (altri vedono read-only)
- Auto-release dopo inattività (5 min timeout)
- Force unlock (admin override)

**WebSocket protocol**:
```json
{
  "type": "lock_consist",
  "consist_address": 11,
  "user_id": "ipad-uuid"
}
```

---

### Session Sharing (QR Code)
**Obiettivo**: Easy onboarding per nuovi users

**Flow**:
1. Host genera QR code su dashboard
2. Guest scanna QR → apre URL con session token
3. Guest vede stessa dashboard (WebSocket sync)
4. Guest può controllare consists non locked

**UI**:
- "Share Session" button in header
- Modal con QR code + URL copiabile
- Guest badge su client list (distingui host vs guests)

**Security**:
- Session tokens temporanei (expire dopo 24h)
- Optional password protection

---

### Spectator Mode
**Obiettivo**: View-only access per visitors

**Features**:
- Read-only dashboard (no controls, solo visualizzazione)
- Vede video feed + Δt stats + locomotive positions
- No login required (public URL)

**Use case**:
- Live streaming operations (YouTube/Twitch con embedded dashboard)
- Remote monitoring senza rischio comandi accidentali
- Educational: studenti vedono senza toccare

---

## 🔧 Maintenance & Diagnostics

### Decoder Health Monitoring
**Obiettivo**: Detect CV drift o malfunzionamenti decoder

**Features**:
- Periodic CV read (CV2, CV5, CV19, CV29) ogni 1h
- Compare con baseline (salvato in `decoder_baseline.json`)
- Alert se valore cambia (possibile corruption o reset decoder)

**UI**:
- "Decoder Health" tab per locomotive
- Green checkmark se OK, Yellow warning se drift, Red se failed read
- "Restore from Baseline" button (re-write CV)

**Use case**:
- Detect decoder reset (CV tornati a default)
- Track decoder reliability (ESU vs Hornby vs Zimo stats)

---

### Function Test Mode
**Obiettivo**: Verify decoder risponde a tutti i function commands

**Flow**:
1. Select locomotive
2. Click "Test Functions"
3. App cicla F0-F28 (1s on, 1s off per funzione)
4. User verifica manualmente (luci accendono, suoni funzionano, etc.)
5. Mark quale funzioni NON funzionano

**Output**:
- Report: "Loco 7: F0 ✓, F1 ✓, F2 ✗ (no response), F3 ✓, ..."
- Save report per troubleshooting

---

### Motor Load Monitoring
**Obiettivo**: Detect mechanical issues (ingranaggi sporchi, attrito)

**Prerequisiti**:
- Decoder supporta RailCom load telemetry
- Z21 espone load data via API (non tutti i decoders/Z21 supportano)

**Features**:
- Real-time motor current monitoring
- Alert se current spike (possibile binding, detrito su binari)
- Trend: current aumenta nel tempo = lubrificazione necessaria

**UI**:
- Small graph: motor load over time
- Warning icon se anomalie

---

### Track Power Quality Monitoring
**Obiettivo**: Detect problemi alimentazione binari

**Prerequisiti**:
- Z21 espone voltage/current telemetry (alcuni modelli lo supportano)

**Features**:
- Real-time track voltage/current display
- Alert se voltage drop (resistenza binari, ossidazione)
- Alert se current spike (short circuit risk)

**Use case**:
- Preventive maintenance: pulisci binari quando voltage cala
- Troubleshooting: derailment detection via current spike

---

### Automatic CV Backup/Restore
**Obiettivo**: Safety net prima di CV experiments

**Features**:
- "Backup All CVs" button per locomotive
  - Read CV 1-256 (se decoder supporta), save to `cv_backups/loco_7_2025-01-08.json`
- "Restore from Backup" button
  - Select backup file → re-write tutti CV
- Auto-backup prima di Auto CV Adjust (Phase 8) execution

**UI**:
- Backup list per loco (date, size, notes)
- Compare backups (show diff tra 2 backup files)

**Use case**:
- Experimenting con CV: backup → test → restore se non va
- Disaster recovery: decoder reset accidentale

---

## Technical Improvements (Deferred)

### Camera I/O off the event loop (tracking daemon)
**Obiettivo**: nessuna lettura della camera sull'event loop di FastAPI, cosi' una camera lenta o
assente non ritarda i comandi della dashboard.

**Contesto/Problema** (misurato 2026-12-03):
- Il tracking daemon e' un task asyncio sullo stesso event loop che serve WebSocket, HTTP e i
  chunk MJPEG del video. Apre la camera (`setup_rtsp_stream`, `tracking_daemon.py` in `run()`),
  la riapre dopo un errore (`reconnect_rtsp_stream`) e legge ogni frame (`self.cap.read()`) in modo
  sincrono, sul loop.
- Con la camera sana: l'apertura blocca il loop circa 2,3 s (Mac) a ogni avvio del daemon
  (apertura dashboard, modifica di gate o consist, cambio modello dalle Settings). Il video si
  ferma per quel tempo.
- Con la camera lenta o assente: ogni apertura, riconnessione o lettura puo' bloccare fino al
  timeout RTSP (`stimeout` 5 s). Finche' il loop e' fermo **anche i comandi aspettano, stop
  compreso**.
- Non visto succedere durante la guida: e' un rischio, non un sintomo osservato.

**Proposta**:
- Minima: `await asyncio.to_thread(setup_rtsp_stream, ...)` e lo stesso per
  `reconnect_rtsp_stream`. Toglie il blocco all'avvio del daemon, non quello della lettura.
- Completa: il daemon legge la camera da un thread suo che tiene l'ultimo frame, come gia' fa il
  video feed (`_LatestFrame` in `video_feed.py`, `docs/REMOTE_VIDEO.md`); il loop prende solo il
  frame pronto.

**Pro**: comandi sempre reattivi anche con la camera in difficolta'; niente piu' blocchi del
video all'avvio del daemon.

**Contro**: la versione completa tocca il cuore del tracking (temporizzazione dei frame, idle a
1 FPS, riconnessione, watchdog). Serve review e una prova vera, per esempio staccare la camera
con i treni in movimento. Rinviata per non rischiare prima delle demo.

**Status**: rinviata (2026-12-03)

---

## Prioritization Notes

These ideas are NOT in the roadmap. If any are needed in the future, consider:

1. **Quick wins** (1-2 days):
   - Telegram/Email notifications (backend already has session/tracking events)
   - Autopilot gradual ramping (modify existing speed command logic)
   - Function Test Mode (cycle F0-F28 with existing commands)

2. **Medium effort** (3-5 days):
   - Session Replay Mode (requires playback engine for stored events)
   - Consist lock mechanism (WebSocket + backend state)
   - Decoder health monitoring (periodic CV read)
   - CSV/JSON export for sessions (the events table is already structured)

3. **Large projects** (1-2 weeks):
   - Virtual stations & routes (complex route planner UI)
   - Track Map integration (if Phase 7 resumed)
   - Spectator mode with authentication

4. **External dependencies**:
   - Motor load monitoring (requires RailCom support)
   - Track power telemetry (requires Z21 Pro or similar)

---

**Last Updated**: 2026-12-03
