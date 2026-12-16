"""YOLO online data augmentation configuration."""

from dataclasses import asdict, dataclass


@dataclass(slots=True)
class YOLOAugmentationConfig:
    """Hyperparameters for Ultralytics YOLO online image/box augmentation."""

    hsv_h: float = 0.015
    hsv_s: float = 0.6
    hsv_v: float = 0.4
    degrees: float = 15.0
    translate: float = 0.1
    scale: float = 0.4
    shear: float = 2.0
    flipud: float = 0.2
    fliplr: float = 0.5
    mosaic: float = 0.8
    mixup: float = 0.1

    def to_dict(self) -> dict[str, float]:
        return asdict(self)
