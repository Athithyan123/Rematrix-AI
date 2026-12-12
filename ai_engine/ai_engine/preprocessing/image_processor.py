from dataclasses import dataclass
from pathlib import Path
import struct
from typing import Any


@dataclass(slots=True)
class PreprocessedImage:
    width: int
    height: int
    image_array: Any | None
    preprocessing_applied: list[str]


def _read_image_dimensions_from_bytes(data: bytes) -> tuple[int, int]:
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return int(w), int(h)
    if data.startswith(b"\xff\xd8\xff"):
        idx = 2
        while idx + 4 < len(data):
            if data[idx] != 0xFF:
                idx += 1
                continue
            marker = data[idx + 1]
            if marker in {0xC0, 0xC1, 0xC2, 0xC3} and idx + 9 <= len(data):
                h, w = struct.unpack(">HH", data[idx + 5 : idx + 9])
                return int(w), int(h)
            if marker in {0xD8, 0xD9, 0x01} or (0xD0 <= marker <= 0xD7):
                idx += 2
                continue
            seg_len = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
            if seg_len < 2:
                break
            idx += 2 + seg_len
    return 0, 0


class PCBImagePreprocessor:
    """OpenCV & PyTorch preprocessing pipeline (resize, CLAHE glare removal, denoise, tensor normalization)."""

    def __init__(self, target_max_dim: int = 1280) -> None:
        self.target_max_dim = target_max_dim

    def load_and_enhance(self, image_path: str) -> PreprocessedImage:
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"E-waste image not found at '{image_path}'.")

        try:
            import cv2  # noqa: PLC0415
        except ImportError:
            w, h = _read_image_dimensions_from_bytes(path.read_bytes())
            return PreprocessedImage(
                width=w,
                height=h,
                image_array=None,
                preprocessing_applied=["opencv_unavailable_header_metadata_only"],
            )

        image = cv2.imread(str(path))
        if image is None:
            raise ValueError(f"OpenCV could not decode image at '{image_path}'.")

        height, width = image.shape[:2]
        scale = min(1.0, self.target_max_dim / max(width, height))
        if scale < 1.0:
            image = cv2.resize(
                image,
                (int(width * scale), int(height * scale)),
                interpolation=cv2.INTER_AREA,
            )
            height, width = image.shape[:2]

        # Apply CLAHE on L-channel in LAB space to reduce metallic/solder reflections
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l_chan, a_chan, b_chan = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced_l = clahe.apply(l_chan)
        enhanced_bgr = cv2.cvtColor(cv2.merge((enhanced_l, a_chan, b_chan)), cv2.COLOR_LAB2BGR)
        denoised = cv2.GaussianBlur(enhanced_bgr, (3, 3), 0)

        return PreprocessedImage(
            width=width,
            height=height,
            image_array=denoised,
            preprocessing_applied=["resize_aspect_preserve", "clahe_glare_reduction", "gaussian_denoise"],
        )

    @staticmethod
    def crop_roi(image_array: Any, x1: float, y1: float, x2: float, y2: float) -> Any | None:
        if image_array is None:
            return None
        h, w = image_array.shape[:2]
        ix1, iy1 = max(0, int(x1)), max(0, int(y1))
        ix2, iy2 = min(w, int(x2)), min(h, int(y2))
        if ix2 <= ix1 or iy2 <= iy1:
            return None
        return image_array[iy1:iy2, ix1:ix2]

    @staticmethod
    def to_pytorch_tensor(image_bgr: Any, size: int = 640) -> Any:
        """Convert BGR OpenCV image array into normalized PyTorch CHW float32 tensor."""
        import cv2  # noqa: PLC0415
        import torch  # noqa: PLC0415

        resized = cv2.resize(image_bgr, (size, size), interpolation=cv2.INTER_LINEAR)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        tensor = torch.from_numpy(rgb).permute(2, 0, 1).float() / 255.0
        return tensor.unsqueeze(0)
