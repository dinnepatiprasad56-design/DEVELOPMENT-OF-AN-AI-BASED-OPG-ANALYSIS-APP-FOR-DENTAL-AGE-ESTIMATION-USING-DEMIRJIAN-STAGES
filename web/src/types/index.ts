export type BiologicalSex = "male" | "female";
export type DemirjianStage = "0" | "A" | "B" | "C" | "D" | "E" | "F" | "G" | "H";
export type ToothCode = "31" | "32" | "33" | "34" | "35" | "36" | "37";

export interface UserProfile {
  uid: string;
  email?: string | null;
  displayName: string;
  role: string;
  institution: string;
  createdAt: string;
  updatedAt: string;
}

export interface Patient {
  id: string;
  ownerUid: string;
  referenceId: string;
  displayLabel: string;
  sex: BiologicalSex;
  dateOfBirth?: string | null;
  chronologicalAgeYears?: number | null;
  clinicalNotes?: string | null;
  analysisCount: number;
  lastAnalysisAt?: string | null;
  latestDentalAgeYears?: number | null;
  createdAt: string;
  updatedAt: string;
}

export interface QualityMetrics {
  width: number;
  height: number;
  aspectRatio: number;
  meanIntensity: number;
  contrastStd: number;
  sharpnessLaplacianVar: number;
  clippedDarkRatio: number;
  clippedBrightRatio: number;
  passed: boolean;
  warnings: string[];
}

export interface OPGScan {
  id: string;
  ownerUid: string;
  patientId: string;
  patientReferenceId?: string | null;
  filename: string;
  contentType: string;
  sizeBytes: number;
  storagePath: string;
  storageProvider: string;
  firebaseMirrored: boolean;
  imageEndpoint: string;
  quality?: QualityMetrics | null;
  createdAt: string;
}

export interface MandibularROI {
  x: number;
  y: number;
  width: number;
  height: number;
  rotationDeg: number;
  side: "mandibular_left" | "mandibular_right" | "custom";
}

export interface ToothMorphologyFeatures {
  crownIntensityMean: number;
  rootIntensityMean: number;
  apicalGradient: number;
  pulpDarkRatio: number;
  mineralizedAreaRatio: number;
  edgeDensity: number;
  verticalFillRatio: number;
}

export interface ToothAnalysisItem {
  fdiCode: ToothCode;
  toothSymbol: string;
  toothName: string;
  bboxNormalized: number[];
  cropUrl: string;
  predictedStage: DemirjianStage;
  stageDescription: string;
  selfWeightedScore: number;
  stageSource: "clinician_verified" | "deterministic_opencv_morphometry" | "dl_model";
  modelConfidence?: number | null;
  morphology: ToothMorphologyFeatures;
}

export interface AnalysisStatus {
  id: string;
  ownerUid: string;
  patientId: string;
  scanId: string;
  status: "QUEUED" | "PROCESSING" | "COMPLETED" | "FAILED";
  progressPercent: number;
  currentStep: string;
  errorMessage?: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface AnalysisResult {
  id: string;
  ownerUid: string;
  patientId: string;
  patientReferenceId: string;
  patientDisplayLabel: string;
  patientSex: BiologicalSex;
  chronologicalAgeYears?: number | null;
  scanId: string;
  methodology: string;
  status: string;
  createdAt: string;
  updatedAt: string;
  completedAt?: string | null;
  roi: MandibularROI;
  originalImageUrl: string;
  preprocessedImageUrl: string;
  overlayImageUrl: string;
  toothCrops: ToothAnalysisItem[];
  totalMaturityScore: number;
  estimatedDentalAgeYears?: number | null;
  ageRangeYears?: string | null;
  ageDifferenceYears?: number | null;
  aiModelStatus: string;
  trainedModelLoaded: boolean;
  modelConfidence?: number | null;
  classificationMethod: string;
  dlModelDetails: Record<string, unknown>;
  preprocessingSummary: Record<string, unknown>;
  limitations: string[];
  disclaimer: string;
  clinicianNotes?: string | null;
  reportUrl: string;
}

export interface HistoryItem {
  id: string;
  ownerUid: string;
  patientId: string;
  patientReferenceId: string;
  patientDisplayLabel: string;
  patientSex: BiologicalSex;
  scanId: string;
  analysisId: string;
  status: string;
  totalMaturityScore: number;
  estimatedDentalAgeYears?: number | null;
  aiModelStatus: string;
  trainedModelLoaded: boolean;
  createdAt: string;
  completedAt?: string | null;
}

export interface DashboardSummary {
  totalPatients: number;
  totalAnalyses: number;
  completedAnalyses: number;
  pendingAnalyses: number;
  failedAnalyses: number;
  recentPatients: Patient[];
  recentAnalyses: HistoryItem[];
}
