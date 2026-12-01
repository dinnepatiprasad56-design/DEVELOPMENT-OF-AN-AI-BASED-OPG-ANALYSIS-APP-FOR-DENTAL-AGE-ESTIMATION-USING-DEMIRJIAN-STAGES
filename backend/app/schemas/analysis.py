"""Schemas for OPG uploads, ROI selection, Demirjian analysis, and reports."""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


DemirjianStage = Literal["0", "A", "B", "C", "D", "E", "F", "G", "H"]
ToothCode = Literal["31", "32", "33", "34", "35", "36", "37"]


class QualityMetrics(BaseModel):
    width: int
    height: int
    aspectRatio: float
    meanIntensity: float
    contrastStd: float
    sharpnessLaplacianVar: float
    clippedDarkRatio: float
    clippedBrightRatio: float
    passed: bool
    warnings: List[str] = Field(default_factory=list)


class UploadCompleteRequest(BaseModel):
    scanId: Optional[str] = None
    patientId: str
    filename: str
    contentType: str
    sizeBytes: int = Field(..., gt=0)
    storagePath: str
    downloadUrl: Optional[str] = None
    checksumSha256: Optional[str] = None


class OPGScanOut(BaseModel):
    id: str
    ownerUid: str
    patientId: str
    patientReferenceId: Optional[str] = None
    filename: str
    contentType: str
    sizeBytes: int
    storagePath: str
    storageProvider: str
    firebaseMirrored: bool = False
    imageEndpoint: str
    quality: Optional[QualityMetrics] = None
    createdAt: str


class MandibularROI(BaseModel):
    x: float = Field(0.50, ge=0.0, le=0.95, description="Normalized left coordinate (0..1)")
    y: float = Field(0.48, ge=0.0, le=0.95, description="Normalized top coordinate (0..1)")
    width: float = Field(0.42, gt=0.05, le=1.0, description="Normalized width (0..1)")
    height: float = Field(0.42, gt=0.05, le=1.0, description="Normalized height (0..1)")
    rotationDeg: float = Field(0.0, ge=-45.0, le=45.0)
    side: Literal["mandibular_left", "mandibular_right", "custom"] = "mandibular_left"


class AnalysisStartRequest(BaseModel):
    patientId: str
    scanId: str
    methodology: Literal["demirjian_7_tooth"] = "demirjian_7_tooth"
    sexOverride: Optional[Literal["male", "female"]] = None
    roi: MandibularROI = Field(default_factory=MandibularROI)
    manualStages: Optional[Dict[ToothCode, DemirjianStage]] = None


class ToothStageUpdateRequest(BaseModel):
    stages: Dict[ToothCode, DemirjianStage]
    clinicianNotes: Optional[str] = Field(default=None, max_length=600)


class ToothMorphologyFeatures(BaseModel):
    crownIntensityMean: float
    rootIntensityMean: float
    apicalGradient: float
    pulpDarkRatio: float
    mineralizedAreaRatio: float
    edgeDensity: float
    verticalFillRatio: float


class ToothAnalysisItem(BaseModel):
    fdiCode: ToothCode
    toothSymbol: str
    toothName: str
    bboxNormalized: List[float]
    cropUrl: str
    predictedStage: DemirjianStage
    stageDescription: str
    selfWeightedScore: float
    stageSource: Literal["clinician_verified", "deterministic_opencv_morphometry", "dl_model"]
    modelConfidence: Optional[float] = None
    morphology: ToothMorphologyFeatures


class AnalysisStatusOut(BaseModel):
    id: str
    ownerUid: str
    patientId: str
    scanId: str
    status: Literal["QUEUED", "PROCESSING", "COMPLETED", "FAILED"]
    progressPercent: int
    currentStep: str
    errorMessage: Optional[str] = None
    createdAt: str
    updatedAt: str


class AnalysisResultOut(BaseModel):
    id: str
    ownerUid: str
    patientId: str
    patientReferenceId: str
    patientDisplayLabel: str
    patientSex: Literal["male", "female"]
    chronologicalAgeYears: Optional[float] = None
    scanId: str
    methodology: str
    status: str
    createdAt: str
    updatedAt: str
    completedAt: Optional[str] = None
    roi: MandibularROI
    originalImageUrl: str
    preprocessedImageUrl: str
    overlayImageUrl: str
    toothCrops: List[ToothAnalysisItem]
    totalMaturityScore: float
    estimatedDentalAgeYears: Optional[float] = None
    ageRangeYears: Optional[str] = None
    ageDifferenceYears: Optional[float] = None
    aiModelStatus: str
    trainedModelLoaded: bool
    modelConfidence: Optional[float] = None
    classificationMethod: str
    dlModelDetails: Dict[str, Any]
    preprocessingSummary: Dict[str, Any]
    limitations: List[str]
    disclaimer: str
    clinicianNotes: Optional[str] = None
    reportUrl: str
