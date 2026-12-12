from pathlib import Path
from typing import Any

from ai_engine.config import AIConfig, resolve_ai_path
from ai_engine.schemas import BoundingBox, DetectedComponent


_EXTERNAL_CLASS_MAP: dict[str, tuple[str, str]] = {
    "ram": ("RAM", "RAM"),
    "ram slot": ("RAM", "RAM Slot"),
    "memory": ("RAM", "RAM"),
    "cpu": ("CPU", "CPU"),
    "cpu socket": ("CPU", "CPU Socket"),
    "processor": ("CPU", "CPU"),
    "motherboard": ("Motherboard", "Motherboard"),
    "pcie slot": ("Motherboard", "PCIe Slot"),
    "capacitor": ("Capacitor", "Capacitor"),
    "electrolytic capacitor": ("Capacitor", "Electrolytic Capacitor"),
    "resistor": ("Resistor", "Resistor"),
    "potentiometer": ("Resistor", "Potentiometer"),
    "circuit board": ("Circuit board", "Circuit Board"),
    "pcb": ("Circuit board", "Circuit Board"),
    "ic": ("Circuit board", "IC Chip"),
    "clock": ("Circuit board", "Clock Oscillator"),
    "diode": ("Circuit board", "Diode"),
    "transistor": ("Circuit board", "Transistor"),
    "led": ("Circuit board", "LED"),
    "buzzer": ("Circuit board", "Buzzer"),
    "display": ("Circuit board", "Display Module"),
    "heatsink": ("Circuit board", "Heatsink"),
    "power supply component": ("Power supply component", "Power Supply Component"),
    "power connector": ("Power supply component", "Power Connector"),
    "battery": ("Power supply component", "Battery"),
    "transformer": ("Power supply component", "Transformer"),
    "fuse": ("Power supply component", "Fuse"),
    "relay": ("Power supply component", "Relay"),
    "inductor": ("Power supply component", "Inductor"),
    "switch": ("Power supply component", "Switch"),
    "button": ("Power supply component", "Button"),
    "storage device": ("Storage device", "Storage Device"),
    "ssd": ("Storage device", "SSD"),
    "hdd": ("Storage device", "HDD"),
    "connector": ("Connector", "Connector"),
    "pins": ("Connector", "Pin Header"),
    "pads": ("Connector", "Solder Pads"),
    "electronic cable": ("Electronic cable", "Electronic Cable"),
    "cables": ("Electronic cable", "Electronic Cable"),
    "cable": ("Electronic cable", "Electronic Cable"),
}


class YOLOComponentDetector:
    """Ultralytics YOLO wrapper for electronic component localization."""

    def __init__(self, config: AIConfig) -> None:
        self.config = config
        self._model: Any = None

    def _normalize_class(self, raw_name: str, fallback_category: str) -> tuple[str, str]:
        normalized = (raw_name or "").strip().lower()
        if normalized in _EXTERNAL_CLASS_MAP:
            return _EXTERNAL_CLASS_MAP[normalized]
        for canon in self.config.component_classes:
            if canon.lower() == normalized:
                return canon, canon
        return fallback_category, (raw_name.strip().title() if raw_name and raw_name.strip() else fallback_category)

    def check_availability(self) -> tuple[bool, str | None]:
        """Verify whether trained YOLO weights and the ultralytics runtime are available."""
        if self.config.model_mode == "disabled":
            return False, "AI detection is disabled by configuration."

        weights = resolve_ai_path(self.config.yolo_model_path)
        if not weights.exists() or not weights.is_file():
            return (
                False,
                f"Model training or weight configuration pending: trained YOLO weights not found at '{weights}'.",
            )

        try:
            import ultralytics  # noqa: F401, PLC0415
        except ImportError:
            return (
                False,
                "Required 'ultralytics' YOLO inference package is not installed in this environment.",
            )

        return True, None

    def load_model(self) -> bool:
        available, _ = self.check_availability()
        if not available:
            return False
        from ultralytics import YOLO  # noqa: PLC0415

        weights = resolve_ai_path(self.config.yolo_model_path)
        self._model = YOLO(str(weights))
        return True

    def detect(self, image_array: Any, width: int, height: int) -> list[DetectedComponent]:
        available, reason = self.check_availability()
        if not available:
            raise RuntimeError(reason or "YOLO component detection model is unavailable.")

        if self._model is None and not self.load_model():
            raise RuntimeError(f"Failed to load YOLO weights at '{self.config.yolo_model_path}'.")

        results = self._model.predict(
            source=image_array,
            conf=self.config.detection_confidence_threshold,
            iou=self.config.iou_threshold,
            imgsz=self.config.image_size,
            verbose=False,
        )

        detections: list[DetectedComponent] = []
        boxes = results[0].boxes if results and len(results) > 0 else []
        for box in boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]

            default_name = (
                self.config.component_classes[cls_id]
                if 0 <= cls_id < len(self.config.component_classes)
                else "Circuit board"
            )
            raw_category = str(getattr(self._model, "names", {}).get(cls_id, default_name))
            category, display_prefix = self._normalize_class(raw_category, default_name)
            canonical_cls_id = (
                self.config.component_classes.index(category)
                if category in self.config.component_classes
                else cls_id
            )
            detections.append(
                DetectedComponent(
                    class_id=canonical_cls_id,
                    label=f"{display_prefix} #{len(detections) + 1}",
                    category=category,
                    confidence=round(conf, 4),
                    bbox=BoundingBox.from_xyxy(x1, y1, x2, y2, img_width=width, img_height=height),
                )
            )
        return detections

    @staticmethod
    def summarize_confidence(detections: list[DetectedComponent]) -> dict[str, float | int]:
        if not detections:
            return {"count": 0, "mean_confidence": 0.0, "min_confidence": 0.0, "max_confidence": 0.0}
        confs = [float(d.confidence) for d in detections]
        return {
            "count": len(confs),
            "mean_confidence": round(sum(confs) / len(confs), 4),
            "min_confidence": round(min(confs), 4),
            "max_confidence": round(max(confs), 4),
        }
