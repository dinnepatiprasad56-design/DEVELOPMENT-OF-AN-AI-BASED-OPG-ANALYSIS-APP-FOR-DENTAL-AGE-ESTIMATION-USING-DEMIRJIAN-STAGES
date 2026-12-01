"""OPG Demirjian analysis job, results, visualization artifacts, and stage review routes."""

from typing import List

from fastapi import APIRouter, Depends, Response

from app.schemas.analysis import (
    AnalysisResultOut,
    AnalysisStartRequest,
    AnalysisStatusOut,
    ToothStageUpdateRequest,
)
from app.security import AuthenticatedUser, get_current_user
from app.services.analysis_service import AnalysisService

router = APIRouter(prefix="/analysis", tags=["Demirjian Analysis"])
service = AnalysisService()


@router.post("/start", response_model=AnalysisStatusOut)
async def start_analysis(payload: AnalysisStartRequest, user: AuthenticatedUser = Depends(get_current_user)):
    return service.start_analysis(user, payload)


@router.get("/list", response_model=List[AnalysisStatusOut])
async def list_analyses(user: AuthenticatedUser = Depends(get_current_user)):
    return service.list_analyses(user)


@router.get("/status/{analysis_id}", response_model=AnalysisStatusOut)
async def get_analysis_status(analysis_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    return service.get_analysis_status(user, analysis_id)


@router.get("/result/{analysis_id}", response_model=AnalysisResultOut)
async def get_analysis_result(analysis_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    return service.get_analysis_result(user, analysis_id)


@router.put("/{analysis_id}/stages", response_model=AnalysisResultOut)
async def update_tooth_stages(
    analysis_id: str,
    payload: ToothStageUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    """Clinician verification/adjustment of mandibular tooth Demirjian stages (31-37)."""
    return service.update_tooth_stages(user, analysis_id, payload)


@router.get("/{analysis_id}/artifact/{artifact_name}")
async def get_analysis_artifact(
    analysis_id: str,
    artifact_name: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    data = service.get_artifact_bytes(user, analysis_id, artifact_name)
    return Response(content=data, media_type="image/png")
