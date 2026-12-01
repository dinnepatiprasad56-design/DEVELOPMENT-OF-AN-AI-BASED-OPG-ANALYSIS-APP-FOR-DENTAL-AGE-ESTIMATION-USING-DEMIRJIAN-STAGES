import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Download, Save } from "lucide-react";
import { ProtectedImage } from "../components/ProtectedImage";
import { backendApi, downloadReportPdf } from "../lib/api";
import type { AnalysisResult, DemirjianStage, ToothCode } from "../types";

const STAGES: DemirjianStage[] = ["0", "A", "B", "C", "D", "E", "F", "G", "H"];

export const ResultsPage: React.FC = () => {
  const { analysisId } = useParams<{ analysisId: string }>();
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [activeLayer, setActiveLayer] = useState<"overlay" | "preprocessed" | "original">("overlay");
  const [draftStages, setDraftStages] = useState<Partial<Record<ToothCode, DemirjianStage>>>({});
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedBanner, setSavedBanner] = useState(false);

  useEffect(() => {
    if (!analysisId) return;
    backendApi
      .getAnalysisResult(analysisId)
      .then((res) => {
        setResult(res);
        setNotes(res.clinicianNotes || "");
        const initial: Partial<Record<ToothCode, DemirjianStage>> = {};
        for (const t of res.toothCrops) {
          initial[t.fdiCode] = t.predictedStage;
        }
        setDraftStages(initial);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load analysis results.");
      });
  }, [analysisId]);

  const handleSaveStages = async () => {
    if (!analysisId) return;
    setSaving(true);
    setSavedBanner(false);
    setError(null);
    try {
      const updated = await backendApi.updateStages(analysisId, draftStages, notes);
      setResult(updated);
      setSavedBanner(true);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed updating stages.");
    } finally {
      setSaving(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!result) return;
    setDownloading(true);
    try {
      await downloadReportPdf(result.id, result.patientReferenceId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed generating PDF report.");
    } finally {
      setDownloading(false);
    }
  };

  if (error && !result) {
    return <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700">{error}</div>;
  }
  if (!result) {
    return <div className="p-8 text-sm text-slate-600">Loading Demirjian analysis result...</div>;
  }

  const activeImagePath =
    activeLayer === "overlay"
      ? result.overlayImageUrl
      : activeLayer === "preprocessed"
      ? result.preprocessedImageUrl
      : result.originalImageUrl;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">
            Demirjian 7-Tooth Assessment Report
          </span>
          <h1 className="text-2xl font-bold text-slate-900">
            {result.patientReferenceId} — {result.patientDisplayLabel}
          </h1>
          <p className="text-xs text-slate-500">
            Sex: <span className="capitalize font-semibold">{result.patientSex}</span> • Analysis ID: {result.id}
          </p>
        </div>
        <button
          onClick={handleDownloadPdf}
          disabled={downloading}
          className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-[#1E40AF] disabled:opacity-60"
        >
          <Download className="h-4 w-4" />
          {downloading ? "Generating PDF..." : "Download Clinical PDF Report"}
        </button>
      </div>

      {/* Honest AI Status Banner */}
      <div
        className={`rounded-xl border p-4 text-xs flex items-start gap-3 ${
          result.trainedModelLoaded
            ? "border-emerald-200 bg-emerald-50 text-emerald-900"
            : "border-amber-200 bg-amber-50 text-amber-900"
        }`}
      >
        <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
        <div className="space-y-1">
          <div className="font-bold">
            Model Status: {result.aiModelStatus} ({result.classificationMethod})
          </div>
          <p>{result.disclaimer}</p>
          {!result.trainedModelLoaded && (
            <p className="font-medium">
              Note: Trained PyTorch weights (<code>models/demirjian_stage_classifier.pt</code>) are not loaded; automated initial grades come from deterministic OpenCV morphometry and should be confirmed or adjusted below.
            </p>
          )}
        </div>
      </div>

      {savedBanner && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-semibold text-emerald-800">
          <CheckCircle2 className="h-4 w-4" /> Clinician tooth stages saved & Demirjian age recalculated (synchronized with Android).
        </div>
      )}

      {/* Age & Score KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="text-xs font-semibold uppercase text-slate-500">Estimated Dental Age</div>
          <div className="mt-2 text-3xl font-bold text-[#1E40AF]">
            {result.estimatedDentalAgeYears != null ? `${result.estimatedDentalAgeYears} yrs` : "N/A"}
          </div>
          <div className="mt-1 text-xs text-slate-500">{result.ageRangeYears || "Demirjian 1973 curve"}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="text-xs font-semibold uppercase text-slate-500">Demirjian Maturity Score</div>
          <div className="mt-2 text-3xl font-bold text-slate-900">{result.totalMaturityScore} / 100</div>
          <div className="mt-1 text-xs text-slate-500 capitalize">Sex-specific ({result.patientSex}) weights</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="text-xs font-semibold uppercase text-slate-500">Chronological Age</div>
          <div className="mt-2 text-3xl font-bold text-slate-900">
            {result.chronologicalAgeYears != null ? `${result.chronologicalAgeYears} yrs` : "—"}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {result.ageDifferenceYears != null
              ? `Diff (Est - Chron): ${result.ageDifferenceYears > 0 ? "+" : ""}${result.ageDifferenceYears} yrs`
              : "Chronological age not entered"}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="text-xs font-semibold uppercase text-slate-500">Model Confidence</div>
          <div className="mt-2 text-2xl font-bold text-slate-900">
            {result.modelConfidence != null ? `${(result.modelConfidence * 100).toFixed(1)}%` : "N/A"}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {result.trainedModelLoaded ? "PyTorch classifier softmax" : "DL weights not loaded"}
          </div>
        </div>
      </div>

      {/* 2D Radiograph Comparison Viewer */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold text-slate-900">2D OPG & Mandibular 7-Tooth Extraction Viewer</h2>
          <div className="flex gap-2">
            {[
              { id: "overlay", label: "Mandibular ROI Overlay" },
              { id: "preprocessed", label: "CLAHE Enhanced" },
              { id: "original", label: "Original OPG" },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveLayer(tab.id as typeof activeLayer)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                  activeLayer === tab.id
                    ? "bg-[#2563EB] text-white"
                    : "border border-slate-200 text-slate-700 hover:bg-slate-50"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
        <div className="overflow-hidden rounded-xl bg-slate-950 p-3 flex justify-center">
          <ProtectedImage
            srcPath={activeImagePath}
            alt="OPG Analysis Visualization"
            className="max-h-[420px] w-auto rounded object-contain"
          />
        </div>
      </div>

      {/* Tooth-wise Demirjian Classification & Clinician Verification */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Mandibular Left Permanent Teeth (FDI 31–37) — Stage Review
            </h2>
            <p className="text-xs text-slate-500">
              Inspect each extracted tooth crop and confirm or refine the Demirjian developmental stage (0, A–H).
            </p>
          </div>
          <button
            onClick={handleSaveStages}
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-[#10B981] px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            {saving ? "Recalculating..." : "Confirm & Recalculate Demirjian Age"}
          </button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {result.toothCrops.map((tooth) => (
            <div key={tooth.fdiCode} className="rounded-xl border border-slate-200 bg-[#F9FAFB] p-3 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[#1E40AF]">
                  FDI {tooth.fdiCode} ({tooth.toothSymbol})
                </span>
                <span className="rounded bg-blue-100 px-2 py-0.5 text-xs font-bold text-[#1E40AF]">
                  Score: {tooth.selfWeightedScore}
                </span>
              </div>
              <div className="text-[11px] text-slate-600 truncate">{tooth.toothName}</div>
              <div className="flex h-28 items-center justify-center rounded-lg bg-slate-900 p-2">
                <ProtectedImage
                  srcPath={tooth.cropUrl}
                  alt={`Tooth ${tooth.fdiCode}`}
                  className="max-h-24 w-auto object-contain"
                />
              </div>
              <div className="grid grid-cols-2 gap-1 text-[10px] text-slate-600">
                <div>Mineral: {(tooth.morphology.mineralizedAreaRatio * 100).toFixed(0)}%</div>
                <div>Fill: {(tooth.morphology.verticalFillRatio * 100).toFixed(0)}%</div>
                <div>Crown: {tooth.morphology.crownIntensityMean.toFixed(2)}</div>
                <div>Root: {tooth.morphology.rootIntensityMean.toFixed(2)}</div>
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-700 mb-1">Demirjian Stage</label>
                <select
                  value={draftStages[tooth.fdiCode] || tooth.predictedStage}
                  onChange={(e) =>
                    setDraftStages({ ...draftStages, [tooth.fdiCode]: e.target.value as DemirjianStage })
                  }
                  className="w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs font-semibold"
                >
                  {STAGES.map((st) => (
                    <option key={st} value={st}>
                      Stage {st}
                    </option>
                  ))}
                </select>
              </div>
              <div className="text-[10px] text-slate-500">
                Source: {tooth.stageSource.replace(/_/g, " ")}
              </div>
            </div>
          ))}
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">Clinician Review Notes</label>
          <textarea
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Record clinical staging observations or anatomical notes..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
      </div>

      {/* Limitations */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-slate-900 mb-2">Methodological Limitations & Review Notes</h3>
        <ul className="list-disc pl-5 space-y-1 text-xs text-slate-600">
          {result.limitations.map((lim, i) => (
            <li key={i}>{lim}</li>
          ))}
        </ul>
      </div>
    </div>
  );
};
