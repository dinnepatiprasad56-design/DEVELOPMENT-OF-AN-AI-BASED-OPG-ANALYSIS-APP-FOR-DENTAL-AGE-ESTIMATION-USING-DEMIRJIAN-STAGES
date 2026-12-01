"""Schemas for user profiles and patient records."""

from typing import Literal, Optional

from pydantic import BaseModel, Field


class UserProfileOut(BaseModel):
    uid: str
    email: Optional[str] = None
    displayName: str
    role: str = "Clinician"
    institution: str = "Dental Diagnostic Unit"
    createdAt: str
    updatedAt: str


class UserProfileUpdate(BaseModel):
    displayName: Optional[str] = Field(default=None, min_length=2, max_length=80)
    role: Optional[str] = Field(default=None, max_length=60)
    institution: Optional[str] = Field(default=None, max_length=120)


class PatientCreate(BaseModel):
    referenceId: str = Field(..., min_length=2, max_length=40, description="Pseudonymized clinic/study patient reference ID")
    displayLabel: str = Field(..., min_length=2, max_length=80, description="Clinician reference label or initials")
    sex: Literal["male", "female"] = Field(..., description="Biological sex required for Demirjian 1973/1976 sex-specific tables")
    dateOfBirth: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    chronologicalAgeYears: Optional[float] = Field(default=None, ge=0.0, le=120.0)
    clinicalNotes: Optional[str] = Field(default=None, max_length=500)


class PatientUpdate(BaseModel):
    displayLabel: Optional[str] = Field(default=None, min_length=2, max_length=80)
    sex: Optional[Literal["male", "female"]] = None
    dateOfBirth: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    chronologicalAgeYears: Optional[float] = Field(default=None, ge=0.0, le=120.0)
    clinicalNotes: Optional[str] = Field(default=None, max_length=500)


class PatientOut(BaseModel):
    id: str
    ownerUid: str
    referenceId: str
    displayLabel: str
    sex: Literal["male", "female"]
    dateOfBirth: Optional[str] = None
    chronologicalAgeYears: Optional[float] = None
    clinicalNotes: Optional[str] = None
    analysisCount: int = 0
    lastAnalysisAt: Optional[str] = None
    latestDentalAgeYears: Optional[float] = None
    createdAt: str
    updatedAt: str
