import React from "react";
import { Link } from "react-router-dom";
import { Activity, ArrowRight, CheckCircle2, FileCheck2, ShieldCheck, Smartphone } from "lucide-react";
import { DemirjianStageGuide } from "../components/DemirjianStageGuide";
import { useAuth } from "../context/AuthContext";

export const LandingPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#F9FAFB] text-slate-900">
      {/* Top Navbar */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#2563EB] text-white">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <div className="text-base font-bold text-slate-900">Demirjian OPG Dental Age AI</div>
              <div className="text-xs text-slate-500">Mandibular 7-Tooth Assessment Platform</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1E40AF]"
              >
                Open Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Login
                </Link>
                <Link
                  to="/register"
                  className="rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1E40AF]"
                >
                  Register
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="grid gap-8 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7 space-y-5">
            <span className="inline-flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-[#1E40AF]">
              <ShieldCheck className="h-3.5 w-3.5" /> Unified FastAPI + Firebase (Android & Web)
            </span>
            <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
              Development of an AI-Based OPG Analysis App for Dental Age Estimation Using Demirjian Stages
            </h1>
            <p className="text-base leading-relaxed text-slate-600">
              A clinical panoramic radiograph (OPG) analysis workspace combining OpenCV preprocessing, mandibular 7-tooth
              region extraction (FDI 31–37), Demirjian stage classification (0, A–H), sex-specific maturity scoring,
              synchronized Android & Web records, and automated PDF diagnostic reporting.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link
                to={user ? "/workspace" : "/login"}
                className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-5 py-3 text-sm font-semibold text-white shadow-sm hover:bg-[#1E40AF]"
              >
                Launch OPG Analysis Workspace <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/register"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50"
              >
                Create Clinician Account
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">
              Academic & Project Metadata
            </div>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span className="text-slate-500">Student Name</span>
                <span className="font-semibold text-slate-900">Gandla Nagaraj Chetty Hari</span>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span className="text-slate-500">Registration Number</span>
                <span className="font-semibold text-slate-900">192311402</span>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span className="text-slate-500">Project Guide</span>
                <span className="font-semibold text-slate-900">Dr. P. Kalaivani</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Shared Backend</span>
                <span className="font-semibold text-[#10B981]">Single FastAPI + Firebase</span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-2">
              {[
                { icon: CheckCircle2, label: "OpenCV CLAHE & ROI" },
                { icon: FileCheck2, label: "Demirjian 1973 Tables" },
                { icon: Smartphone, label: "Android + Web Sync" },
                { icon: ShieldCheck, label: "Per-User Access Control" },
              ].map(({ icon: Icon, label }) => (
                <div key={label} className="flex items-center gap-2 rounded-lg bg-[#F9FAFB] p-2.5 text-xs font-medium text-slate-700">
                  <Icon className="h-4 w-4 text-[#2563EB] shrink-0" />
                  {label}
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Figure 1 & Figure 2 Methodology Overview */}
      <section className="mx-auto max-w-7xl px-4 pb-16 sm:px-6">
        <DemirjianStageGuide />
      </section>
    </div>
  );
};
