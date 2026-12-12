from pathlib import Path
from typing import Any


class ImageFeatureExtractor:
    """Extracts measurable external visual features from a component image using OpenCV."""

    @staticmethod
    def extract(image_path: str | Path) -> dict[str, Any]:
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Component image not found at '{image_path}'.")

        try:
            import cv2  # noqa: PLC0415
            import numpy as np  # noqa: PLC0415
        except ImportError:
            return {
                "opencv_available": False,
                "dark_burn_pixel_ratio": 0.0,
                "oxidation_tint_ratio": 0.0,
                "edge_density": 0.0,
                "laplacian_sharpness": 0.0,
                "mean_brightness": 0.0,
                "visual_only_limitation": (
                    "Visual image features reflect external surface appearance only and cannot verify "
                    "internal electrical functionality."
                ),
            }

        bgr = cv2.imread(str(path))
        if bgr is None:
            raise ValueError(f"OpenCV could not decode component image at '{image_path}'.")

        resized = cv2.resize(bgr, (256, 256), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)

        total_pixels = float(gray.size)

        # Dark char / thermal discoloration mask (low value & low-mid saturation)
        burn_mask = (hsv[:, :, 2] < 45) & (hsv[:, :, 1] < 140)
        dark_burn_ratio = float(np.sum(burn_mask) / total_pixels)

        # Greenish-teal copper oxidation or rusty corrosion tint in HSV
        teal_ox = (hsv[:, :, 0] >= 35) & (hsv[:, :, 0] <= 95) & (hsv[:, :, 1] > 45) & (hsv[:, :, 2] > 40)
        rust_ox = (hsv[:, :, 0] <= 22) & (hsv[:, :, 1] > 90) & (hsv[:, :, 2] > 40) & (hsv[:, :, 2] < 190)
        oxidation_ratio = float(np.sum(teal_ox | rust_ox) / total_pixels)

        edges = cv2.Canny(gray, 70, 170)
        edge_density = float(np.sum(edges > 0) / total_pixels)

        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        mean_brightness = float(np.mean(gray) / 255.0)

        return {
            "opencv_available": True,
            "dark_burn_pixel_ratio": round(dark_burn_ratio, 4),
            "oxidation_tint_ratio": round(oxidation_ratio, 4),
            "edge_density": round(edge_density, 4),
            "laplacian_sharpness": round(laplacian_var, 2),
            "mean_brightness": round(mean_brightness, 4),
            "visual_only_limitation": (
                "Visual image features reflect external surface appearance only and cannot verify "
                "internal electrical functionality."
            ),
        }
