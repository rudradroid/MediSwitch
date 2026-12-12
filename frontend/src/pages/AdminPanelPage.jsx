import React, { useEffect, useState } from "react";
import { api } from "../services/api";

export default function AdminPanelPage() {
  const [users, setUsers] = useState([]);
  const [pharmacies, setPharmacies] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadAdminData() {
    setLoading(true);
    setError("");
    try {
      const [usersRes, phRes, logsRes] = await Promise.all([
        api.getAdminUsers(),
        api.getAdminPharmacies(),
        api.getAuditLogs(),
      ]);
      setUsers(usersRes.results || []);
      setPharmacies(phRes.results || []);
      setLogs(logsRes.results || []);
    } catch (err) {
      setError(err.message || "Failed to load admin data.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAdminData();
  }, []);

  async function handleVerifyPharmacy(pharmacyId, status) {
    setNotice("");
    setError("");
    try {
      await api.verifyPharmacy(pharmacyId, status);
      setNotice(`Pharmacy #${pharmacyId} updated to '${status}' and logged to Audit_Logs.`);
      await loadAdminData();
    } catch (err) {
      setError(err.message || "Could not update pharmacy verification status.");
    }
  }

  return (
    <div className="container py-4">
      <div className="d-flex justify-content-between align-items-center mb-3">
        <div>
          <h2 className="fw-bold mb-0">Admin Panel — Pharmacies, Users &amp; Audit Logs</h2>
          <p className="text-muted small mb-0">
            Role-restricted administrative controls backed by MySQL `Pharmacies`, `Users`, and `Audit_Logs`.
          </p>
        </div>
        <button type="button" className="btn btn-outline-primary btn-sm" onClick={loadAdminData} disabled={loading}>
          Refresh
        </button>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      {loading ? (
        <div className="text-center py-5">
          <div className="spinner-border text-primary" role="status" />
        </div>
      ) : (
        <div className="row g-4">
          <div className="col-12">
            <div className="card shadow-sm border-0">
              <div className="card-header bg-white fw-bold">
                Participating Pharmacies &amp; Licence Verification ({pharmacies.length})
              </div>
              <div className="table-responsive">
                <table className="table table-hover table-sm align-middle mb-0 small">
                  <thead className="table-light">
                    <tr>
                      <th>ID</th>
                      <th>Pharmacy Name</th>
                      <th>Locality</th>
                      <th>Licence Ref</th>
                      <th>Status</th>
                      <th className="text-end">Admin Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pharmacies.map((ph) => (
                      <tr key={ph.pharmacy_id}>
                        <td>{ph.pharmacy_id}</td>
                        <td className="fw-semibold">{ph.name}</td>
                        <td>{ph.area_locality}</td>
                        <td><code>{ph.licence_reference}</code></td>
                        <td>
                          <span className={`badge text-uppercase ${ph.verification_status === "verified" ? "bg-success" : ph.verification_status === "pending" ? "bg-warning text-dark" : "bg-danger"}`}>
                            {ph.verification_status}
                          </span>
                        </td>
                        <td className="text-end">
                          <div className="d-inline-flex gap-1">
                            {ph.verification_status !== "verified" && (
                              <button type="button" className="btn btn-success btn-sm py-0" onClick={() => handleVerifyPharmacy(ph.pharmacy_id, "verified")}>
                                Approve
                              </button>
                            )}
                            {ph.verification_status !== "rejected" && (
                              <button type="button" className="btn btn-outline-danger btn-sm py-0" onClick={() => handleVerifyPharmacy(ph.pharmacy_id, "rejected")}>
                                Reject
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="col-12">
            <div className="card shadow-sm border-0">
              <div className="card-header bg-white fw-bold">Registered Users ({users.length})</div>
              <div className="table-responsive">
                <table className="table table-hover table-sm align-middle mb-0">
                  <thead className="table-light">
                    <tr>
                      <th>ID</th>
                      <th>Name</th>
                      <th>Email</th>
                      <th>Mobile</th>
                      <th>Role</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {users.map((u) => (
                      <tr key={u.user_id}>
                        <td>{u.user_id}</td>
                        <td className="fw-semibold">{u.name}</td>
                        <td>{u.email || "—"}</td>
                        <td>{u.mobile || "—"}</td>
                        <td><span className="badge bg-primary text-uppercase">{u.role}</span></td>
                        <td><span className={`badge ${u.is_active ? "bg-success" : "bg-secondary"}`}>{u.is_active ? "Active" : "Inactive"}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="col-12">
            <div className="card shadow-sm border-0">
              <div className="card-header bg-white fw-bold">Recent Audit Logs ({logs.length})</div>
              <div className="table-responsive">
                <table className="table table-striped table-sm align-middle mb-0">
                  <thead className="table-light">
                    <tr>
                      <th>Log ID</th>
                      <th>Timestamp</th>
                      <th>Actor</th>
                      <th>Action</th>
                      <th>Record</th>
                      <th>Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {logs.map((log) => (
                      <tr key={log.log_id}>
                        <td>{log.log_id}</td>
                        <td className="small text-nowrap">{new Date(log.timestamp).toLocaleString()}</td>
                        <td className="small">{log.user_name ? `${log.user_name} (${log.user_role})` : "Anonymous"}</td>
                        <td><span className="badge bg-dark">{log.action}</span></td>
                        <td className="small">{log.record_type} {log.record_id ? `#${log.record_id}` : ""}</td>
                        <td className="small text-muted">{log.details || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
