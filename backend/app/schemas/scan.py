from datetime import datetime
from typing import Any
from pydantic import BaseModel, computed_field


class PCBScanRead(BaseModel):
    id: str
    owner_id: str
    analysis_id: str | None = None
    board_name: str
    board_type: str
    image_filename: str
    mime_type: str
    file_size_bytes: int
    sha256_checksum: str
    image_width: int | None = None
    image_height: int | None = None
    status: str
    model_mode: str | None = None
    analysis_message: str | None = None
    annotated_image_path: str | None = None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def has_annotated_image(self) -> bool:
        return bool(self.annotated_image_path)


class ScanAnalysisResponse(BaseModel):
    scan_id: str
    analysis_id: str | None = None
    status: str
    ai_available: bool
    model_mode: str
    message: str | None = None
    detected_count: int
    total_component_count: int
    component_names: list[str]
    bounding_boxes: list[dict[str, Any]]
    confidence_scores: list[float]
    confidence_summary: dict[str, Any]
    has_annotated_image: bool
    components: list[dict[str, Any]]
    recovery_summary: dict[str, Any]
