"""
YOLO Tracker - Shared locomotive tracking logic

Used by both:
- backend/tracking_daemon.py (headless WebSocket daemon)
- scripts/track_consist_yolo.py (standalone GUI testing)

Handles YOLO inference, gate timing detection, and multi-consist tracking.
"""
import cv2
import time
import threading
import numpy as np
from pathlib import Path
from collections import deque, defaultdict
from statistics import mean
from typing import Any, Optional, cast
from ultralytics import YOLO

# Import centralized config loader (relative import from backend/)
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config_loader import load_config
from log_colors import log

# === CONFIGURATION ===
# Class mapping (YOLO model classes)
CLASS_NAMES = {
    0: '1_Gr675_017',    # Consist 10 lead
    1: '5_D645_014',     # Consist 10 rear
    2: '7_E656_239',     # Consist 11 lead
    3: '8_E444_056'      # Consist 11 rear
}

# Reverse mapping: DCC address → YOLO class ID (matches JMRI consist definition)
ADDRESS_TO_CLASS = {
    1: 0,  # Gr.675 017 (Consist 10 LEAD - sound loco)
    5: 1,  # D645 014 (Consist 10 REAR - reference loco)
    7: 2,  # E656 239 (Consist 11 LEAD - sound loco)
    8: 3   # E444 056 (Consist 11 REAR - reference loco)
}

# Reverse mapping: YOLO class ID → DCC address (for performance tracking)
# CRITICAL: Use DCC addresses for analytics to ensure consistency across model changes (OBB ↔ Standard)
YOLO_CLASS_TO_DCC = {
    0: 1,  # Class 0 → DCC address 1
    1: 5,  # Class 1 → DCC address 5
    2: 7,  # Class 2 → DCC address 7
    3: 8   # Class 3 → DCC address 8
}


# === MODEL CACHE ===
# Inference here is stateless predict, so every daemon (dashboard reopen, /api/restart-daemon)
# can share one YOLO object per model file instead of loading it again.
_MODEL_CACHE: dict[tuple[str, str], YOLO] = {}
_MODEL_CACHE_LOCK = threading.Lock()
_WARMUP_LOCK = threading.Lock()
_WARMED_MODELS: set[int] = set()


def _load_model(path: str, task: str) -> YOLO:
    """Return the shared YOLO instance for a model path and task.

    Args:
        path: Model file or package path.
        task: Ultralytics task, 'obb' or 'detect'.

    Returns:
        The cached instance, built on first use only.
    """
    key = (str(path), task)
    with _MODEL_CACHE_LOCK:
        model = _MODEL_CACHE.get(key)
        if model is None:
            model = YOLO(path, task=task)
            _MODEL_CACHE[key] = model
        return model


# === HELPER FUNCTIONS ===

def gate_json_to_dict(gate_json):
    """
    Convert gate from JSON format to internal dict format.

    JSON format: {'id': 1, 'center': [x, y], 'width': w, 'height': h, 'angle': deg, 'color': [r, g, b]}
    Internal format: {'center_x': x, 'center_y': y, 'width': w, 'height': h, 'angle': deg, 'color': [r, g, b]}
    """
    return {
        'center_x': gate_json['center'][0],
        'center_y': gate_json['center'][1],
        'width': gate_json['width'],
        'height': gate_json['height'],
        'angle': gate_json['angle'],
        'color': gate_json.get('color', [255, 255, 0])  # Default yellow if missing
    }


def get_rotated_rect_points(center_x, center_y, width, height, angle_deg):
    """
    Get 4 corner points of a rotated rectangle.

    Args:
        center_x, center_y: Center point
        width, height: Dimensions
        angle_deg: Rotation angle in degrees (counter-clockwise)

    Returns:
        np.array of shape (4, 2) with corner points
    """
    angle_rad = np.deg2rad(angle_deg)
    cos_a = np.cos(angle_rad)
    sin_a = np.sin(angle_rad)

    hw = width / 2.0
    hh = height / 2.0

    # Corner offsets (before rotation)
    corners = np.array([
        [-hw, -hh],
        [hw, -hh],
        [hw, hh],
        [-hw, hh]
    ])

    # Rotation matrix
    rot_matrix = np.array([
        [cos_a, -sin_a],
        [sin_a, cos_a]
    ])

    # Rotate and translate
    rotated = corners @ rot_matrix.T
    points = rotated + np.array([center_x, center_y])

    return points.astype(np.int32)


