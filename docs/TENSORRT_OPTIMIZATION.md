# TensorRT, ONNX and CoreML: the exported model

The trained YOLO model is exported to a format the host can run fast, and the tracker picks it
up by file name, without a code change. This page is the export procedure and the traps.

## Why export

PyTorch inference on the layout was slow enough that the boxes trailed the locomotives by
seconds, and gate timing inherited the delay. A compiled export, FP16 on the GPU, brought
inference to a few milliseconds and the boxes onto the locomotives. Measured 2026-09-10,
inference only at `imgsz` 640: 3.9 ms median on the PC's RTX 2060 Super with TensorRT, 5.2 ms on
the Mac's M5 Pro with CoreML (full table in `docs/COMPUTER_VISION.md`, Performance).

## Loader priority

`backend/tracking/yolo_tracker.py` looks for the base name the config selects (`best` or
`best_obb`, from `tracking.yolo_obb`) in `scripts/models/` and takes the first that loads:
`.engine` (TensorRT), `.mlpackage` (CoreML), `.onnx`, `.pt`. A format that exists but fails to
load (a TensorRT engine on a machine without CUDA, an engine built for another GPU) falls through
to the next with a warning. That is how one checkout runs on both hosts: the PC finds its engine,
the Mac skips it and finds the CoreML package.

Nothing else needs to change after an export: restart the backend and read the log line that
names the format in use.

## Export

`scripts/utils/export_tensorrt.py` reads the config for the active model, exports it with FP16
on GPU 0, and writes the `.engine` next to the `.pt`. Run it on the host that will run the model,
from the project root, with the virtualenv active; it takes a couple of minutes, most of it
TensorRT compiling for that specific GPU.

Key properties of the result:

- **The engine is GPU and driver specific.** Another GPU, another TensorRT major version or a
  large driver update means exporting again. This is the main reason the engine is not committed.
- **FP16 is the point**: half the memory, and the accuracy loss measured under 0.1% mAP, invisible
  on this task. `half=False` throws the speed away.
- **First inference is slow** while the engine warms up; compare timings after a few frames.
- **Rollback is deleting the file**: remove the `.engine` and the next start falls back to
  `.onnx` or `.pt`.

## The trap: an exported OBB model detects nothing

The exports do not carry the ultralytics task metadata. Loading an OBB engine or ONNX without
saying so makes ultralytics treat it as a plain detector: the output shape does not match, no
boxes are produced, and nothing raises. Silent zero detections after an export are this, not a
broken model.

The tracker therefore passes the task explicitly on every load (`task='obb'` or `task='detect'`
from `tracking.yolo_obb`). Keep it that way when touching model loading.

The ONNX export was added before TensorRT for exactly this reason: it is the intermediate step
that made the metadata problem visible, and it stays as the fallback between engine and `.pt`.

## When to re-export

After retraining the model, after changing GPU or a major CUDA/driver update. Not for
configuration changes (confidence, IoU, `imgsz`, gates): those are read at startup.

## Troubleshooting

- **Export fails with a CUDA error**: update the NVIDIA driver, then retry.
- **"TensorRT not found"**: install `tensorrt`, or upgrade `ultralytics`, which bundles it.
- **The backend does not use the engine**: check the file name matches the configured base name,
  then the backend log for which format was selected and why the previous one was rejected.
- **Inference slower than before**: warm-up frames, another GPU selected (`nvidia-smi`), or an
  export without FP16.
