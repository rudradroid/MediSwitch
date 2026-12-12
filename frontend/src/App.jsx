import React from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import Navbar from "./components/Navbar";
import DisclaimerBanner from "./components/DisclaimerBanner";
import ProtectedRoute from "./components/ProtectedRoute";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import AdminPanelPage from "./pages/AdminPanelPage";
import FirstAidPage from "./pages/FirstAidPage";
import MedicineFinderPage from "./pages/MedicineFinderPage";
import PrescriptionAnalyzerPage from "./pages/PrescriptionAnalyzerPage";
import MedicineDeliveryPage from "./pages/MedicineDeliveryPage";
import PharmacyDashboardPage from "./pages/PharmacyDashboardPage";

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="d-flex flex-column min-vh-100">
          <Navbar />
          <DisclaimerBanner />

          <main className="flex-grow-1">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/medicines" element={<MedicineFinderPage />} />
              <Route path="/first-aid" element={<FirstAidPage />} />
              <Route
                path="/prescriptions"
                element={
                  <ProtectedRoute>
                    <PrescriptionAnalyzerPage />
                  </ProtectedRoute>
                }
              />
              <Route path="/delivery" element={<MedicineDeliveryPage />} />
              <Route
                path="/pharmacy-dashboard"
                element={
                  <ProtectedRoute allowedRoles={["pharmacy", "admin"]}>
                    <PharmacyDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminPanelPage />
                  </ProtectedRoute>
                }
              />
            </Routes>
          </main>

          <footer className="ms-footer py-3 mt-4">
            <div className="container d-flex flex-column flex-md-row justify-content-between align-items-center gap-2">
              <div>
                <strong>MediSwitch</strong> — BCA Prototype (University of Lucknow, 2026–2027)
              </div>
              <div className="text-secondary small">
                Information &amp; coordination tool only • Emergency India: 112
              </div>
            </div>
          </footer>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