def is_point_in_gate(point, gate):
    """
    Check if a point is inside a gate (rotated rectangle).

    Args:
        point: (x, y) tuple or None
        gate: dict with 'center_x', 'center_y', 'width', 'height', 'angle'

    Returns:
        bool: True if point is inside gate
    """
    if point is None:
        return False

    gate_points = get_rotated_rect_points(
        gate['center_x'], gate['center_y'],
        gate['width'], gate['height'],
        gate['angle']
    )

    # Use OpenCV pointPolygonTest (returns positive if inside)
    result = cv2.pointPolygonTest(gate_points, point, False)
    return result >= 0  # >= 0 means inside or on edge


# === YOLO TRACKER CLASS ===

class YOLOTracker:
    """
    YOLO-based locomotive tracker with cross-gate timing detection (config-driven multi-consist).

    NOMENCLATURE (CRITICAL):
    - lead/rear = JMRI consist roles (NOT physical position!)
      - lead: receives function commands (F0-F28)
      - rear: "succube" loco (follows lead for movement)
    - reference/adjust = Speed matching roles (stored configuration)
      - reference: stable decoder, NEVER modified
      - adjust: unstable decoder, ALWAYS compensated

    CONSIST 11 MAPPING EXAMPLE:
    - Lead JMRI (loco 7, E656_239) = Adjust (Hornby unstable)
    - Rear JMRI (loco 8, E444_056) = Reference (ESU stable)

    CROSS-GATE TIMING STRATEGY:
    - 2 gates per consist (both locos pass through BOTH gates)
    - dT = timestamp_lead - timestamp_rear
    - dT > 0: lead passes first (adjust too fast) → slow down
    - dT < 0: rear passes first (adjust too slow) → speed up
    - Cross-validation: |dT₁ - dT₂| < threshold confirms drift

    FRESH TIMESTAMPS LOGIC:
    - last_delta_t_time = max(timestamp1, timestamp2)
    - Ensures BOTH timestamps are fresh (> last_delta_t_time)
    - Prevents spurious dT from stale timestamps

    PHASE 5 COMPLETE: Generic multi-consist support (consists loaded from the stored configuration).
    """

    def __init__(self, model_path: Optional[str] = None):
        """Initialize tracker with YOLO model (config-driven multi-consist support).

        Args:
            model_path: Explicit model file path. None (default) = auto-detect
                from scripts/models/ with priority .engine > .mlpackage > .onnx > .pt.
        """
        # Load config first to get debug mode and OBB flag
        config = load_config()

        # Load debug mode FIRST
        debug_config = config.get('debug', {'enabled': False})
        self.debug_enabled = debug_config.get('enabled', False)

        # Auto-detect model path if not provided (based on yolo_obb flag)
        if model_path is None:
            tracking_config = config.get('tracking', {})
            yolo_obb = tracking_config.get('yolo_obb', False)
            # Get models directory (relative to this file: backend/tracking/yolo_tracker.py)
            project_root = Path(__file__).parent.parent.parent  # z21-Terminal/ root
            models_dir = project_root / 'scripts' / 'models'
            if yolo_obb:
                base_name = 'best_obb'
            else:
                base_name = 'best'

            # Check for models (priority: .engine > .mlpackage > .onnx > .pt with fallback)
            engine_path = models_dir / f'{base_name}.engine'
            onnx_path = models_dir / f'{base_name}.onnx'
            pt_path = models_dir / f'{base_name}.pt'
            coreml_path = models_dir / f'{base_name}.mlpackage'

            model_loaded = False

            # Try TensorRT engine first (with fallback if fails, e.g., no CUDA on Mac)
            if engine_path.exists():
                try:
                    log('[INIT]', f"Attempting TensorRT engine: \033[91m{engine_path.name}\033[0m...")
                    self.model = _load_model(str(engine_path), 'obb' if yolo_obb else 'detect')
                    log('[INIT]', f"Using TensorRT engine: \033[91m{engine_path.name}\033[0m (GPU-optimized, 2-5x faster)")
                    model_loaded = True
                except Exception as e:
                    log('[WARN]', f"TensorRT engine failed: {e}")
                    log('[WARN]', f"Falling back to CoreML/ONNX/PyTorch models...")

            # Fallback to CoreML if engine failed or doesn't exist (Mac: ANE-optimized)
            if not model_loaded and coreml_path.exists():
                try:
                    log('[INIT]', f"Attempting CoreML package: \033[91m{coreml_path.name}\033[0m...")
                    self.model = _load_model(str(coreml_path), 'obb' if yolo_obb else 'detect')
                    log('[INIT]', f"Using CoreML model: \033[91m{coreml_path.name}\033[0m (ANE-optimized, fastest on Apple Silicon)")
                    model_loaded = True
                except Exception as e:
                    log('[WARN]', f"CoreML model failed: {e}")
                    log('[WARN]', f"Falling back to ONNX/PyTorch models...")

            # Fallback to ONNX if engine/CoreML failed or don't exist
            if not model_loaded and onnx_path.exists():
                try:
                    log('[INIT]', f"Using ONNX model: \033[91m{onnx_path.name}\033[0m (1.5-2x faster than PyTorch)")
                    self.model = _load_model(str(onnx_path), 'obb' if yolo_obb else 'detect')
                    log('[INIT]', f"Tip: Export to TensorRT for 2-5x faster inference on GPU: python scripts/utils/export_tensorrt.py")
                    model_loaded = True
                except Exception as e:
                    log('[WARN]', f"ONNX model failed: {e}")
                    log('[WARN]', f"Falling back to PyTorch model...")

            # Final fallback to PyTorch
            if not model_loaded and pt_path.exists():
                log('[INIT]', f"Auto-selected model: \033[91m{pt_path.name}\033[0m (yolo_obb={yolo_obb})")
                self.model = _load_model(str(pt_path), 'obb' if yolo_obb else 'detect')
                log('[INIT]', f"Tip: Export to ONNX for 1.5-2x faster inference: python scripts/utils/export_onnx.py")
                model_loaded = True

            if not model_loaded:
                raise FileNotFoundError(f"No YOLO model found or all models failed to load: checked {engine_path}, {coreml_path}, {onnx_path}, and {pt_path}")
        else:
            # Model path provided explicitly
            # NOTE: yolo_obb must be re-read here — it is only assigned inside the
            # auto-detect branch above. Without this line, loading a model with an
            # explicit path raised NameError (previously caught by pyright as
            # "yolo_obb is unbound").
            yolo_obb = config.get('tracking', {}).get('yolo_obb', False)
            if self.debug_enabled:
                log('[INIT]', f"Loading YOLO model: {model_path}")

            # Explicitly specify task (ONNX/TensorRT don't preserve task metadata)
            if yolo_obb:
                self.model = _load_model(model_path, 'obb')
            else:
                self.model = _load_model(model_path, 'detect')

        # Load gates and thresholds from config
        self.gates = {}
        for gate in config['gates']:
            self.gates[gate['id']] = gate_json_to_dict(gate)
        if self.debug_enabled:
            log('[INIT]', f"Loaded {len(self.gates)} gates from config")

        # Load timing thresholds
        tracking_config = config.get('tracking', {})
        from services.config_manager import DEFAULT_TIMING_THRESHOLDS
        thresholds = tracking_config.get('timing_thresholds', DEFAULT_TIMING_THRESHOLDS)
        self.threshold_warning = thresholds.get('warning', DEFAULT_TIMING_THRESHOLDS['warning'])
        self.threshold_critical = thresholds.get('critical', DEFAULT_TIMING_THRESHOLDS['critical'])
        if self.debug_enabled:
            log('[INIT]', f"Timing thresholds: WARNING >= {self.threshold_warning}s, CRITICAL >= {self.threshold_critical}s")

        # Load dT sanity check threshold (ignore outliers from video lag)
        self.delta_t_max_threshold = thresholds.get('max_delta_t', 15.0)
        if self.debug_enabled:
            log('[WARN]', f"dT sanity check: ignore |dT| > {self.delta_t_max_threshold}s")

        # Load YOLO inference parameters
        self.yolo_imgsz = tracking_config.get('yolo_imgsz', 640)
        self.confidence_threshold = tracking_config.get('yolo_confidence', 0.5)
        self.iou_threshold = tracking_config.get('yolo_iou', 0.45)
        self.yolo_obb = tracking_config.get('yolo_obb', False)
        if self.debug_enabled:
            log('[INIT]', f"YOLO inference size: {self.yolo_imgsz}")
            log('[INIT]', f"YOLO confidence threshold: {self.confidence_threshold}")
            log('[INIT]', f"YOLO IoU threshold (NMS): {self.iou_threshold}")
            log('[INIT]', f"YOLO mode: {'OBB (Oriented Bounding Boxes)' if self.yolo_obb else 'Standard (axis-aligned boxes)'}")

        # Load reference loco configuration (from consists)
        consists = config.get('consists', {})
        self.reference_locos = {}
        for consist_addr, consist_info in consists.items():
            self.reference_locos[consist_addr] = {
                'reference': consist_info.get('reference_loco'),
                'adjust': consist_info.get('adjust_loco')
            }
        if self.reference_locos and self.debug_enabled:
            log('[INIT]', f"Reference locos: {len(self.reference_locos)} consists configured")

        # === PHASE 5: CONFIG-DRIVEN MULTI-CONSIST SUPPORT ===
        # Load consists from the stored configuration
        consists = config.get('consists', {})

        # Build consist_config (mapping consist_id → addresses + YOLO class IDs)
        self.consist_config = {}
        for consist_key, consist_info in consists.items():

            consist_id = int(consist_key)  # "11" → 11 (simplified keys)
            lead_addr = consist_info['lead_address']
            rear_addr = consist_info['rear_address']  # Can be null for single locos
            gate_ids = consist_info['gate_ids']

            # Skip consists without tracking (no gates configured)
            # These are software-only consists that don't require YOLO training
            if not gate_ids or len(gate_ids) == 0:
                if self.debug_enabled:
                    log('[INIT]', f"Skipping consist {consist_id} (no gates - tracking disabled)")
                continue

            # Verify locomotives are in YOLO training set
            if lead_addr not in ADDRESS_TO_CLASS:
                log('[WARN]', f"Skipping consist {consist_id}: lead loco {lead_addr} not in YOLO training set")
                print(f"    Trained locomotives: {list(ADDRESS_TO_CLASS.keys())}")
                continue
            if rear_addr and rear_addr not in ADDRESS_TO_CLASS:
                log('[WARN]', f"Skipping consist {consist_id}: rear loco {rear_addr} not in YOLO training set")
                print(f"    Trained locomotives: {list(ADDRESS_TO_CLASS.keys())}")
                continue

            self.consist_config[consist_id] = {
                'name': consist_info.get('name', f'Consist {consist_id}'),
                'lead_address': lead_addr,
                'rear_address': rear_addr,
                'reference_loco': consist_info.get('reference_loco'),
                'adjust_loco': consist_info.get('adjust_loco'),
                'gate_ids': gate_ids,
                'gate_assignment': consist_info.get('gate_assignment'),  # None = symmetric, dict = asymmetric
                'lead_class_id': ADDRESS_TO_CLASS[lead_addr],
                'rear_class_id': ADDRESS_TO_CLASS[rear_addr] if rear_addr else None
            }

        if self.debug_enabled:
            log('[INIT]', f"Loaded {len(self.consist_config)} consists from config:")
            for cid, cinfo in self.consist_config.items():
                gates_str = f"{cinfo['gate_ids']}" if cinfo['gate_ids'] else "[]"
                lead_class = cinfo['lead_class_id']
                rear_class = cinfo['rear_class_id']
                print(f"   Consist {cid}: lead={cinfo['lead_address']} (class {lead_class}), rear={cinfo['rear_address']} (class {rear_class}), gates={gates_str}")

        # Initialize consist_data dict (tracking state for each consist)
        self.consist_data = {}
        for consist_id, consist_info in self.consist_config.items():
            gate_ids = consist_info['gate_ids']

            self.consist_data[consist_id] = {
                'lead_pos': None,
                'rear_pos': None,
                'gate_timestamps': {
                    'lead': {gid: None for gid in gate_ids},
                    'rear': {gid: None for gid in gate_ids}
                },
                'gate_states': {
                    'lead': {gid: False for gid in gate_ids},
                    'rear': {gid: False for gid in gate_ids}
                },
                'delta_t': None,
                'delta_t_type': None,
                'last_delta_t_time': 0,
                'gate_crossing_count': 0,
                # Spam reduction for ignored dT warnings
                'last_ignored_delta_t1': None,
                'last_ignored_delta_t1_time': 0,
                'last_ignored_delta_t2': None,
                'last_ignored_delta_t2_time': 0
            }

        # === YOLO PERFORMANCE TRACKING ===
        # Track FPS and confidence per DCC address (NOT YOLO class for model switching compatibility)
        self.performance_stats = {
            'fps_history': deque(maxlen=60),      # Last 60 frames (~2s at 30fps)
            'confidence_history': defaultdict(lambda: deque(maxlen=60)),  # Per DCC address
            'detection_count': 0,
            'miss_count': 0,  # Expected locos not detected
            'last_update': time.time()
        }

        if self.debug_enabled:
            log('[INIT]', "YOLO model loaded")

    def warmup(self) -> None:
        """Run one inference so the model backend builds before real frames arrive.

        CoreML and TensorRT load lazily on the first predict; doing it here, off
        the event loop, keeps the video feed from freezing at the first train movement.
        Idempotent per model object: a concurrent caller waits, then returns.
        """
        with _WARMUP_LOCK:
            if id(self.model) in _WARMED_MODELS:
                return
            start_time = time.time()
            try:
                frame = np.zeros((720, 1280, 3), dtype=np.uint8)
                cast(Any, self.model(frame, conf=self.confidence_threshold, iou=self.iou_threshold, imgsz=self.yolo_imgsz, verbose=False))
            except Exception as e:
                log('[WARN]', f"YOLO warm-up failed: {e}")
                return
            _WARMED_MODELS.add(id(self.model))
            log('[INIT]', f"YOLO model loaded and warmed up in {time.time() - start_time:.2f}s")

    def detect_locomotives(self, frame):
        """
        Detect all locomotives using YOLO.

        Returns:
            detections: dict {class_id: {'pos': (x,y), 'bbox': (x1,y1,x2,y2) or OBB points, 'conf': float, 'name': str}}
        """
        # Guard: reject None/empty frames before inference (prevents crashes on corrupted streams)
        if frame is None or frame.size == 0:
            return {}

        # Performance tracking: start timer
        start_time = time.time()

        # Run inference (imgsz, confidence, and IoU from the stored configuration)
        # cast: ultralytics stubs type YOLO.__call__ poorly (inferred Tensor);
        # at runtime it returns a list of Results objects (see docs/computer_vision.md).
        results = cast(Any, self.model(frame, conf=self.confidence_threshold, iou=self.iou_threshold, imgsz=self.yolo_imgsz, verbose=False))

        detections = {}  # {class_id: {'pos': (x,y), 'bbox': bbox_data, 'conf': float, 'name': str}}

        for result in results:
            if self.yolo_obb:
                # OBB mode: Oriented Bounding Boxes
                boxes = result.obb if hasattr(result, 'obb') else result.boxes
                if boxes is None or len(boxes) == 0:
                    continue  # Skip if no detections
                for box in boxes:
                    # OBB format: box.xyxyxyxy = 4 corner points [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                    if hasattr(box, 'xyxyxyxy'):
                        points = box.xyxyxyxy[0].cpu().numpy()  # Shape (4, 2): 4 corners
                        # Calculate center as average of 4 corners
                        center_x = int(points[:, 0].mean())
                        center_y = int(points[:, 1].mean())
                        bbox_data = tuple(points.flatten().astype(int))  # Flatten to 8 values
                    else:
                        # Fallback to xywhr format if xyxyxyxy not available
                        xywhr = box.xywhr[0].cpu().numpy()  # [cx, cy, w, h, rotation]
                        center_x = int(xywhr[0])
                        center_y = int(xywhr[1])
                        bbox_data = tuple(xywhr.astype(float))

                    conf = float(box.conf[0])
                    cls = int(box.cls[0])

                    # Get class name (e.g., "7_E656_239")
                    class_name = CLASS_NAMES.get(cls, f"Unknown_{cls}")

                    # Store detection (keep highest confidence if multiple)
                    if cls not in detections or conf > detections[cls]['conf']:
                        detections[cls] = {
                            'pos': (center_x, center_y),
                            'bbox': bbox_data,
                            'conf': conf,
                            'name': class_name
                        }
            else:
                # Standard mode: axis-aligned bounding boxes
                boxes = result.boxes
                if boxes is None or len(boxes) == 0:
                    continue  # Skip if no detections
                for box in boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    conf = float(box.conf[0])
                    cls = int(box.cls[0])

                    # Calculate center point
                    center_x = int((x1 + x2) / 2)
                    center_y = int((y1 + y2) / 2)
                    bbox_data = (int(x1), int(y1), int(x2), int(y2))

                    # Get class name (e.g., "7_E656_239")
                    class_name = CLASS_NAMES.get(cls, f"Unknown_{cls}")

                    # Store detection (keep highest confidence if multiple)
                    if cls not in detections or conf > detections[cls]['conf']:
                        detections[cls] = {
                            'pos': (center_x, center_y),
                            'bbox': bbox_data,
                            'conf': conf,
                            'name': class_name
                        }

        # === PERFORMANCE TRACKING ===
        # Calculate FPS (inference time)
        inference_time = time.time() - start_time
        fps = 1.0 / inference_time if inference_time > 0 else 0
        self.performance_stats['fps_history'].append(fps)

        # Track confidence per DCC address (NOT YOLO class - model switching compatibility!)
        for cls, det in detections.items():
            dcc_address = YOLO_CLASS_TO_DCC.get(cls)
            if dcc_address:
                self.performance_stats['confidence_history'][dcc_address].append(det['conf'])

        # Miss detection (expected locos not detected)
        expected_locos = set(ADDRESS_TO_CLASS.values())  # All YOLO classes we trained
        detected_locos = set(detections.keys())
        missed_locos = expected_locos - detected_locos
        if missed_locos:
            self.performance_stats['miss_count'] += 1

        self.performance_stats['detection_count'] += 1
        self.performance_stats['last_update'] = time.time()

        return detections

    def calculate_delta_t_centralized(self, consist_id: int):
        """
        Centralized dT calculation with support for asymmetric and symmetric gate timing.

        Args:
            consist_id: Consist ID (10, 11, etc.)

        Called once per frame after all gate detection points updated.

        GATE TIMING MODES:
        - Asymmetric (gate_assignment defined): dT = adjust_loco@adj_gate - reference_loco@ref_gate
        - Symmetric (gate_assignment null): dT = lead@gate_i - rear@gate_j (cross-gate, both directions)

        UNIVERSAL INTERPRETATION (both modes):
        - dT > 0: reference passes first → adjust too slow → speed up adjust
        - dT < 0: adjust passes first → adjust too fast → slow down adjust
        """
        consist_info = self.consist_config[consist_id]
        cdata = self.consist_data[consist_id]
        gate_ids = consist_info['gate_ids']
        lead_addr = consist_info['lead_address']
        rear_addr = consist_info['rear_address']
        gate_assignment = consist_info.get('gate_assignment')

        # Require exactly 2 gates for timing
        if len(gate_ids) != 2:
            return  # Not configured for dual-gate timing

        g1, g2 = gate_ids[0], gate_ids[1]

        # === ASYMMETRIC MODE: Single direction only ===
        if gate_assignment:
            # Get gate IDs from assignment
            ref_gate = gate_assignment.get('reference')
            adj_gate = gate_assignment.get('adjust')
            ref_loco = consist_info['reference_loco']
            adj_loco = consist_info['adjust_loco']

            # Determine which role (lead/rear) matches reference/adjust
            if ref_loco == lead_addr:
                ref_ts = cdata['gate_timestamps']['lead'].get(ref_gate)
            else:  # ref_loco == rear_addr
                ref_ts = cdata['gate_timestamps']['rear'].get(ref_gate)

            if adj_loco == lead_addr:
                adj_ts = cdata['gate_timestamps']['lead'].get(adj_gate)
            else:  # adj_loco == rear_addr
                adj_ts = cdata['gate_timestamps']['rear'].get(adj_gate)

            # Calculate if both timestamps available
            if ref_ts is not None and adj_ts is not None:
                max_t = max(ref_ts, adj_ts)

                # Fresh timestamp check
                if (max_t > cdata['last_delta_t_time'] and
                    ref_ts > cdata['last_delta_t_time'] and
                    adj_ts > cdata['last_delta_t_time']):
                    # CRITICAL: Same logic as symmetric mode
                    # dT = adjust_ts - reference_ts (consistent with symmetric cross-gate)
                    # dT > 0: reference passes first → adjust too slow → speed up adjust
                    # dT < 0: adjust passes first → adjust too fast → slow down adjust
                    delta_t = adj_ts - ref_ts

                    # Sanity check
                    if abs(delta_t) > self.delta_t_max_threshold:
                        current_time = time.time()
                        should_print = (
                            cdata['last_ignored_delta_t1'] is None or
                            abs(delta_t - cdata['last_ignored_delta_t1']) > 0.01 or
                            (current_time - cdata['last_ignored_delta_t1_time']) > 5.0
                        )
                        if should_print:
                            log('[WARN]', f"C{consist_id}: Ignored dT = {delta_t:+.3f}s (|dT| > {self.delta_t_max_threshold}s)")
                            cdata['last_ignored_delta_t1'] = delta_t
                            cdata['last_ignored_delta_t1_time'] = current_time
                    else:
                        cdata['delta_t'] = delta_t
                        cdata['delta_t_type'] = f"L{ref_loco}G{ref_gate}-L{adj_loco}G{adj_gate}"
                        cdata['gate_crossing_count'] += 1
                        cdata['last_delta_t_time'] = max_t
                        log('[GATE]', f"C{consist_id} Asymmetric: L{ref_loco}G{ref_gate}-L{adj_loco}G{adj_gate} | dT={cdata['delta_t']:+.3f}s")
            return  # Asymmetric mode: only one calculation

        # === SYMMETRIC MODE: Cross-gate timing (both directions valid) ===

        # Check 1: dT₁ = lead@G1 - rear@G2 (cross-gate timing)
        lead_g1_ts = cdata['gate_timestamps']['lead'].get(g1)
        rear_g2_ts = cdata['gate_timestamps']['rear'].get(g2)

        if lead_g1_ts is not None and rear_g2_ts is not None:
            max_t1 = max(lead_g1_ts, rear_g2_ts)

            # Calculate only if BOTH timestamps are fresh (prevents mixing laps)
            if (max_t1 > cdata['last_delta_t_time'] and
                lead_g1_ts > cdata['last_delta_t_time'] and
                rear_g2_ts > cdata['last_delta_t_time']):
                delta_t1 = lead_g1_ts - rear_g2_ts

                # Sanity check: ignore impossible dT values (outliers from video lag)
                if abs(delta_t1) > self.delta_t_max_threshold:
                    # Throttle spam: only print if value changed significantly or 5s passed
                    current_time = time.time()
                    should_print = (
                        cdata['last_ignored_delta_t1'] is None or
                        abs(delta_t1 - cdata['last_ignored_delta_t1']) > 0.01 or  # Changed from 1.0 to 0.01 (dedupe identical values)
                        (current_time - cdata['last_ignored_delta_t1_time']) > 5.0
                    )
                    if should_print:
                        log('[WARN]', f"C{consist_id}: Ignored dT1={delta_t1:+.3f}s (|dT| > {self.delta_t_max_threshold}s)")
                        cdata['last_ignored_delta_t1'] = delta_t1
                        cdata['last_ignored_delta_t1_time'] = current_time
                else:
                    cdata['delta_t'] = delta_t1
                    cdata['delta_t_type'] = f"L{lead_addr}G{g1}-L{rear_addr}G{g2}"
                    cdata['gate_crossing_count'] += 1
                    cdata['last_delta_t_time'] = max_t1
                    log('[GATE]', f"C{consist_id} Cross-gate: L{lead_addr}G{g1}-L{rear_addr}G{g2} | dT={cdata['delta_t']:+.3f}s")
                    return  # Calculated, done

        # Check 2: dT₂ = lead@G2 - rear@G1 (cross-gate timing)
        lead_g2_ts = cdata['gate_timestamps']['lead'].get(g2)
        rear_g1_ts = cdata['gate_timestamps']['rear'].get(g1)

        if lead_g2_ts is not None and rear_g1_ts is not None:
            max_t2 = max(lead_g2_ts, rear_g1_ts)

            # Calculate only if BOTH timestamps are fresh (prevents mixing laps)
            if (max_t2 > cdata['last_delta_t_time'] and
                lead_g2_ts > cdata['last_delta_t_time'] and
                rear_g1_ts > cdata['last_delta_t_time']):
                delta_t2 = lead_g2_ts - rear_g1_ts

                # Sanity check: ignore impossible dT values (outliers from video lag)
                if abs(delta_t2) > self.delta_t_max_threshold:
                    # Throttle spam: only print if value changed significantly or 5s passed
                    current_time = time.time()
                    should_print = (
                        cdata['last_ignored_delta_t2'] is None or
                        abs(delta_t2 - cdata['last_ignored_delta_t2']) > 0.01 or  # Changed from 1.0 to 0.01 (dedupe identical values)
                        (current_time - cdata['last_ignored_delta_t2_time']) > 5.0
                    )
                    if should_print:
                        log('[WARN]', f"C{consist_id}: Ignored dT2={delta_t2:+.3f}s (|dT| > {self.delta_t_max_threshold}s)")
                        cdata['last_ignored_delta_t2'] = delta_t2
                        cdata['last_ignored_delta_t2_time'] = current_time
                else:
                    cdata['delta_t'] = delta_t2
                    cdata['delta_t_type'] = f"L{lead_addr}G{g2}-L{rear_addr}G{g1}"
                    cdata['gate_crossing_count'] += 1
                    cdata['last_delta_t_time'] = max_t2
                    log('[GATE]', f"C{consist_id} Cross-gate: L{lead_addr}G{g2}-L{rear_addr}G{g1} | dT={cdata['delta_t']:+.3f}s")

    def update(self, frame):
        """
        Update tracking with new frame for ALL consists (config-driven).

        Returns:
            dict with tracking data (positions, delta_t, detections)
        """
        detections = self.detect_locomotives(frame)

        # Loop over all consists (config-driven)
        for consist_id, consist_info in self.consist_config.items():
            lead_class = consist_info['lead_class_id']
            rear_class = consist_info['rear_class_id']

            # Get detection data
            lead_data = detections.get(lead_class)
            rear_data = detections.get(rear_class)

            lead_pos = lead_data['pos'] if lead_data else None
            rear_pos = rear_data['pos'] if rear_data else None

            # Update positions always (including None to hide marker when lost)
            self.consist_data[consist_id]['lead_pos'] = lead_pos
            self.consist_data[consist_id]['rear_pos'] = rear_pos

            # Gate timing detection (only if gates configured)
            if consist_info['gate_ids']:
                self._update_gate_timing(consist_id, lead_pos, rear_pos)

        # Build return dict with backward-compatible keys (c10, c11)
        result = {
            'detections': detections  # Full detection data for video overlay
        }

        # Add per-consist data
        for consist_id in self.consist_data.keys():
            cdata = self.consist_data[consist_id]
            result[f'c{consist_id}'] = {
                'lead': cdata['lead_pos'],
                'rear': cdata['rear_pos']
            }
            result[f'c{consist_id}_delta_t'] = cdata['delta_t']
            result[f'c{consist_id}_delta_t_type'] = cdata['delta_t_type']
            result[f'c{consist_id}_gate_crossings'] = cdata['gate_crossing_count']

        # Backward compatibility: delta_t = C11 dT (for now)
        if 11 in self.consist_data:
            result['delta_t'] = self.consist_data[11]['delta_t']
            result['delta_t_type'] = self.consist_data[11]['delta_t_type']
            result['gate_crossings'] = self.consist_data[11]['gate_crossing_count']

        return result

    def _update_gate_timing(self, consist_id: int, lead_pos, rear_pos):
        """
        Update gate timing detection for specified consist (generic method).

        Args:
            consist_id: Consist ID (10, 11, etc.)
            lead_pos: Lead locomotive position (x, y) or None
            rear_pos: Rear locomotive position (x, y) or None
        """
        consist_info = self.consist_config[consist_id]
        gate_ids = consist_info['gate_ids']
        cdata = self.consist_data[consist_id]

        # Loop over all gates assigned to this consist
        for gate_id in gate_ids:
            if gate_id not in self.gates:
                continue  # Gate not configured in gates array

            gate = self.gates[gate_id]

            # === LEAD LOCO ===
            in_gate = is_point_in_gate(lead_pos, gate)
            if in_gate and not cdata['gate_states']['lead'][gate_id]:
                # Rising edge: loco just entered gate
                timestamp = time.time()
                cdata['gate_timestamps']['lead'][gate_id] = timestamp
                cdata['gate_states']['lead'][gate_id] = True
                # IMMEDIATE LOG: show lead loco passing gate WITH COORDINATES
                lead_addr = consist_info['lead_address']
                timestamp_str = time.strftime('%H:%M:%S', time.localtime(timestamp))
                gate_center = (gate['center_x'], gate['center_y'])
                if self.debug_enabled:
                    log('[GATE]', f"C{consist_id}: Loco {lead_addr} (LEAD) passed G{gate_id} at {timestamp_str}.{int((timestamp % 1) * 1000):03d} | pos={lead_pos}, gate_center={gate_center}, gate_size={gate['width']}x{gate['height']}")
            elif lead_pos is not None:
                # Re-arm only when seen outside: a dropped detection inside the gate
                # must not count as an exit, or the reappearance overwrites the first passage.
                cdata['gate_states']['lead'][gate_id] = False

            # === REAR LOCO ===
            in_gate = is_point_in_gate(rear_pos, gate)
            if in_gate and not cdata['gate_states']['rear'][gate_id]:
                # Rising edge: loco just entered gate
                timestamp = time.time()
                cdata['gate_timestamps']['rear'][gate_id] = timestamp
                cdata['gate_states']['rear'][gate_id] = True
                # IMMEDIATE LOG: show rear loco passing gate WITH COORDINATES
                rear_addr = consist_info['rear_address']
                timestamp_str = time.strftime('%H:%M:%S', time.localtime(timestamp))
                gate_center = (gate['center_x'], gate['center_y'])
                if self.debug_enabled:
                    log('[GATE]', f"C{consist_id}: Loco {rear_addr} (REAR) passed G{gate_id} at {timestamp_str}.{int((timestamp % 1) * 1000):03d} | pos={rear_pos}, gate_center={gate_center}, gate_size={gate['width']}x{gate['height']}")
            elif rear_pos is not None:
                cdata['gate_states']['rear'][gate_id] = False

        # Centralized dT calculation (called once per frame after all gate detection points)
        self.calculate_delta_t_centralized(consist_id)

    def get_delta_t_status(self, consist_id: int):
        """
        Get dT status: SYNCED | WARNING | CRITICAL for specified consist.

        Args:
            consist_id: Consist ID (10, 11, etc.)

        Returns:
            'SYNCED' | 'WARNING' | 'CRITICAL' | None
        """
        if consist_id not in self.consist_data:
            return None

        delta_t = self.consist_data[consist_id]['delta_t']
        if delta_t is None:
            return None

        dt_abs = abs(delta_t)
        if dt_abs < self.threshold_warning:
            return 'SYNCED'
        elif dt_abs < self.threshold_critical:
            return 'WARNING'
        else:
            return 'CRITICAL'

    def get_performance_stats(self):
        """
        Returns performance stats with confidence keyed by DCC address.
        This ensures analytics data remains consistent across model changes (OBB ↔ Standard).

        Returns:
            dict with avg_fps, avg_confidence (per DCC address), miss_rate
        """
        return {
            'avg_fps': mean(self.performance_stats['fps_history']) if self.performance_stats['fps_history'] else 0,
            'avg_confidence': {
                dcc_addr: mean(hist) if hist else 0
                for dcc_addr, hist in self.performance_stats['confidence_history'].items()
            },  # Returns {1: 0.87, 5: 0.76, 7: 0.91, 8: 0.65} - DCC addresses, not YOLO classes
            'miss_rate': self.performance_stats['miss_count'] / max(self.performance_stats['detection_count'], 1)
        }
