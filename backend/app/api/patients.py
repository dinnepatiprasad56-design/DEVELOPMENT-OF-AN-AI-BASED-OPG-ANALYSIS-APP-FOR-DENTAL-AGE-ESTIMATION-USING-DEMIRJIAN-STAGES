"""Patient management API routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

from app.schemas.patient import PatientCreate, PatientOut, PatientUpdate
from app.security import AuthenticatedUser, get_current_user
from app.services.patient_service import PatientService

router = APIRouter(prefix="/patients", tags=["Patients"])
service = PatientService()


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
async def create_patient(payload: PatientCreate, user: AuthenticatedUser = Depends(get_current_user)):
    return service.create_patient(user, payload)


@router.get("", response_model=List[PatientOut])
async def list_patients(
    search: Optional[str] = Query(default=None),
    user: AuthenticatedUser = Depends(get_current_user),
):
    return service.list_patients(user, search=search)


@router.get("/{patient_id}", response_model=PatientOut)
async def get_patient(patient_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    return service.get_patient(user, patient_id)


@router.put("/{patient_id}", response_model=PatientOut)
async def update_patient(
    patient_id: str,
    payload: PatientUpdate,
    user: AuthenticatedUser = Depends(get_current_user),
):
    return service.update_patient(user, patient_id, payload)
