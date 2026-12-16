from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import FileResponse
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_active_user
from app.db.mongodb import get_db
from app.schemas.common import MessageResponse
from app.schemas.scan import PCBScanRead, ScanAnalysisResponse
from app.services.ai_service import get_ai_service
from app.services.scan_service import (
    EWASTE_IMAGE_CATEGORIES,
    delete_owned_scan,
    get_owned_scan,
    list_owned_scans,
    resolve_annotated_image_path,
    resolve_scan_image_path,
    run_scan_analysis,
    save_pcb_scan,
    save_pcb_scan_batch,
    serialize_upload_doc,
)

router = APIRouter()


@router.get("/categories", response_model=list[str])
def list_image_categories() -> list[str]:
    """Return supported e-waste image categories."""
    return list(EWASTE_IMAGE_CATEGORIES)


@router.get("/ai-status")
def get_ai_availability() -> dict:
    """Report real AI model availability and supported target detection classes."""
    status_info = get_ai_service().get_status()
    return {
        "ai_available": status_info["ai_available"],
        "mode": status_info["mode"],
        "model_name": status_info.get("model_name"),
        "unavailable_reason": status_info.get("unavailable_reason"),
        "target_classes": status_info.get("target_classes", []),
        "model_class_names": status_info.get("model_class_names", []),
        "class_count": status_info.get("class_count"),
    }


@router.get("", response_model=list[PCBScanRead])
async def list_scans(
    limit: int = 25,
    offset: int = 0,
    category: str | None = None,
    status_filter: str | None = None,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[PCBScanRead]:
    """List uploaded e-waste scans belonging exclusively to the authenticated user."""
    scans = await list_owned_scans(
        db=db,
        owner_id=current_user["_id"],
        limit=limit,
        offset=offset,
        category=category,
        status_filter=status_filter,
    )
    return [serialize_upload_doc(scan) for scan in scans]


@router.post("/upload", response_model=PCBScanRead, status_code=status.HTTP_201_CREATED)
async def upload_scan(
    file: UploadFile = File(...),
    board_name: str | None = Form(default=None),
    board_type: str | None = Form(default="Circuit boards"),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> PCBScanRead:
    """Validate, securely store, and record a single e-waste image upload in MongoDB."""
    scan = await save_pcb_scan(
        db=db,
        owner=current_user,
        file=file,
        board_name=board_name,
        board_type=board_type,
    )
    return serialize_upload_doc(scan)


@router.post("/upload-batch", response_model=list[PCBScanRead], status_code=status.HTTP_201_CREATED)
async def upload_scan_batch(
    files: list[UploadFile] = File(...),
    board_type: str | None = Form(default="Circuit boards"),
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> list[PCBScanRead]:
    """Validate, securely store, and record multiple e-waste images in MongoDB."""
    scans = await save_pcb_scan_batch(
        db=db,
        owner=current_user,
        files=files,
        board_type=board_type,
    )
    return [serialize_upload_doc(scan) for scan in scans]


@router.get("/{scan_id}", response_model=PCBScanRead)
async def get_scan(
    scan_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> PCBScanRead:
    scan = await get_owned_scan(db=db, scan_or_analysis_id=scan_id, owner_id=current_user["_id"])
    return serialize_upload_doc(scan)


@router.get("/{scan_id}/image")
async def get_scan_image(
    scan_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> FileResponse:
    """Serve an uploaded e-waste image strictly to its authenticated owner."""
    scan = await get_owned_scan(db=db, scan_or_analysis_id=scan_id, owner_id=current_user["_id"])
    file_path = resolve_scan_image_path(scan)
    return FileResponse(path=str(file_path), media_type=scan["mime_type"], filename=scan["image_filename"])


@router.get("/{scan_id}/annotated-image")
async def get_scan_annotated_image(
    scan_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> FileResponse:
    """Serve the OpenCV bounding-box annotated image strictly to its authenticated owner."""
    scan = await get_owned_scan(db=db, scan_or_analysis_id=scan_id, owner_id=current_user["_id"])
    file_path = resolve_annotated_image_path(scan)
    return FileResponse(
        path=str(file_path),
        media_type="image/png",
        filename=f"annotated_{scan['image_filename']}",
    )


@router.delete("/{scan_id}", response_model=MessageResponse)
async def delete_scan(
    scan_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> MessageResponse:
    await delete_owned_scan(db=db, scan_id=scan_id, owner_id=current_user["_id"])
    return MessageResponse(message="Uploaded image and analysis record removed.")


@router.post("/{scan_id}/analyze", response_model=ScanAnalysisResponse)
async def analyze_scan(
    scan_id: str,
    db: AsyncDatabase = Depends(get_db),
    current_user: dict = Depends(get_current_active_user),
) -> ScanAnalysisResponse:
    scan = await get_owned_scan(db=db, scan_or_analysis_id=scan_id, owner_id=current_user["_id"])
    result = await run_scan_analysis(db=db, scan=scan)
    return ScanAnalysisResponse(**result)
