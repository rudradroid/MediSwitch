import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({ name: "", email: "", mobile: "", password: "", role: "user" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const newUser = await register({
        name: form.name,
        email: form.email || null,
        mobile: form.mobile || null,
        password: form.password,
        role: form.role,
      });
      navigate(newUser.role === "pharmacy" ? "/pharmacy-dashboard" : "/", { replace: true });
    } catch (err) {
      setError(err.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="container py-5">
      <div className="row justify-content-center">
        <div className="col-md-7 col-lg-5">
          <div className="card shadow-sm border-0 rounded-4">
            <div className="card-body p-4">
              <h3 className="fw-bold mb-1">Create MediSwitch Account</h3>
              <p className="text-muted small mb-4">Register as a Patient/User or Participating Pharmacy Partner.</p>

              {error && <div className="alert alert-danger py-2 small">{error}</div>}

              <form onSubmit={handleSubmit}>
                <div className="mb-3">
                  <label className="form-label fw-semibold">Full Name</label>
                  <input type="text" className="form-control" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
                </div>
                <div className="mb-3">
                  <label className="form-label fw-semibold">Email Address</label>
                  <input type="email" className="form-control" placeholder="name@example.com" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
                </div>
                <div className="mb-3">
                  <label className="form-label fw-semibold">Mobile Number (10 digits)</label>
                  <input type="tel" className="form-control" placeholder="98XXXXXXXX" value={form.mobile} onChange={(e) => setForm({ ...form, mobile: e.target.value })} />
                  <div className="form-text">Provide at least an email address or a mobile number.</div>
                </div>
                <div className="mb-3">
                  <label className="form-label fw-semibold">Account Role</label>
                  <select className="form-select" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                    <option value="user">Patient / Regular User</option>
                    <option value="pharmacy">Pharmacy Partner</option>
                  </select>
                </div>
                <div className="mb-3">
                  <label className="form-label fw-semibold">Password (min. 8 characters)</label>
                  <input type="password" className="form-control" minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
                </div>
                <button type="submit" className="btn btn-primary w-100 fw-semibold" disabled={submitting}>
                  {submitting ? "Creating Account..." : "Register"}
                </button>
              </form>

              <p className="text-center small text-muted mt-3 mb-0">
                Already have an account? <Link to="/login">Sign in</Link>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
