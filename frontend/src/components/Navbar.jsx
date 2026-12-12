import React from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/");
  }

  return (
    <nav className="navbar navbar-expand-lg navbar-dark ms-navbar sticky-top">
      <div className="container">
        <Link className="navbar-brand fw-bold d-flex align-items-center gap-2" to="/">
          <span
            className="d-inline-flex align-items-center justify-content-center bg-white text-primary rounded-circle fw-bold"
            style={{ width: "32px", height: "32px", fontSize: "1rem" }}
            aria-hidden="true"
          >
            +
          </span>
          <span>MediSwitch</span>
        </Link>

        <button
          className="navbar-toggler"
          type="button"
          data-bs-toggle="collapse"
          data-bs-target="#mediswitchNav"
          aria-controls="mediswitchNav"
          aria-expanded="false"
          aria-label="Toggle navigation"
        >
          <span className="navbar-toggler-icon" />
        </button>

        <div className="collapse navbar-collapse" id="mediswitchNav">
          <ul className="navbar-nav me-auto mb-2 mb-lg-0">
            <li className="nav-item">
              <NavLink className="nav-link" to="/medicines">
                Substitute Finder
              </NavLink>
            </li>
            <li className="nav-item">
              <NavLink className="nav-link" to="/first-aid">
                First-Aid
              </NavLink>
            </li>
            <li className="nav-item">
              <NavLink className="nav-link" to="/prescriptions">
                Prescription Analyzer
              </NavLink>
            </li>
            <li className="nav-item">
              <NavLink className="nav-link" to="/delivery">
                Medicine Delivery
              </NavLink>
            </li>

            {isAuthenticated && (user.role === "pharmacy" || user.role === "admin") && (
              <li className="nav-item">
                <NavLink className="nav-link" to="/pharmacy-dashboard">
                  Pharmacy Dashboard
                </NavLink>
              </li>
            )}

            {isAuthenticated && user.role === "admin" && (
              <li className="nav-item">
                <NavLink className="nav-link" to="/admin">
                  Admin Panel
                </NavLink>
              </li>
            )}
          </ul>

          <div className="d-flex flex-wrap align-items-center gap-2">
            <a href="tel:112" className="ms-emergency-pill" title="National Emergency Number India - Dial 112">
              Emergency 112
            </a>

            {isAuthenticated ? (
              <div className="d-flex align-items-center gap-2 ms-lg-2">
                <span className="badge bg-light text-dark text-uppercase">{user.role}</span>
                <span className="text-white small d-none d-xl-inline">{user.name}</span>
                <button type="button" className="btn btn-outline-light btn-sm" onClick={handleLogout}>
                  Logout
                </button>
              </div>
            ) : (
              <div className="d-flex align-items-center gap-2 ms-lg-2">
                <Link className="btn btn-outline-light btn-sm" to="/login">
                  Login
                </Link>
                <Link className="btn btn-light btn-sm text-primary fw-semibold" to="/register">
                  Register
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}
