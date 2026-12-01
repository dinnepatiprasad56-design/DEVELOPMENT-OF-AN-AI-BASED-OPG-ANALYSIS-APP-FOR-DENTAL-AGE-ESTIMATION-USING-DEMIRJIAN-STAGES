import React, { useState } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  BookOpen,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  ScanLine,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/patients", label: "Patients", icon: Users },
  { to: "/workspace", label: "OPG Workspace", icon: ScanLine },
  { to: "/history", label: "Analysis History", icon: History },
  { to: "/methodology", label: "Demirjian Guide", icon: BookOpen },
];

export const AppLayout: React.FC = () => {
  const { user, profile, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-[#F9FAFB] text-slate-900 flex flex-col lg:flex-row">
      {/* Mobile Header */}
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:hidden">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#2563EB] text-white">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold text-slate-900">Demirjian OPG AI</div>
            <div className="text-[11px] text-slate-500">Dental Age Estimation</div>
          </div>
        </div>
        <button
          onClick={() => setMobileOpen(!mobileOpen)}
          className="rounded-lg border border-slate-200 p-2 text-slate-700"
          aria-label="Toggle Menu"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </header>

      {/* Sidebar */}
      <aside
        className={`${
          mobileOpen ? "block" : "hidden"
        } w-full border-r border-slate-200 bg-white lg:flex lg:w-64 lg:flex-col lg:justify-between shrink-0`}
      >
        <div>
          <div className="hidden items-center gap-3 border-b border-slate-100 px-5 py-5 lg:flex">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#2563EB] text-white shadow-sm">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-bold text-slate-900">Demirjian OPG AI</div>
              <div className="text-xs text-slate-500">Clinical Dental Studio</div>
            </div>
          </div>

          <nav className="space-y-1 p-3">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => {
              const active = location.pathname.startsWith(to);
              return (
                <Link
                  key={to}
                  to={to}
                  onClick={() => setMobileOpen(false)}
                  className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                    active
                      ? "bg-blue-50 text-[#1E40AF]"
                      : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                  }`}
                >
                  <Icon className={`h-4 w-4 ${active ? "text-[#2563EB]" : "text-slate-400"}`} />
                  {label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="border-t border-slate-100 p-4 space-y-3">
          <div className="rounded-lg bg-[#F9FAFB] p-3 text-xs">
            <div className="font-semibold text-slate-800 truncate">
              {profile?.displayName || user?.displayName || "Clinician"}
            </div>
            <div className="text-slate-500 truncate">{user?.email}</div>
            <div className="mt-1 inline-flex items-center gap-1 text-[11px] font-medium text-[#10B981]">
              <FileText className="h-3 w-3" /> Shared FastAPI + Firebase
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
        <footer className="border-t border-slate-200 bg-white px-6 py-3 text-xs text-slate-500 flex flex-wrap items-center justify-between gap-2">
          <span>
            AI-Based OPG Analysis App for Dental Age Estimation Using Demirjian Stages — Gandla Nagaraj Chetty Hari (192311402) | Guide: Dr. P. Kalaivani
          </span>
          <span className="text-amber-700 font-medium">
            AI-assisted estimate only — requires qualified dental clinical review.
          </span>
        </footer>
      </div>
    </div>
  );
};
