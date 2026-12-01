import axios from "axios";
import { auth } from "./firebase";
import type {
  AnalysisResult,
  AnalysisStatus,
  BiologicalSex,
  DashboardSummary,
  DemirjianStage,
  HistoryItem,
  MandibularROI,
  OPGScan,
  Patient,
  ToothCode,
  UserProfile,
} from "../types";

const defaultApiHost =
  typeof window !== "undefined" && window.location.hostname ? window.location.hostname : "localhost";
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || `http://${defaultApiHost}:8000`;

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

api.interceptors.request.use(async (config) => {
  const user = auth.currentUser;
  if (user) {
    const token = await user.getIdToken();
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function getAuthHeader(): Promise<Record<string, string>> {
  const user = auth.currentUser;
  if (!user) return {};
  const token = await user.getIdToken();
  return { Authorization: `Bearer ${token}` };
}

export async function fetchAuthorizedBlobUrl(relativePath: string): Promise<string> {
  const res = await api.get(relativePath, { responseType: "blob" });
  return URL.createObjectURL(res.data);
}

export async function downloadReportPdf(analysisId: string, patientRef: string): Promise<void> {
  const res = await api.get(`/reports/${analysisId}`, { responseType: "blob" });
  const url = URL.createObjectURL(res.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = `demirjian_report_${patientRef || analysisId}.pdf`.replace(/\s+/g, "_");
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

export const backendApi = {
  healthReady: () => api.get("/health/ready").then((r) => r.data),
  verifyAuth: () => api.post<UserProfile>("/auth/verify").then((r) => r.data),
  getProfile: () => api.get<UserProfile>("/auth/me").then((r) => r.data),
  updateProfile: (payload: Partial<Pick<UserProfile, "displayName" | "role" | "institution">>) =>
    api.put<UserProfile>("/auth/me", payload).then((r) => r.data),

  getDashboardSummary: () => api.get<DashboardSummary>("/dashboard/summary").then((r) => r.data),

  listPatients: (search?: string) =>
    api.get<Patient[]>("/patients", { params: search ? { search } : undefined }).then((r) => r.data),
  createPatient: (payload: {
    referenceId: string;
    displayLabel: string;
    sex: BiologicalSex;
    dateOfBirth?: string | null;
    chronologicalAgeYears?: number | null;
    clinicalNotes?: string | null;
  }) => api.post<Patient>("/patients", payload).then((r) => r.data),
  getPatient: (patientId: string) => api.get<Patient>(`/patients/${patientId}`).then((r) => r.data),
  updatePatient: (
    patientId: string,
    payload: {
      displayLabel?: string;
      sex?: BiologicalSex;
      dateOfBirth?: string | null;
      chronologicalAgeYears?: number | null;
      clinicalNotes?: string | null;
    }
  ) => api.put<Patient>(`/patients/${patientId}`, payload).then((r) => r.data),

  uploadOpg: (
    patientId: string,
    file: File,
    onProgress?: (pct: number) => void,
    signal?: AbortSignal
  ) => {
    const form = new FormData();
    form.append("patientId", patientId);
    form.append("file", file);
    return api
      .post<OPGScan>("/opg/upload", form, {
        signal,
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded / evt.total) * 100));
          }
        },
      })
      .then((r) => r.data);
  },

  startAnalysis: (payload: {
    patientId: string;
    scanId: string;
    roi: MandibularROI;
    sexOverride?: BiologicalSex;
  }) => api.post<AnalysisStatus>("/analysis/start", payload).then((r) => r.data),

  getAnalysisStatus: (analysisId: string) =>
    api.get<AnalysisStatus>(`/analysis/status/${analysisId}`).then((r) => r.data),

  getAnalysisResult: (analysisId: string) =>
    api.get<AnalysisResult>(`/analysis/result/${analysisId}`).then((r) => r.data),

  updateStages: (
    analysisId: string,
    stages: Partial<Record<ToothCode, DemirjianStage>>,
    clinicianNotes?: string
  ) =>
    api
      .put<AnalysisResult>(`/analysis/${analysisId}/stages`, { stages, clinicianNotes })
      .then((r) => r.data),

  listHistory: (search?: string) =>
    api.get<HistoryItem[]>("/history", { params: search ? { search } : undefined }).then((r) => r.data),
  listPatientHistory: (patientId: string) =>
    api.get<HistoryItem[]>(`/history/${patientId}`).then((r) => r.data),
};
