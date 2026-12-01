import React, { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  Play,
  RotateCw,
  UploadCloud,
  XCircle,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { backendApi } from "../lib/api";
import type { MandibularROI, OPGScan, Patient } from "../types";

const MAX_MB = 25;

export const WorkspacePage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState(searchParams.get("patientId") || "");
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadedScan, setUploadedScan] = useState<OPGScan | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);

  const [roi, setRoi] = useState<MandibularROI>({
    x: 0.50,
    y: 0.48,
    width: 0.42,
    height: 0.42,
    rotationDeg: 0,
    side: "mandibular_left",
  });

  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    backendApi
      .listPatients()
      .then((list) => {
        setPatients(list);
        if (!selectedPatientId && list.length > 0) {
          setSelectedPatientId(list[0].id);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFilePick = (picked: File | null) => {
    setError(null);
    setUploadedScan(null);
    setUploadProgress(0);
    if (!picked) return;

    const validExt = /\.(jpe?g|png)$/i.test(picked.name);
    if (!validExt) {
      setError("Invalid image type. Please select a JPG, JPEG, or PNG OPG image.");
      return;
    }
    if (picked.size > MAX_MB * 1024 * 1024) {
      setError(`File exceeds maximum allowed size (${MAX_MB} MB).`);
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(picked);
    setPreviewUrl(URL.createObjectURL(picked));
  };

  const handleUpload = async () => {
    if (!selectedPatientId) {
      setError("Please select or register a patient first.");
      return;
    }
    if (!file) {
      setError("Please choose an OPG image file first.");
      return;
    }

    setError(null);
    setUploading(true);
    setUploadProgress(5);
    abortRef.current = new AbortController();
    try {
      const scan = await backendApi.uploadOpg(
        selectedPatientId,
        file,
        (pct) => setUploadProgress(pct),
        abortRef.current.signal
      );
      setUploadedScan(scan);
      setUploadProgress(100);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Upload failed or cancelled.");
    } finally {
      setUploading(false);
    }
  };

  const handleCancelUpload = () => {
    abortRef.current?.abort();
    setUploading(false);
    setUploadProgress(0);
  };

  const applySidePreset = (side: MandibularROI["side"]) => {
    if (side === "mandibular_left") {
      setRoi((prev) => ({ ...prev, side, x: 0.50, y: 0.48, width: 0.42, height: 0.42 }));
    } else if (side === "mandibular_right") {
      setRoi((prev) => ({ ...prev, side, x: 0.08, y: 0.48, width: 0.42, height: 0.42 }));
    } else {
      setRoi((prev) => ({ ...prev, side }));
    }
  };

  const handleStartAnalysis = async () => {
    if (!selectedPatientId || !uploadedScan) {
      setError("Upload and validate an OPG image before starting Demirjian analysis.");
      return;
    }
    setError(null);
    setAnalyzing(true);
    setAnalysisStep("Running OpenCV preprocessing, mandibular ROI extraction, and Demirjian staging...");
    try {
      const job = await backendApi.startAnalysis({
        patientId: selectedPatientId,
        scanId: uploadedScan.id,
        roi,
      });
      navigate(`/results/${job.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
      setAnalyzing(false);
      setAnalysisStep(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">OPG Upload & Mandibular AI Analysis Workspace</h1>
        <p className="text-sm text-slate-600">
          Upload an OPG radiograph, verify the mandibular left permanent-tooth ROI (31–37), and run the shared FastAPI Demirjian pipeline.
        </p>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left Controls */}
        <div className="lg:col-span-5 space-y-5">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
            <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700">
              1. Patient & OPG Radiograph
            </h2>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Select Patient</label>
              <select
                value={selectedPatientId}
                onChange={(e) => setSelectedPatientId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">-- Choose Patient --</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.referenceId} — {p.displayLabel} ({p.sex})
                  </option>
                ))}
              </select>
            </div>

            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-blue-200 bg-blue-50/30 p-6 text-center hover:border-[#2563EB]">
              <UploadCloud className="h-8 w-8 text-[#2563EB]" />
              <span className="mt-2 text-sm font-semibold text-slate-800">
                {file ? file.name : "Click to choose OPG image (JPG, JPEG, PNG)"}
              </span>
              <span className="mt-1 text-xs text-slate-500">Maximum size {MAX_MB} MB</span>
              <input
                type="file"
                accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                className="hidden"
                onChange={(e) => handleFilePick(e.target.files?.[0] || null)}
              />
            </label>

            {(uploading || uploadProgress > 0) && (
              <div className="space-y-1">
                <div className="flex justify-between text-xs font-medium text-slate-600">
                  <span>{uploading ? "Uploading to shared backend..." : "Upload Complete"}</span>
                  <span>{uploadProgress}%</span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full bg-[#2563EB] transition-all"
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
              </div>
            )}

            <div className="flex gap-2">
              <button
                type="button"
                onClick={handleUpload}
                disabled={uploading || !file || !selectedPatientId}
                className="flex-1 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1E40AF] disabled:opacity-50"
              >
                {uploading ? "Uploading..." : uploadedScan ? "Re-Upload OPG" : "Upload & Validate OPG"}
              </button>
              {uploading && (
                <button
                  type="button"
                  onClick={handleCancelUpload}
                  className="inline-flex items-center gap-1 rounded-lg border border-red-300 px-3 py-2 text-xs font-semibold text-red-700"
                >
                  <XCircle className="h-4 w-4" /> Cancel
                </button>
              )}
            </div>

            {uploadedScan && (
              <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800 space-y-1">
                <div className="flex items-center gap-1.5 font-semibold">
                  <CheckCircle2 className="h-4 w-4" /> OPG Validated ({uploadedScan.quality?.width}×{uploadedScan.quality?.height} px)
                </div>
                <div>Storage mode: {uploadedScan.storageProvider}</div>
                {uploadedScan.quality?.warnings && uploadedScan.quality.warnings.length > 0 && (
                  <div className="text-amber-700">Note: {uploadedScan.quality.warnings.join(" ")}</div>
                )}
              </div>
            )}
          </div>

          {/* Mandibular ROI Configuration */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
            <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700">
              2. Mandibular ROI Selection (Demirjian)
            </h2>
            <div className="grid grid-cols-3 gap-2">
              {[
                { id: "mandibular_left", label: "Mand. Left (Std)" },
                { id: "mandibular_right", label: "Mand. Right" },
                { id: "custom", label: "Custom ROI" },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => applySidePreset(opt.id as MandibularROI["side"])}
                  className={`rounded-lg border px-2 py-1.5 text-xs font-semibold ${
                    roi.side === opt.id
                      ? "border-[#2563EB] bg-blue-50 text-[#1E40AF]"
                      : "border-slate-200 text-slate-600"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <label className="block">
                <span className="font-semibold text-slate-700">X Offset ({Math.round(roi.x * 100)}%)</span>
                <input
                  type="range"
                  min="0"
                  max="0.85"
                  step="0.01"
                  value={roi.x}
                  onChange={(e) => setRoi({ ...roi, side: "custom", x: Number(e.target.value) })}
                  className="w-full"
                />
              </label>
              <label className="block">
                <span className="font-semibold text-slate-700">Y Offset ({Math.round(roi.y * 100)}%)</span>
                <input
                  type="range"
                  min="0"
                  max="0.85"
                  step="0.01"
                  value={roi.y}
                  onChange={(e) => setRoi({ ...roi, side: "custom", y: Number(e.target.value) })}
                  className="w-full"
                />
              </label>
              <label className="block">
                <span className="font-semibold text-slate-700">ROI Width ({Math.round(roi.width * 100)}%)</span>
                <input
                  type="range"
                  min="0.15"
                  max="0.90"
                  step="0.01"
                  value={roi.width}
                  onChange={(e) => setRoi({ ...roi, side: "custom", width: Number(e.target.value) })}
                  className="w-full"
                />
              </label>
              <label className="block">
                <span className="font-semibold text-slate-700">ROI Height ({Math.round(roi.height * 100)}%)</span>
                <input
                  type="range"
                  min="0.15"
                  max="0.85"
                  step="0.01"
                  value={roi.height}
                  onChange={(e) => setRoi({ ...roi, side: "custom", height: Number(e.target.value) })}
                  className="w-full"
                />
              </label>
            </div>

            <div>
              <label className="flex items-center justify-between text-xs font-semibold text-slate-700">
                <span className="inline-flex items-center gap-1">
                  <RotateCw className="h-3.5 w-3.5" /> Alignment Rotation
                </span>
                <span>{roi.rotationDeg}°</span>
              </label>
              <input
                type="range"
                min="-30"
                max="30"
                step="1"
                value={roi.rotationDeg}
                onChange={(e) => setRoi({ ...roi, rotationDeg: Number(e.target.value) })}
                className="w-full"
              />
            </div>

            <button
              type="button"
              onClick={handleStartAnalysis}
              disabled={!uploadedScan || analyzing}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#10B981] py-3 text-sm font-bold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
            >
              <Play className="h-4 w-4" />
              {analyzing ? "Processing OPG..." : "Start Demirjian Analysis"}
            </button>
            {analysisStep && <p className="text-xs text-slate-600">{analysisStep}</p>}
          </div>
        </div>

        {/* Right Interactive 2D OPG Viewer */}
        <div className="lg:col-span-7 rounded-xl border border-slate-200 bg-white p-5 shadow-sm flex flex-col">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700">
              2D OPG Viewer & Mandibular Region Highlight
            </h2>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setZoom((z) => Math.max(1, Number((z - 0.25).toFixed(2))))}
                className="rounded border border-slate-200 p-1.5 text-slate-700 hover:bg-slate-50"
                title="Zoom Out"
              >
                <ZoomOut className="h-4 w-4" />
              </button>
              <span className="text-xs font-semibold text-slate-600">{Math.round(zoom * 100)}%</span>
              <button
                type="button"
                onClick={() => setZoom((z) => Math.min(2.5, Number((z + 0.25).toFixed(2))))}
                className="rounded border border-slate-200 p-1.5 text-slate-700 hover:bg-slate-50"
                title="Zoom In"
              >
                <ZoomIn className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="flex-1 overflow-auto rounded-xl border border-slate-200 bg-slate-950 p-4 flex items-center justify-center min-h-[360px]">
            {previewUrl ? (
              <div
                className="relative inline-block transition-transform origin-center"
                style={{ transform: `scale(${zoom}) rotate(${roi.rotationDeg}deg)` }}
              >
                <img src={previewUrl} alt="OPG Preview" className="max-h-[420px] w-auto select-none rounded" />
                <div
                  className="pointer-events-none absolute border-2 border-[#2563EB] bg-blue-500/15"
                  style={{
                    left: `${roi.x * 100}%`,
                    top: `${roi.y * 100}%`,
                    width: `${Math.min(roi.width, 1 - roi.x) * 100}%`,
                    height: `${Math.min(roi.height, 1 - roi.y) * 100}%`,
                  }}
                >
                  <span className="absolute -top-5 left-0 rounded bg-[#2563EB] px-1.5 py-0.5 text-[10px] font-bold text-white">
                    Mandibular ROI (31–37)
                  </span>
                </div>
              </div>
            ) : (
              <div className="text-center text-sm text-slate-400">
                Select an OPG radiograph to preview and position the mandibular tooth region.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
