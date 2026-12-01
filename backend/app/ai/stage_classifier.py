"""PyTorch Demirjian stage classifier interface and transparent OpenCV morphometric baseline."""

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn

from app.config import get_settings
from app.schemas.analysis import DemirjianStage, ToothMorphologyFeatures

logger = logging.getLogger("opg_backend.stage_classifier")

STAGE_CLASSES: List[DemirjianStage] = ["0", "A", "B", "C", "D", "E", "F", "G", "H"]


class DemirjianStageNet(nn.Module):
    """
    Convolutional neural network architecture prepared for Demirjian tooth stage classification (0, A-H).

    Input tensor: (B, 1, 128, 64) normalized tooth radiograph crop.
    Output logits: (B, 9) corresponding to STAGE_CLASSES = ['0', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'].
    """

    def __init__(self, num_classes: int = 9) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((4, 2)),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(128 * 4 * 2, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.2),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))


class DemirjianClassifierRegistry:
    """Inspects and loads trained PyTorch checkpoints when present without fabricating DL predictions."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.model: Optional[DemirjianStageNet] = None
        self.weights_loaded: bool = False
        self.metadata: Dict[str, Any] = self._inspect_assets()

    def _inspect_assets(self) -> Dict[str, Any]:
        cls_path = self.settings.classifier_weights
        det_path = self.settings.detector_weights

        info: Dict[str, Any] = {
            "architecture": "DemirjianStageNet (3-block Conv2d + BatchNorm + AdaptiveAvgPool2d -> 9-class A-H/0 head)",
            "inputDimensions": [1, 1, 128, 64],
            "outputClasses": STAGE_CLASSES,
            "classifierWeightsPath": str(cls_path),
            "detectorWeightsPath": str(det_path),
            "classifierWeightsPresent": cls_path.exists(),
            "detectorWeightsPresent": det_path.exists(),
            "trainingDataset": None,
            "validationMetrics": None,
            "trainingStatus": "NOT_TRAINED_WEIGHTS_MISSING",
        }

        if cls_path.exists():
            try:
                checkpoint = torch.load(str(cls_path), map_location="cpu", weights_only=True)
                model = DemirjianStageNet(num_classes=len(STAGE_CLASSES))
                state_dict = checkpoint.get("state_dict", checkpoint) if isinstance(checkpoint, dict) else checkpoint
                model.load_state_dict(state_dict)
                model.eval()
                self.model = model
                self.weights_loaded = True
                info["trainingStatus"] = "TRAINED_WEIGHTS_LOADED"
                if isinstance(checkpoint, dict):
                    info["trainingDataset"] = checkpoint.get("training_dataset")
                    info["validationMetrics"] = checkpoint.get("validation_metrics")
            except Exception as exc:
                logger.error("Failed loading trained classifier weights %s: %s", cls_path, exc)
                info["trainingStatus"] = f"WEIGHT_LOAD_ERROR: {type(exc).__name__}"

        return info

    def classify_tooth(
        self,
        crop_gray: np.ndarray,
        morphology: ToothMorphologyFeatures,
        manual_stage: Optional[DemirjianStage] = None,
    ) -> Tuple[DemirjianStage, str, Optional[float]]:
        """
        Determine tooth stage honestly:
        1. Clinician-verified input takes precedence.
        2. Trained PyTorch model inference runs only when verified weights exist on disk.
        3. Otherwise, runs deterministic OpenCV morphometric estimation (confidence=None, clearly labeled).
        """
        if manual_stage is not None:
            return manual_stage, "clinician_verified", None

        if self.weights_loaded and self.model is not None:
            resized = np.asarray(crop_gray, dtype=np.float32) / 255.0
            tensor = torch.from_numpy(resized).unsqueeze(0).unsqueeze(0)
            tensor = torch.nn.functional.interpolate(tensor, size=(128, 64), mode="bilinear", align_corners=False)
            with torch.no_grad():
                logits = self.model(tensor)
                probs = torch.softmax(logits, dim=-1).squeeze(0)
                idx = int(torch.argmax(probs).item())
                conf = round(float(probs[idx].item()), 4)
            return STAGE_CLASSES[idx], "dl_model", conf

        stage = deterministic_morphometric_stage(morphology)
        return stage, "deterministic_opencv_morphometry", None


def deterministic_morphometric_stage(m: ToothMorphologyFeatures) -> DemirjianStage:
    """
    Deterministic OpenCV rule-based preliminary stage indicator from mineralized fill,
    root/crown intensity ratio, and apical gradient.

    Explicitly NOT a Deep Learning prediction; intended solely as a structured preliminary
    assessment pending trained model weights or clinician stage confirmation.
    """
    if m.mineralizedAreaRatio < 0.08 or m.verticalFillRatio < 0.12:
        return "0"

    root_to_crown = m.rootIntensityMean / max(m.crownIntensityMean, 0.05)
    # Composite mineralization progress index bounded deterministically in [0, 1]
    maturity_index = (
        0.42 * min(max(m.verticalFillRatio, 0.0), 1.0)
        + 0.30 * min(max(m.mineralizedAreaRatio, 0.0), 1.0)
        + 0.28 * min(max(root_to_crown / 1.15, 0.0), 1.0)
    )

    if maturity_index < 0.24:
        return "A"
    if maturity_index < 0.33:
        return "B"
    if maturity_index < 0.42:
        return "C"
    if maturity_index < 0.52:
        return "D"
    if maturity_index < 0.62:
        return "E"
    if maturity_index < 0.72:
        return "F"
    if maturity_index < 0.83:
        return "G"
    return "H"
