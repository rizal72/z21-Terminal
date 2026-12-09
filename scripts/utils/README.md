# YOLO Training Workflow

Complete workflow to create and train YOLO models for locomotive tracking.

## Workflow Steps

### Step 1: Record Video
```bash
cd scripts/utils
python3 1_record_video.py
```
- Camera credentials loaded from `camera_config.json` (see example file)
- Press **R** to start/stop recording
- Let the consist run 5-10 complete laps on the track
- Video saved in: `data/videos/camera_video_YYYYMMDD_HHMMSS.mp4`

### Step 2: Extract Frames
```bash
python3 2_extract_frames.py data/videos/camera_video_XXXXXX.mp4 --interval 10
```
- Extracts 1 frame every 10 (~150s video = ~224 images)
- Frames saved in: `data/frames/img_0001.jpg`, `img_0002.jpg`, etc.

### Step 3: Annotate on Roboflow
1. Upload frames from `data/frames/` to https://roboflow.com
2. Annotate with bounding boxes:
   - Class 1: `E656_lead` (front locomotive)
   - Class 2: `E444_rear` (rear locomotive)
3. Train/Test Split: **80% / 20%**
4. Augmentation: Flip, Crop, Rotation, Brightness
5. Export → Generate → Download in **YOLOv8** format

### Step 4: Train on Google Colab
1. Open https://colab.research.google.com
2. Runtime → Change runtime type → **GPU T4**
3. Copy code from `3_train_yolo_colab.py`
4. **CRITICAL**: Set `RECTANGULAR` flag based on Roboflow preprocessing:
   - `RECTANGULAR = False` → Square 640x640 (CPU-optimized, faster inference)
     - Roboflow preprocessing: "Stretch to 640x640"
   - `RECTANGULAR = True` → Rectangular 640x1152 (GPU-optimized, better accuracy)
     - Roboflow preprocessing: "Fit within 1280x1280"
5. Script auto-fetches latest Roboflow version (no manual version update needed)
6. Run training (~4 minutes for 50 epochs)
7. Download `best.pt` from file panel

### Step 5: Deploy Model
```bash
# Sposta modello trainato (rinomina con version number)
mv ~/Downloads/best.pt ~/Documents/_PROGETTI/z21-Terminal/scripts/models/BiancAlice_v6.pt

# Crea symlink per modello attivo
cd ~/Documents/_PROGETTI/z21-Terminal/scripts/models
ln -sf BiancAlice_v6.pt best.pt

# Update inference size in config.json
# - Square model (640x640): "yolo_imgsz": 640
# - Rectangular model (640x1152): "yolo_imgsz": [640, 1152]
```

### Step 6: Test Tracking
```bash
cd ~/Documents/_PROGETTI/z21-Terminal/scripts
python3 track_consist_yolo.py
```
- Camera credentials loaded from `camera_config.json`
- Uses `models/best.pt` by default
- Or specify a model: `--model models/consist11_v2.pt`

## Directory Structure

```
utils/
├── 1_record_video.py       # Step 1: Registra video tracciato
├── 2_extract_frames.py     # Step 2: Estrai frame da video
├── 3_train_yolo_colab.py   # Step 4: Training su Colab
│
├── data/
│   ├── videos/             # Video registrati dalla camera (.mp4)
│   ├── frames/             # Frame estratti NUOVI (per prossimi training)
│   └── frames_v1_uploaded/ # Frame v1 già caricati su Roboflow (backup)
│
└── cv_operations/          # CV tools (read/write CV via Z21)
    ├── read_cv_from_roster.py
    ├── test_cv_read.py
    └── test_cv_write.py
```

## Git Ignore

**Files NOT committed to git** (`.gitignore`):
- `models/*.pt` - Trained models (large binaries)
- `data/videos/*.mp4` - Recorded videos
- `data/frames/*.jpg` - Extracted frames
- `*.zip` - Roboflow dataset

**Files committed to git**:
- Python scripts (`.py`)
- Documentation (`.md`)
- Configurations

## Iterative Improvements

To improve the model:
1. Record more videos (different light conditions, positions)
2. Annotate more frames on Roboflow (target: 150-200 originals)
3. Set `RECTANGULAR` flag based on deployment target (CPU vs GPU)
4. Re-train on Google Colab (script auto-fetches latest Roboflow version)
5. Save a new version: `BiancAlice_v6.pt`, `BiancAlice_v7.pt`, etc.
6. Test new model: compare mAP50 and real-world detection confidence
7. Update the `best.pt` symlink if the new model is better

## Model Versioning

**Naming convention**: `BiancAlice_v{N}.pt` (layout name + version)

**Model History**:
- `BiancAlice_v3.pt` - Initial training (137 images, mAP50 = 80.7%)
- `BiancAlice_v4.pt` - Rectangular 640x1152 for GPU (mAP50 = 0.919)
- `BiancAlice_v5.pt` - **ACTIVE** Square 640x640 for CPU (mAP50 = **0.931**)
- `best.pt` - Symlink to active model (currently → BiancAlice_v5.pt)

**Training Modes**:
- **Square (v5)**: 640x640, CPU-optimized, fastest inference, best mAP
- **Rectangular (v4)**: 640x1152, GPU-optimized, reserved for future PC deployment

**Deployment Strategy**:
- **Mac (current)**: v5 square - symlinked as `best.pt`
- **PC GPU (future)**: v4 rectangular - will replace symlink when GPU available
- **Switching**: `ln -sf BiancAlice_vX.pt best.pt` + update `config.json` → `tracking.yolo_imgsz`

**Tips**:
- Keep old versions as backup (v3, v4 saved in `scripts/models/`)
- Always test new model before updating `best.pt` symlink
- Document versions with date and metrics (mAP50, training mode, deployment target)
- Use `config.json` → `tracking.yolo_imgsz` to match model inference size

## Adding New Locomotives

### Import Single Locomotive from JMRI

Use `import_single_locomotive.py` to add a new locomotive without touching existing ones:

```bash
cd ~/Documents/_PROGETTI/z21-Terminal
source venv/bin/activate

# Dry run (preview what would be imported)
python scripts/utils/import_single_locomotive.py --address 2 --dry-run

# Import locomotive with address 2
python scripts/utils/import_single_locomotive.py --address 2
```

**What it does**:
1. Reads locomotive from JMRI roster XML (address, name, decoder, functions F0-F28)
2. Creates backup of `config.json`
3. Adds locomotive to `config.json` → `locomotives` section
4. Writes CV67-94 speed table to `data.db` (locomotive_speed_table table)
5. **Non-destructive**: Only adds/updates specified locomotive, leaves others untouched

**Requirements**:
- Locomotive must exist in JMRI roster (`roster/` directory)
- JMRI roster must have function labels defined (F0-F28)
- Speed table CV67-94 must be defined in JMRI

**Next steps** (after import):
1. Verify `config.json` → `locomotives.<address>` entry
2. Import the picture: `venv/bin/python scripts/utils/import_loco_images.py --address 2` (see `docs/LOCO_IMAGES.md`)
3. Restart backend (`z21-restart` on PC)
4. Test locomotive control in web dashboard
5. Optional: Add locomotive to consist in web UI (Consist Manager)
