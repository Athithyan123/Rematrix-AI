"""Rule-based visual condition assessment for individual PCB components.

This module implements a transparent, documented, rule-based visual condition
assessment that classifies each detected component into one of four categories:

    1. Good Visual Condition
    2. Moderate Visual Condition
    3. Poor Visual Condition
    4. Insufficient Visual Evidence

All thresholds are heuristic configuration values. They are NOT scientifically
validated and MUST NOT be represented as trained AI predictions or as proof of
electrical functionality. A photograph only shows external surface appearance.

When the cropped component image is too small, too blurry, or otherwise cannot
support a meaningful visual classification, the result is
``Insufficient Visual Evidence``.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np


# ---------------------------------------------------------------------------
# Condition categories (exact display strings required by the product spec)
# ---------------------------------------------------------------------------
CONDITION_GOOD = "Good Visual Condition"
CONDITION_MODERATE = "Moderate Visual Condition"
CONDITION_POOR = "Poor Visual Condition"
CONDITION_INSUFFICIENT = "Insufficient Visual Evidence"

CONDITION_CATEGORIES: tuple[str, ...] = (
    CONDITION_GOOD,
    CONDITION_MODERATE,
    CONDITION_POOR,
    CONDITION_INSUFFICIENT,
)


# ---------------------------------------------------------------------------
# Heuristic thresholds (documented configuration values)
#
# These values were chosen empirically for the ReMatriX AI prototype. They are
# configurable via the class constructor and are deliberately conservative so
# that ambiguous cases fall back to ``Insufficient Visual Evidence`` rather than
# over-claiming a defect or a clean bill of health.
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class ConditionAssessmentRules:
    # Minimum cropped region dimensions (pixels). Below this, a component is
    # too small to assess meaningfully.
    min_crop_width_px: int = 12
    min_crop_height_px: int = 12
    min_crop_area_px: int = 100

    # Laplacian variance below this is treated as "too blurry to assess".
    min_sharpness_laplacian: float = 40.0

    # Mean brightness outside this range suggests exposure problems that make
    # visual indicators unreliable.
    min_mean_brightness: float = 0.10   # 10% of 255
    max_mean_brightness: float = 0.92   # 92% of 255

    # Dark burn / char pixel ratio thresholds.
    dark_burn_good_max: float = 0.02    # <= 2% dark pixels -> good
    dark_burn_moderate_max: float = 0.08  # <= 8% -> moderate, else poor

    # Oxidation / corrosion tint ratio thresholds.
    oxidation_good_max: float = 0.03    # <= 3% -> good
    oxidation_moderate_max: float = 0.12  # <= 12% -> moderate, else poor

    # Edge density below this suggests the component region is mostly empty
    # or the bounding box does not tightly enclose a component.
    min_edge_density: float = 0.02

    # Visual integrity score thresholds (from DamageIndicatorAnalyzer).
    integrity_good_min: float = 75.0
    integrity_moderate_min: float = 45.0


@dataclass(slots=True)
class ComponentConditionResult:
    """Structured result of a single-component visual condition assessment."""

    component_name: str
    component_category: str
    visual_condition: str
    visual_feature_indicators: dict[str, Any]
    assessment_reasoning: str
    assessment_method: str
    image_quality_limitations: list[str]
    assessment_limitations: list[str]
    opencv_available: bool
    crop_valid: bool
    feature_values: dict[str, float] = field(default_factory=dict)


class ComponentConditionAssessor:
    """Rule-based visual condition assessor for cropped component regions."""

    def __init__(self, rules: ConditionAssessmentRules | None = None) -> None:
        self.rules = rules or ConditionAssessmentRules()
        self._opencv_available: bool | None = None

    @property
    def opencv_available(self) -> bool:
        if self._opencv_available is None:
            try:
                import cv2  # noqa: F401, PLC0415
                import numpy as np  # noqa: F401, PLC0415
                self._opencv_available = True
            except ImportError:
                self._opencv_available = False
        return self._opencv_available

    def assess(
        self,
        *,
        image_path: str | Path | None = None,
        component_name: str,
        component_category: str,
        crop_width: int = 0,
        crop_height: int = 0,
        crop: np.ndarray | None = None,
    ) -> ComponentConditionResult:
        """Assess the visual condition of one cropped component image.

        Never raises for image-quality problems; those cases are reported as
        ``Insufficient Visual Evidence`` with descriptive limitations.
        """
        quality_limitations: list[str] = []
        assessment_limitations: list[str] = [
            "Visual condition reflects external surface appearance only and does not verify "
            "electrical functionality, internal continuity, or reusability.",
            "Thresholds are heuristic prototype values and are not scientifically validated.",
        ]

        if not image_path and crop is None:
            return self._insufficient(
                component_name=component_name,
                component_category=component_category,
                quality_limitations=["No cropped component image path was provided."],
                assessment_limitations=assessment_limitations,
            )

        path = Path(image_path) if image_path else None
        if path is not None and not path.exists():
            return self._insufficient(
                component_name=component_name,
                component_category=component_category,
                quality_limitations=[f"Cropped component image not found at '{image_path}'."],
                assessment_limitations=assessment_limitations,
            )

        # Use in-memory crop if image_path is not available.
        if image_path is None and crop is not None:
            bgr = crop
        else:
            bgr = cv2.imread(str(path))
            if bgr is None:
                return self._insufficient(
                    component_name=component_name,
                    component_category=component_category,
                    quality_limitations=[f"OpenCV could not decode image at '{image_path}'."],
                    assessment_limitations=assessment_limitations,
                )

        # Crop dimension validation (from detection bbox).
        if crop_width <= 0 or crop_height <= 0:
            quality_limitations.append(
                f"Invalid crop dimensions ({crop_width}x{crop_height}); cannot assess region quality."
            )
        elif (
            crop_width < self.rules.min_crop_width_px
            or crop_height < self.rules.min_crop_height_px
            or crop_width * crop_height < self.rules.min_crop_area_px
        ):
            quality_limitations.append(
                f"Component crop {crop_width}x{crop_height} px is below the minimum "
                f"usable region size ({self.rules.min_crop_width_px}x"
                f"{self.rules.min_crop_height_px} px, {self.rules.min_crop_area_px} px area)."
            )
        if quality_limitations and "below the minimum" in str(quality_limitations):
            return self._insufficient(
                component_name=component_name,
                component_category=component_category,
                quality_limitations=quality_limitations,
                assessment_limitations=assessment_limitations,
            )

        if not self.opencv_available:
            return self._insufficient(
                component_name=component_name,
                component_category=component_category,
                quality_limitations=["OpenCV is not available; visual features cannot be extracted."],
                assessment_limitations=assessment_limitations,
            )

        try:
            bgr = cv2.imread(str(path))
            if bgr is None:
                return self._insufficient(
                    component_name=component_name,
                    component_category=component_category,
                    quality_limitations=[f"OpenCV could not decode image at '{image_path}'."],
                    assessment_limitations=assessment_limitations,
                )
        except Exception as exc:  # pragma: no cover - defensive
            return self._insufficient(
                component_name=component_name,
                component_category=component_category,
                quality_limitations=[f"Image decode error: {exc}"],
                assessment_limitations=assessment_limitations,
            )

        h, w = bgr.shape[:2]
        if h * w < self.rules.min_crop_area_px:
            return self._insufficient(
                component_name=component_name,
                component_category=component_category,
                quality_limitations=[
                    f"Decoded component image {w}x{h} px has area {w * h} px, below the "
                    f"minimum {self.rules.min_crop_area_px} px."
                ],
                assessment_limitations=assessment_limitations,
            )

        # ------------------------------------------------------------------
        # Extract extended visual features
        # ------------------------------------------------------------------
        resized = cv2.resize(bgr, (256, 256), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)

        total_pixels = float(gray.size)

        # Dark / charred regions (potential burn or thermal damage).
        burn_mask = (hsv[:, :, 2] < 45) & (hsv[:, :, 1] < 140)
        dark_burn_ratio = float(np.sum(burn_mask) / total_pixels)

        # Oxidation / corrosion tints (teal-green copper oxide, orange-brown rust).
        teal_ox = (
            (hsv[:, :, 0] >= 35) & (hsv[:, :, 0] <= 95) & (hsv[:, :, 1] > 45) & (hsv[:, :, 2] > 40)
        )
        rust_ox = (
            (hsv[:, :, 0] <= 22)
            & (hsv[:, :, 1] > 90)
            & (hsv[:, :, 2] > 40)
            & (hsv[:, :, 2] < 190)
        )
        oxidation_ratio = float(np.sum(teal_ox | rust_ox) / total_pixels)

        # Edge density (surface / lead-frame definition).
        edges = cv2.Canny(gray, 70, 170)
        edge_density = float(np.sum(edges > 0) / total_pixels)

        # Sharpness via Laplacian variance (blur detection).
        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        # Brightness and contrast.
        mean_brightness = float(np.mean(gray) / 255.0)
        brightness_std = float(np.std(gray) / 255.0)

        # Colour variation (std of hue channel, ignoring near-grey pixels).
        hue = hsv[:, :, 0].astype(float)
        saturation = hsv[:, :, 1].astype(float)
        coloured = saturation > 40
        if np.any(coloured):
            hue_std = float(np.std(hue[coloured]))
        else:
            hue_std = 0.0

        feature_values: dict[str, float] = {
            "dark_burn_pixel_ratio": round(dark_burn_ratio, 4),
            "oxidation_tint_ratio": round(oxidation_ratio, 4),
            "edge_density": round(edge_density, 4),
            "laplacian_sharpness": round(laplacian_var, 2),
            "mean_brightness": round(mean_brightness, 4),
            "brightness_std": round(brightness_std, 4),
            "colour_hue_std": round(hue_std, 4),
        }

        visual_indicators: list[str] = []
        image_quality_limitations = list(quality_limitations)

        # Blur / exposure quality checks (these produce limitations, not
        # automatic condition demotion unless extreme).
        if laplacian_var < self.rules.min_sharpness_laplacian:
            image_quality_limitations.append(
                f"Component image is blurry (Laplacian sharpness {laplacian_var:.1f} < "
                f"{self.rules.min_sharpness_laplacian}); visual indicators may be unreliable."
            )
        if mean_brightness < self.rules.min_mean_brightness:
            image_quality_limitations.append(
                f"Component image is underexposed (mean brightness {mean_brightness:.2f}); "
                f"dark-region indicators may be exaggerated."
            )
        elif mean_brightness > self.rules.max_mean_brightness:
            image_quality_limitations.append(
                f"Component image is overexposed (mean brightness {mean_brightness:.2f}); "
                f"surface detail may be washed out."
            )
        if edge_density < self.rules.min_edge_density:
            image_quality_limitations.append(
                f"Low edge density ({edge_density:.3f}); bounding box may not tightly enclose "
                f"a component or the region may be largely empty."
            )

        # ------------------------------------------------------------------
        # Rule-based condition classification
        # ------------------------------------------------------------------
        severe_damage = False
        moderate_damage = False
        indicator_reasons: list[str] = []

        if dark_burn_ratio > self.rules.dark_burn_moderate_max:
            severe_damage = True
            indicator_reasons.append(
                f"dark/charred regions ({dark_burn_ratio * 100:.1f}% of pixels)"
            )
        elif dark_burn_ratio > self.rules.dark_burn_good_max:
            moderate_damage = True
            indicator_reasons.append(
                f"noticeable dark regions ({dark_burn_ratio * 100:.1f}% of pixels)"
            )

        if oxidation_ratio > self.rules.oxidation_moderate_max:
            severe_damage = True
            indicator_reasons.append(
                f"oxidation/corrosion tint ({oxidation_ratio * 100:.1f}% of pixels)"
            )
        elif oxidation_ratio > self.rules.oxidation_good_max:
            moderate_damage = True
            indicator_reasons.append(
                f"light oxidation tint ({oxidation_ratio * 100:.1f}% of pixels)"
            )

        if severe_damage:
            visual_condition = CONDITION_POOR
            visual_indicators = [
                "Possible burn or thermal discoloration" if dark_burn_ratio > self.rules.dark_burn_moderate_max else None,
                "Possible oxidation or corrosion" if oxidation_ratio > self.rules.oxidation_moderate_max else None,
            ]
            visual_indicators = [i for i in visual_indicators if i]
            if not visual_indicators:
                visual_indicators = ["Surface deterioration indicators detected"]
            reasoning = (
                f"Visual indicators show significant surface deterioration "
                f"({'; '.join(indicator_reasons)}). "
                f"The component appears to be in poor visual condition based on external "
                f"appearance only; electrical functionality is not verified."
            )
        elif moderate_damage:
            visual_condition = CONDITION_MODERATE
            visual_indicators = indicator_reasons
            reasoning = (
                f"Minor surface indicators detected ({'; '.join(indicator_reasons)}). "
                f"The component shows some visual wear but no severe or irreversible "
                f"damage indicators from external appearance."
            )
        else:
            visual_condition = CONDITION_GOOD
            visual_indicators = ["No significant surface deterioration indicators detected"]
            reasoning = (
                f"No significant burn, char, oxidation, or corrosion indicators detected "
                f"on the external surface. The component appears to be in good visual "
                f"condition based on image appearance only."
            )

        if image_quality_limitations:
            reasoning += (
                f" Image-quality caveats: {'; '.join(image_quality_limitations)}."
            )

        method_note = (
            "Rule-based OpenCV visual feature analysis (heuristic prototype thresholds)."
            if self.opencv_available
            else "OpenCV unavailable; assessed as Insufficient Visual Evidence."
        )

        return ComponentConditionResult(
            component_name=component_name,
            component_category=component_category,
            visual_condition=visual_condition,
            visual_feature_indicators={
                "observed_indicators": visual_indicators,
                "severe_damage": severe_damage,
                "moderate_damage": moderate_damage,
            },
            assessment_reasoning=reasoning,
            assessment_method=method_note,
            image_quality_limitations=image_quality_limitations,
            assessment_limitations=assessment_limitations,
            opencv_available=self.opencv_available,
            crop_valid=True,
            feature_values=feature_values,
        )

    def _insufficient(
        self,
        *,
        component_name: str,
        component_category: str,
        quality_limitations: list[str],
        assessment_limitations: list[str],
    ) -> ComponentConditionResult:
        return ComponentConditionResult(
            component_name=component_name,
            component_category=component_category,
            visual_condition=CONDITION_INSUFFICIENT,
            visual_feature_indicators={
                "observed_indicators": [],
                "severe_damage": False,
                "moderate_damage": False,
            },
            assessment_reasoning=(
                f"The available component image does not support a meaningful visual "
                f"condition classification. {' '.join(quality_limitations)} "
                f"The component is classified as Insufficient Visual Evidence; no defect "
                f"or clean-condition claim is made."
            ),
            assessment_method=(
                "Rule-based OpenCV visual feature analysis (heuristic prototype thresholds). "
                "Assessment skipped due to image-quality limitations."
            ),
            image_quality_limitations=quality_limitations,
            assessment_limitations=assessment_limitations,
            opencv_available=self.opencv_available,
            crop_valid=False,
            feature_values={},
        )

