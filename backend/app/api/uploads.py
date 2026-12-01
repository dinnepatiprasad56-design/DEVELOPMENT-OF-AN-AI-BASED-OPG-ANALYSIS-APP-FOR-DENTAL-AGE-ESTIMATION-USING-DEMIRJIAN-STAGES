"""OPG image upload and scan retrieval API routes."""

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status

from app.schemas.analysis import OPGScanOut, UploadCompleteRequest
from app.security import AuthenticatedUser, get_current_user
from app.services.analysis_service import AnalysisService

router = APIRouter(prefix="/opg", tags=["OPG Uploads"])
service = AnalysisService()


@router.post("/upload", response_model=OPGScanOut, status_code=status.HTTP_201_CREATED)
async def upload_opg_image(
    patientId: str = Form(...),
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Upload and validate a JPG, JPEG, or PNG OPG image through the shared backend."""
    content = await file.read()
    return service.register_uploaded_scan(
        user=user,
        patient_id=patientId,
        filename=file.filename or "opg_scan.png",
        content_type=file.content_type or "image/png",
        file_bytes=content,
    )


@router.post("/upload/complete", response_model=OPGScanOut, status_code=status.HTTP_201_CREATED)
async def complete_opg_upload(
    payload: UploadCompleteRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Register an OPG image uploaded directly to Firebase Storage by Android or Web."""
    return service.complete_external_upload(user=user, payload=payload)


@router.get("/{scan_id}", response_model=OPGScanOut)
async def get_opg_scan(scan_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    return service.get_scan(user, scan_id)


@router.get("/{scan_id}/image")
async def get_opg_image_binary(scan_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    payload, media_type = service.get_scan_image_bytes(user, scan_id)
    return Response(content=payload, media_type=media_type)
