import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import { DemirjianStageGuide } from "./components/DemirjianStageGuide";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "./pages/AuthPages";
import { DashboardPage } from "./pages/DashboardPage";
import { HistoryPage } from "./pages/HistoryPage";
import { LandingPage } from "./pages/LandingPage";
import { PatientsPage } from "./pages/PatientsPage";
import { ResultsPage } from "./pages/ResultsPage";
import { WorkspacePage } from "./pages/WorkspacePage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F9FAFB] text-sm font-medium text-slate-600">
        Verifying Firebase session...
      </div>
    );
  }
  return user ? <>{children}</> : <Navigate to="/login" replace />;
};

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route
            element={
              <ProtectedRoute>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/patients" element={<PatientsPage />} />
            <Route path="/workspace" element={<WorkspacePage />} />
            <Route path="/results/:analysisId" element={<ResultsPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route
              path="/methodology"
              element={
                <div className="space-y-6">
                  <div>
                    <h1 className="text-2xl font-bold text-slate-900">Demirjian Methodology & Growth Stages</h1>
                    <p className="text-sm text-slate-600">
                      Clinical reference for Figures 1 & 2 from project specifications.
                    </p>
                  </div>
                  <DemirjianStageGuide />
                </div>
              }
            />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
