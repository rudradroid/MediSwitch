import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ children, allowedRoles = null }) {
  const { user, loading, isAuthenticated } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="container py-5 text-center">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return (
      <div className="container py-5">
        <div className="alert alert-danger shadow-sm">
          <h5 className="alert-heading">Access Denied (Role Restricted)</h5>
          <p className="mb-0">
            Your current role (<strong>{user.role}</strong>) does not have permission to view
            this page. Required role: <strong>{allowedRoles.join(" or ")}</strong>.
          </p>
        </div>
      </div>
    );
  }

  return children;
}
