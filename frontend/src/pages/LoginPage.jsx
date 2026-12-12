import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const DEMO_ACCOUNTS = [
  { label: "Patient (User)", identifier: "rudra@mediswitch.local", password: "User@123" },
  { label: "Pharmacy Owner (Hazratganj)", identifier: "hazratganj.pharmacy@mediswitch.local", password: "Pharma@123" },
  { label: "Admin", identifier: "admin@mediswitch.local", password: "Admin@123" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from || "/";

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const loggedInUser = await login(identifier, password);
      if (redirectTo !== "/") navigate(redirectTo, { replace: true });
      else if (loggedInUser.role === "admin") navigate("/admin", { replace: true });
      else if (loggedInUser.role === "pharmacy") navigate("/pharmacy-dashboard", { replace: true });
      else navigate("/", { replace: true });
    } catch (err) {
      setError(err.message || "Login failed. Please check your credentials.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="container py-5">
      <div className="row justify-content-center">
        <div className="col-md-6 col-lg-5">
          <div className="card shadow-sm border-0 rounded-4">
            <div className="card-body p-4">
              <h3 className="fw-bold mb-1">Sign in to MediSwitch</h3>
              <p className="text-muted small mb-4">Use your registered email address or mobile number.</p>

              {error && <div className="alert alert-danger py-2 small">{error}</div>}

              <form onSubmit={handleSubmit}>
                <div className="mb-3">
                  <label htmlFor="loginIdentifier" className="form-label fw-semibold">Email or Mobile Number</label>
                  <input
                    id="loginIdentifier"
                    type="text"
                    className="form-control"
                    placeholder="e.g. rudra@mediswitch.local or 9839000004"
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    required
                  />
                </div>
                <div className="mb-3">
                  <label htmlFor="loginPassword" className="form-label fw-semibold">Password</label>
                  <input
                    id="loginPassword"
                    type="password"
                    className="form-control"
                    placeholder="Enter password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                </div>
                <button type="submit" className="btn btn-primary w-100 fw-semibold" disabled={submitting}>
                  {submitting ? "Signing in..." : "Login"}
                </button>
              </form>

              <hr className="my-4" />

              <div className="mb-3">
                <div className="small fw-semibold text-secondary mb-2">Quick Fill — Local Prototype Demo Accounts:</div>
                <div className="d-flex flex-wrap gap-2">
                  {DEMO_ACCOUNTS.map((acct) => (
                    <button
                      key={acct.label}
                      type="button"
                      className="btn btn-outline-secondary btn-sm"
                      onClick={() => {
                        setIdentifier(acct.identifier);
                        setPassword(acct.password);
                        setError("");
                      }}
                    >
                      {acct.label}
                    </button>
                  ))}
                </div>
              </div>

              <p className="text-center small text-muted mb-0">
                New to MediSwitch? <Link to="/register">Create an account</Link>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
