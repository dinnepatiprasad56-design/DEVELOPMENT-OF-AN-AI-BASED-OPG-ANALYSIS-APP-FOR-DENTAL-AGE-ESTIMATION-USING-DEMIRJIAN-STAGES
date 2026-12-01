import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, ArrowRight, CheckCircle2, Clock, FileCheck2, ScanLine, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { backendApi } from "../lib/api";
import type { DashboardSummary } from "../types";

export const DashboardPage: React.FC = () => {
  const { user, profile } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSummary = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await backendApi.getDashboardSummary();
      setSummary(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard summary from FastAPI backend.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSummary();
  }, []);

  const stats = [
    { label: "Total Patients", value: summary?.totalPatients ?? 0, icon: Users, color: "text-[#2563EB] bg-blue-50" },
    { label: "Total OPG Analyses", value: summary?.totalAnalyses ?? 0, icon: Activity, color: "text-[#1E40AF] bg-indigo-50" },
    { label: "Completed Analyses", value: summary?.completedAnalyses ?? 0, icon: CheckCircle2, color: "text-[#10B981] bg-emerald-50" },
    { label: "Pending Analyses", value: summary?.pendingAnalyses ?? 0, icon: Clock, color: "text-[#F59E0B] bg-amber-50" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">
            Figure 4 — Home Dashboard
          </span>
          <h1 className="text-2xl font-bold text-slate-900">
            Welcome, {profile?.displayName || user?.displayName || "Clinician"}
          </h1>
          <p className="text-sm text-slate-600">
            Live synchronized dental age estimation metrics from the shared FastAPI & Firestore backend.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Link
            to="/patients"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Manage Patients
          </Link>
          <Link
            to="/workspace"
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-[#1E40AF]"
          >
            <ScanLine className="h-4 w-4" /> Quick OPG Upload
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={loadSummary} className="font-semibold underline">Retry</button>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">{label}</span>
              <div className={`rounded-lg p-2 ${color}`}>
                <Icon className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 text-3xl font-bold text-slate-900">
              {loading ? "—" : value}
            </div>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Recent Patients */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">Recent Patient Records</h2>
            <Link to="/patients" className="text-xs font-semibold text-[#2563EB] hover:underline">
              View all
            </Link>
          </div>
          {loading ? (
            <p className="text-sm text-slate-500">Loading patients...</p>
          ) : summary && summary.recentPatients.length > 0 ? (
            <div className="divide-y divide-slate-100">
              {summary.recentPatients.map((p) => (
                <div key={p.id} className="flex items-center justify-between py-3">
                  <div>
                    <div className="text-sm font-semibold text-slate-900">
                      {p.referenceId} — {p.displayLabel}
                    </div>
                    <div className="text-xs text-slate-500">
                      Sex: {p.sex} • Analyses: {p.analysisCount}
                      {p.latestDentalAgeYears != null ? ` • Latest Dental Age: ${p.latestDentalAgeYears} yrs` : ""}
                    </div>
                  </div>
                  <Link
                    to={`/workspace?patientId=${p.id}`}
                    className="inline-flex items-center gap-1 rounded-lg bg-blue-50 px-3 py-1.5 text-xs font-semibold text-[#1E40AF] hover:bg-blue-100"
                  >
                    Analyze <ArrowRight className="h-3 w-3" />
                  </Link>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-lg bg-[#F9FAFB] p-6 text-center text-sm text-slate-500">
              No patients registered yet. Add a patient to begin OPG dental age analysis.
            </div>
          )}
        </div>

        {/* Recent Analysis History */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">Recent OPG Analyses</h2>
            <Link to="/history" className="text-xs font-semibold text-[#2563EB] hover:underline">
              Full history
            </Link>
          </div>
          {loading ? (
            <p className="text-sm text-slate-500">Loading history...</p>
          ) : summary && summary.recentAnalyses.length > 0 ? (
            <div className="divide-y divide-slate-100">
              {summary.recentAnalyses.map((h) => (
                <div key={h.id} className="flex items-center justify-between py-3">
                  <div>
                    <div className="text-sm font-semibold text-slate-900">
                      {h.patientReferenceId} ({h.patientDisplayLabel})
                    </div>
                    <div className="text-xs text-slate-500">
                      Score: {h.totalMaturityScore}/100 • Est. Age:{" "}
                      {h.estimatedDentalAgeYears != null ? `${h.estimatedDentalAgeYears} yrs` : "N/A"} •{" "}
                      {h.createdAt.slice(0, 10)}
                    </div>
                  </div>
                  <Link
                    to={`/results/${h.analysisId}`}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <FileCheck2 className="h-3.5 w-3.5 text-[#10B981]" /> View Result
                  </Link>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-lg bg-[#F9FAFB] p-6 text-center text-sm text-slate-500">
              No OPG analyses recorded yet. Upload an OPG image in the workspace.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
