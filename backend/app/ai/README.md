# AI Model Assets & Training Integration Guide

## Current Status
- **Deep Learning Weights Loaded:** `False` (`NOT_TRAINED_WEIGHTS_MISSING`)
- **Prepared Model Architecture:** `DemirjianStageNet` in `backend/app/ai/stage_classifier.py`
  - Input shape: `(B, 1, 128, 64)` normalized single-tooth grayscale radiograph crop
  - Output logits: `(B, 9)` mapping to `['0', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']`
- **Expected Checkpoint Paths:**
  - `backend/models/demirjian_stage_classifier.pt` (PyTorch state dict or checkpoint dict with `state_dict`, `training_dataset`, and `validation_metrics`)
  - `backend/models/mandibular_tooth_detector.pt` (optional learned detector checkpoint)

## Runtime Behavior Without Trained Weights
- **No fabricated predictions or random outputs are ever generated.**
- OpenCV preprocessing (`grayscale`, `bilateralFilter`, `CLAHE`, mild unsharp refinement) and mandibular left 7-tooth (`31–37`) ROI segmentation run deterministically on the uploaded OPG image.
- Initial stage indicators fall back to deterministic OpenCV morphometric descriptors (`mineralizedAreaRatio`, `verticalFillRatio`, crown/root intensity ratio), explicitly tagged with `trainedModelLoaded: false` and `modelConfidence: null`.
- Clinicians can review each extracted tooth crop and confirm/update Demirjian stages `0, A–H` via `PUT /analysis/{analysis_id}/stages`, after which the exact Demirjian (1973) sex-specific maturity score and dental age are recalculated.
