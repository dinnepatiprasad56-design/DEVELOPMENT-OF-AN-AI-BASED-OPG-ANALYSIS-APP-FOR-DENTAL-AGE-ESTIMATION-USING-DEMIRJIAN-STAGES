import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Download, Eye, Search } from "lucide-react";
import { backendApi, downloadReportPdf } from "../lib/api";
import type { HistoryItem } from "../types";

export const HistoryPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const patientIdFilter = searchParams.get("patientId");

  const [items, setItems] = useState<HistoryItem[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = async (q?: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = patientIdFilter
        ? await backendApi.listPatientHistory(patientIdFilter)
        : await backendApi.listHistory(q);
      setItems(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [patientIdFilter]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Analysis History & Reports</h1>
        <p className="text-sm text-slate-600">
          Shared analysis timeline synchronized across Android and Web clients.
        </p>
      </div>

      {!patientIdFilter && (
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && loadHistory(search)}
              placeholder="Filter by patient reference ID, label, or analysis ID..."
              className="w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
            />
          </div>
          <button
            onClick={() => loadHistory(search)}
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Search
          </button>
        </div>
      )}

      {error && <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-[#F9FAFB] text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3">Date (UTC)</th>
              <th className="px-4 py-3">Patient Ref</th>
              <th className="px-4 py-3">Sex</th>
              <th className="px-4 py-3">Maturity Score</th>
              <th className="px-4 py-3">Est. Dental Age</th>
              <th className="px-4 py-3">Model Status</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {loading ? (
              <tr>
                <td colSpan={7} className="px-4 py-6 text-center text-slate-500">
                  Loading history...
                </td>
              </tr>
            ) : items.length === 0 ? (
              <tr>
                <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                  No analyses found.
                </td>
              </tr>
            ) : (
              items.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3 text-slate-600">{item.createdAt.slice(0, 19).replace("T", " ")}</td>
                  <td className="px-4 py-3 font-semibold text-[#1E40AF]">
                    {item.patientReferenceId} ({item.patientDisplayLabel})
                  </td>
                  <td className="px-4 py-3 capitalize text-slate-700">{item.patientSex}</td>
                  <td className="px-4 py-3 font-semibold text-slate-900">{item.totalMaturityScore} / 100</td>
                  <td className="px-4 py-3 font-bold text-[#10B981]">
                    {item.estimatedDentalAgeYears != null ? `${item.estimatedDentalAgeYears} yrs` : "N/A"}
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    {item.trainedModelLoaded ? "Trained DL" : "OpenCV / Clinician"}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex gap-2">
                      <Link
                        to={`/results/${item.analysisId}`}
                        className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <Eye className="h-3 w-3" /> Open
                      </Link>
                      <button
                        onClick={() => downloadReportPdf(item.analysisId, item.patientReferenceId)}
                        className="inline-flex items-center gap-1 rounded bg-[#2563EB] px-2.5 py-1 text-xs font-semibold text-white hover:bg-[#1E40AF]"
                      >
                        <Download className="h-3 w-3" /> PDF
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
