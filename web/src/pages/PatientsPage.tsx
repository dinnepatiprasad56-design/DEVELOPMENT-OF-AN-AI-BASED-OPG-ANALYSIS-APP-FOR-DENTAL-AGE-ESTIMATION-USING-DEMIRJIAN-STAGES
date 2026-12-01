import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Edit3, History, Plus, ScanLine, Search, X } from "lucide-react";
import { backendApi } from "../lib/api";
import type { BiologicalSex, Patient } from "../types";

export const PatientsPage: React.FC = () => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState<Patient | null>(null);

  const [referenceId, setReferenceId] = useState("");
  const [displayLabel, setDisplayLabel] = useState("");
  const [sex, setSex] = useState<BiologicalSex>("male");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [chronAge, setChronAge] = useState("");
  const [clinicalNotes, setClinicalNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const loadPatients = async (q?: string) => {
    setLoading(true);
    setError(null);
    try {
      const list = await backendApi.listPatients(q);
      setPatients(list);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load patients.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPatients();
  }, []);

  const openCreate = () => {
    setEditing(null);
    setReferenceId(`OPG-${new Date().getFullYear()}-${String(patients.length + 1).padStart(3, "0")}`);
    setDisplayLabel("");
    setSex("male");
    setDateOfBirth("");
    setChronAge("");
    setClinicalNotes("");
    setShowModal(true);
  };

  const openEdit = (p: Patient) => {
    setEditing(p);
    setReferenceId(p.referenceId);
    setDisplayLabel(p.displayLabel);
    setSex(p.sex);
    setDateOfBirth(p.dateOfBirth || "");
    setChronAge(p.chronologicalAgeYears != null ? String(p.chronologicalAgeYears) : "");
    setClinicalNotes(p.clinicalNotes || "");
    setShowModal(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const parsedAge = chronAge.trim() ? Number(chronAge) : null;
      if (editing) {
        await backendApi.updatePatient(editing.id, {
          displayLabel,
          sex,
          dateOfBirth: dateOfBirth || null,
          chronologicalAgeYears: parsedAge,
          clinicalNotes: clinicalNotes || null,
        });
      } else {
        await backendApi.createPatient({
          referenceId,
          displayLabel,
          sex,
          dateOfBirth: dateOfBirth || null,
          chronologicalAgeYears: parsedAge,
          clinicalNotes: clinicalNotes || null,
        });
      }
      setShowModal(false);
      await loadPatients(search);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed saving patient.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Patient Records</h1>
          <p className="text-sm text-slate-600">
            Data-minimized patient profiles synchronized with Android via Cloud Firestore & FastAPI.
          </p>
        </div>
        <button
          onClick={openCreate}
          className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1E40AF]"
        >
          <Plus className="h-4 w-4" /> Register Patient
        </button>
      </div>

      <div className="flex gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && loadPatients(search)}
            placeholder="Search by patient reference ID or label..."
            className="w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
          />
        </div>
        <button
          onClick={() => loadPatients(search)}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
        >
          Search
        </button>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-[#F9FAFB] text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3">Reference ID</th>
              <th className="px-4 py-3">Label</th>
              <th className="px-4 py-3">Sex (Demirjian Table)</th>
              <th className="px-4 py-3">Chron. Age</th>
              <th className="px-4 py-3">Latest Est. Dental Age</th>
              <th className="px-4 py-3">Analyses</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {loading ? (
              <tr>
                <td colSpan={7} className="px-4 py-6 text-center text-slate-500">
                  Loading patients...
                </td>
              </tr>
            ) : patients.length === 0 ? (
              <tr>
                <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                  No patient records found. Click &ldquo;Register Patient&rdquo; to create one.
                </td>
              </tr>
            ) : (
              patients.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3 font-semibold text-[#1E40AF]">{p.referenceId}</td>
                  <td className="px-4 py-3 text-slate-900">{p.displayLabel}</td>
                  <td className="px-4 py-3 capitalize text-slate-700">{p.sex}</td>
                  <td className="px-4 py-3 text-slate-600">
                    {p.chronologicalAgeYears != null ? `${p.chronologicalAgeYears} yrs` : "—"}
                  </td>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {p.latestDentalAgeYears != null ? `${p.latestDentalAgeYears} yrs` : "—"}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{p.analysisCount}</td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-2">
                      <button
                        onClick={() => openEdit(p)}
                        className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Edit3 className="h-3 w-3" /> Edit
                      </button>
                      <Link
                        to={`/history?patientId=${p.id}`}
                        className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <History className="h-3 w-3" /> History
                      </Link>
                      <Link
                        to={`/workspace?patientId=${p.id}`}
                        className="inline-flex items-center gap-1 rounded bg-[#2563EB] px-2.5 py-1 text-xs font-semibold text-white hover:bg-[#1E40AF]"
                      >
                        <ScanLine className="h-3 w-3" /> OPG Scan
                      </Link>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">
                {editing ? "Edit Patient Record" : "Register New Patient"}
              </h2>
              <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleSave} className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Reference ID *</label>
                  <input
                    type="text"
                    required
                    disabled={!!editing}
                    value={referenceId}
                    onChange={(e) => setReferenceId(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-100"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Biological Sex *</label>
                  <select
                    value={sex}
                    onChange={(e) => setSex(e.target.value as BiologicalSex)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="male">Male (Boys Table)</option>
                    <option value="female">Female (Girls Table)</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Display Label / Initials (Data Minimized) *
                </label>
                <input
                  type="text"
                  required
                  value={displayLabel}
                  onChange={(e) => setDisplayLabel(e.target.value)}
                  placeholder="e.g. Case A.K."
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Date of Birth (Optional)</label>
                  <input
                    type="date"
                    value={dateOfBirth}
                    onChange={(e) => setDateOfBirth(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Chronological Age (Years)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="120"
                    value={chronAge}
                    onChange={(e) => setChronAge(e.target.value)}
                    placeholder="e.g. 9.5"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Clinical Notes</label>
                <textarea
                  rows={2}
                  value={clinicalNotes}
                  onChange={(e) => setClinicalNotes(e.target.value)}
                  placeholder="Optional orthodontic / forensic referral context"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1E40AF] disabled:opacity-60"
                >
                  {saving ? "Saving..." : editing ? "Save Changes" : "Register Patient"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
