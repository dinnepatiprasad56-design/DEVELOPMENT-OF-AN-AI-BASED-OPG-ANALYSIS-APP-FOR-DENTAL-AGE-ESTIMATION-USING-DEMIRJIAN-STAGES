"""Shared analysis history and dashboard summary routes."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query

from app.security import AuthenticatedUser, get_current_user
from app.services.analysis_service import AnalysisService
from app.services.patient_service import PatientService

router = APIRouter(tags=["History & Dashboard"])
analysis_service = AnalysisService()
patient_service = PatientService()


@router.get("/history")
async def get_history(
    search: Optional[str] = Query(default=None),
    user: AuthenticatedUser = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return analysis_service.list_history(user, search=search)


@router.get("/history/{patient_id}")
async def get_patient_history(
    patient_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    patient_service.get_patient(user, patient_id)
    return analysis_service.list_history(user, patient_id=patient_id)


@router.get("/dashboard/summary")
async def get_dashboard_summary(user: AuthenticatedUser = Depends(get_current_user)) -> Dict[str, Any]:
    patients = patient_service.list_patients(user)
    analyses = analysis_service.list_analyses(user)
    history = analysis_service.list_history(user)
    completed = sum(1 for a in analyses if a.get("status") == "COMPLETED")
    pending = sum(1 for a in analyses if a.get("status") in {"QUEUED", "PROCESSING"})
    failed = sum(1 for a in analyses if a.get("status") == "FAILED")

    return {
        "totalPatients": len(patients),
        "totalAnalyses": len(analyses),
        "completedAnalyses": completed,
        "pendingAnalyses": pending,
        "failedAnalyses": failed,
        "recentPatients": patients[:5],
        "recentAnalyses": history[:6],
    }
