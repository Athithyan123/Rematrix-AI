from pathlib import Path
from typing import Any

from ai_engine.schemas import DetectedComponent

# BGR color palette per component class for crisp OpenCV annotations
CLASS_COLOR_PALETTE_BGR: tuple[tuple[int, int, int], ...] = (
    (129, 185, 16),   # Emerald
    (45, 131, 20),    # Dark Forest Green
    (11, 158, 245),   # Amber
    (246, 130, 59),   # Sky Blue
    (216, 114, 168),  # Violet
    (68, 68, 239),    # Coral Red
    (168, 179, 20),   # Teal
    (36, 191, 251),   # Gold
    (182, 114, 244),  # Pink
    (148, 163, 184),  # Slate
)


class ComponentAnnotator:
    """Draws bounding boxes, component names, and confidence scores onto images using OpenCV."""

    @staticmethod
    def annotate_and_save(
        source_image_path: str | Path,
        output_image_path: str | Path,
        detections: list[DetectedComponent],
    ) -> Path:
        import cv2  # noqa: PLC0415

        image = cv2.imread(str(source_image_path))
        if image is None:
            raise ValueError(f"OpenCV could not read image '{source_image_path}' for annotation.")

        height, width = image.shape[:2]
        thickness = max(2, int(round(max(width, height) / 450)))
        font_scale = max(0.38, min(0.9, max(width, height) / 1350.0))
        text_thickness = 1 if max(width, height) < 700 else max(1, thickness - 1)

        for det in detections:
            color = CLASS_COLOR_PALETTE_BGR[det.class_id % len(CLASS_COLOR_PALETTE_BGR)]
            b = det.bbox
            if (
                b.x_center_norm is not None
                and b.y_center_norm is not None
                and b.width_norm is not None
                and b.height_norm is not None
            ):
                cx = b.x_center_norm * width
                cy = b.y_center_norm * height
                bw = b.width_norm * width
                bh = b.height_norm * height
                x1 = max(0, int(round(cx - bw / 2.0)))
                y1 = max(0, int(round(cy - bh / 2.0)))
                x2 = min(width - 1, int(round(cx + bw / 2.0)))
                y2 = min(height - 1, int(round(cy + bh / 2.0)))
            else:
                x1 = max(0, int(round(b.x1)))
                y1 = max(0, int(round(b.y1)))
                x2 = min(width - 1, int(round(b.x2)))
                y2 = min(height - 1, int(round(b.y2)))

            cv2.rectangle(image, (x1, y1), (x2, y2), color, thickness)

            display_name = det.label.split(" #")[0].strip() or det.category
            caption = f"{display_name} {det.confidence * 100:.1f}%"
            (txt_w, txt_h), baseline = cv2.getTextSize(
                caption, cv2.FONT_HERSHEY_SIMPLEX, font_scale, text_thickness
            )
            label_left = max(0, min(x1, width - txt_w - 11))
            label_top = max(0, y1 - txt_h - baseline - 6)
            cv2.rectangle(
                image,
                (label_left, label_top),
                (min(width - 1, label_left + txt_w + 10), label_top + txt_h + baseline + 6),
                color,
                -1,
            )
            cv2.putText(
                image,
                caption,
                (label_left + 5, label_top + txt_h + 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                (255, 255, 255),
                text_thickness,
                cv2.LINE_AA,
            )

        out_path = Path(output_image_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(out_path), image):
            raise IOError(f"Failed to write annotated image to '{out_path}'.")
        return out_path
