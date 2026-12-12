import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { useAuth } from "../context/AuthContext";

const MODULES = [
  {
    code: "Module A",
    title: "Generic Medicine Substitute Finder",
    description:
      "Search by brand, generic name, or active ingredient. Compare strict matches across exact active ingredients, strengths, dosage form, route, release type, and transparent price sources.",
    route: "/medicines",
    badgeClass: "bg-primary",
    phase: "Strict Matching",
  },
  {
    code: "Module B",
    title: "Emergency First-Aid Library",
    description:
      "Searchable, medically structured emergency guides in English & Hindi across 8 critical categories with warnings, ordered steps, actions to avoid, voice reading, offline PWA access, and 112 dial.",
    route: "/first-aid",
    badgeClass: "bg-danger",
    phase: "EN / हिंदी • PWA",
  },
  {
    code: "Module C",
    title: "Prescription Analyzer (OpenCV + OCR)",
    description:
      "Upload or capture a prescription image/PDF, run OpenCV preprocessing and Tesseract OCR extraction, flag uncertain text, and review/edit every medicine field before saving.",
    route: "/prescriptions",
    badgeClass: "bg-info text-dark",
    phase: "OpenCV + Tesseract",
  },
  {
    code: "Module D",
    title: "Medicine Delivery System",
    description:
      "Discover participating Lucknow pharmacies, check live stock and prices, upload prescriptions for pharmacist verification, place orders, and track fulfilment status.",
    route: "/delivery",
    badgeClass: "bg-success",
    phase: "Lucknow Partners",
  },
];

export default function HomePage() {
  const { user, isAuthenticated } = useAuth();
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .health()
      .then((data) => {
        if (active) setHealth(data);
      })
      .catch(() => {
        if (active) {
          setHealthError(
            "Backend API not reachable at http://127.0.0.1:8000. Start Django runserver to connect."
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="container py-4">
      <section className="ms-hero mb-4">
        <div className="row align-items-center g-4">
          <div className="col-lg-8">
            <span className="badge bg-light text-primary mb-2">
              University of Lucknow • BCA Prototype
            </span>
            <h1 className="display-6 fw-bold mb-2">
              MediSwitch Healthcare Assistance Platform
            </h1>
            <p className="lead mb-3 opacity-90">
              Smart Medicine Comparison, Bilingual Emergency First-Aid, Cautious OCR
              Prescription Analysis, and Pharmacy-Partner Medicine Delivery — unified in one
              platform.
            </p>
            <div className="d-flex flex-wrap gap-2">
              <Link to="/medicines" className="btn btn-light text-primary fw-semibold">
                Find Medicine Substitutes
              </Link>
              <Link to="/first-aid" className="btn btn-danger fw-semibold">
                Open Emergency First-Aid
              </Link>
              {!isAuthenticated && (
                <Link to="/login" className="btn btn-outline-light">
                  Login / Demo Accounts
                </Link>
              )}
            </div>
          </div>

          <div className="col-lg-4">
            <div className="bg-white text-dark rounded-3 p-3 shadow-sm">
              <h6 className="fw-bold mb-2">Live System Status</h6>
              {health ? (
                <ul className="list-unstyled small mb-0">
                  <li className="mb-1">
                    <span className="badge bg-success me-2">Connected</span>
                    Django REST API
                  </li>
                  <li className="mb-1">
                    <span className="badge bg-primary me-2">{health.table_count} Tables</span>
                    MySQL 8.4 (`mediswitch_db`)
                  </li>
                  <li>
                    <span className="badge bg-secondary me-2">Session</span>
                    {isAuthenticated ? `${user.name} (${user.role})` : "Guest visitor"}
                  </li>
                </ul>
              ) : healthError ? (
                <div className="text-danger small mb-0">{healthError}</div>
              ) : (
                <div className="text-muted small">Checking Django API connection...</div>
              )}
            </div>
          </div>
        </div>
      </section>

      <div className="row g-4 mb-4">
        {MODULES.map((mod) => (
          <div className="col-md-6" key={mod.code}>
            <div className="card ms-module-card h-100">
              <div className="card-body d-flex flex-column">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <span className={`badge ms-badge-module ${mod.badgeClass}`}>{mod.code}</span>
                  <span className="text-muted small">{mod.phase}</span>
                </div>
                <h5 className="card-title fw-bold">{mod.title}</h5>
                <p className="card-text text-secondary small flex-grow-1">{mod.description}</p>
                <div>
                  <Link to={mod.route} className="btn btn-outline-primary btn-sm">
                    Open {mod.code}
                  </Link>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="alert alert-danger d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-2 shadow-sm mb-0">
        <div>
          <strong>Life-Threatening Emergency?</strong> Do not delay medical care. Call India's
          National Emergency Number <strong>112</strong> immediately.
        </div>
        <a href="tel:112" className="btn btn-danger btn-sm fw-bold text-nowrap">
          Call 112 Now
        </a>
      </div>
    </div>
  );
}
