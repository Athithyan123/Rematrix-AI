from typing import Any

from ai_engine.config import AIConfig, resolve_ai_path
from ai_engine.schemas import DetectedComponent


class PyTorchDefectClassifier:
    """PyTorch CNN surface defect & solder-burn classifier on cropped component ROIs."""

    def __init__(self, config: AIConfig) -> None:
        self.config = config
        self._model: Any = None
        self._device: str = "cpu"

    def _resolve_device(self) -> str:
        if self.config.device != "auto":
            return self.config.device
        try:
            import torch  # noqa: PLC0415

            return "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            return "cpu"

    def load_model(self) -> bool:
        weights = resolve_ai_path(self.config.pytorch_defect_model_path)
        if not weights.exists() or not weights.is_file():
            return False
        import torch  # noqa: PLC0415

        self._device = self._resolve_device()
        self._model = torch.jit.load(str(weights), map_location=self._device)
        self._model.eval()
        return True

    def inspect_crop(self, detection: DetectedComponent, roi_crop: Any | None) -> DetectedComponent:
        weights = resolve_ai_path(self.config.pytorch_defect_model_path)
        if self.config.model_mode == "weights" or (self.config.model_mode == "auto" and weights.exists()):
            if self._model is None and not self.load_model():
                if self.config.model_mode == "weights":
                    raise FileNotFoundError(
                        f"PyTorch defect model not found at '{self.config.pytorch_defect_model_path}'."
                    )
            elif roi_crop is not None and self._model is not None:
                import cv2  # noqa: PLC0415
                import torch  # noqa: PLC0415

                resized = cv2.resize(roi_crop, (224, 224))
                tensor = (
                    torch.from_numpy(resized).permute(2, 0, 1).float().unsqueeze(0) / 255.0
                ).to(self._device)
                with torch.no_grad():
                    logits = self._model(tensor)
                    probs = torch.softmax(logits, dim=-1).squeeze(0).cpu().tolist()
                defect_prob = float(1.0 - probs[0])
                detection.defect_probability = round(defect_prob, 4)
                detection.surface_condition = "INTACT" if defect_prob < 0.25 else "THERMAL_DAMAGE"
                detection.crop_features = {
                    "pin_integrity": round(1.0 - defect_prob * 0.6, 3),
                    "thermal_burn_index": round(defect_prob * 0.85, 3),
                    "oxidation_ratio": round(defect_prob * 0.45, 3),
                    "package_intactness": round(1.0 - defect_prob * 0.3, 3),
                }
                return detection

        # Compute deterministic OpenCV crop surface cues when trained defect CNN weights are pending
        thermal_ratio = 0.05
        oxidation_ratio = 0.05
        if roi_crop is not None:
            try:
                import cv2  # noqa: PLC0415
                import numpy as np  # noqa: PLC0415

                hsv = cv2.cvtColor(roi_crop, cv2.COLOR_BGR2HSV)
                dark_mask = hsv[:, :, 2] < 45
                ox_mask = (hsv[:, :, 0] >= 10) & (hsv[:, :, 0] <= 28) & (hsv[:, :, 1] > 70)
                thermal_ratio = float(np.mean(dark_mask))
                oxidation_ratio = float(np.mean(ox_mask))
            except Exception:
                pass

        category_prior = {
            "RAM": (0.08, "INTACT"),
            "CPU": (0.09, "INTACT"),
            "Motherboard": (0.14, "INTACT"),
            "Capacitor": (0.22, "MINOR_OXIDATION"),
            "Resistor": (0.12, "INTACT"),
            "Circuit board": (0.15, "INTACT"),
            "Power supply component": (0.24, "SOLDER_STRESS"),
            "Storage device": (0.11, "INTACT"),
            "Connector": (0.18, "MINOR_OXIDATION"),
            "Electronic cable": (0.14, "INTACT"),
        }
        base_prob, base_condition = category_prior.get(detection.category, (0.15, "INTACT"))
        defect_prob = round(min(0.95, max(0.03, base_prob * 0.55 + thermal_ratio * 0.35 + oxidation_ratio * 0.25)), 4)

        if thermal_ratio > 0.35 or defect_prob >= 0.45:
            condition = "THERMAL_DAMAGE"
        elif oxidation_ratio > 0.20:
            condition = "MINOR_OXIDATION"
        else:
            condition = base_condition

        detection.defect_probability = defect_prob
        detection.surface_condition = condition
        detection.crop_features = {
            "pin_integrity": round(max(0.1, 1.0 - defect_prob * 0.6), 3),
            "thermal_burn_index": round(min(1.0, max(defect_prob * 0.7, thermal_ratio)), 3),
            "oxidation_ratio": round(min(1.0, max(defect_prob * 0.4, oxidation_ratio)), 3),
            "package_intactness": round(max(0.15, 1.0 - defect_prob * 0.3), 3),
        }
        return detection
