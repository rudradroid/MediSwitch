import React, { useEffect, useState } from "react";
import { api } from "../services/api";

export default function PharmacyDashboardPage() {
  const [pharmacies, setPharmacies] = useState([]);
  const [orders, setOrders] = useState([]);
  const [allMedicines, setAllMedicines] = useState([]);
  const [selectedPharmacyId, setSelectedPharmacyId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [invForm, setInvForm] = useState({ medicine_id: "", stock_quantity: "50", listed_price: "" });
  const [notesByOrder, setNotesByOrder] = useState({});
  const [showRegister, setShowRegister] = useState(false);
  const [regForm, setRegForm] = useState({
    name: "",
    address: "",
    area_locality: "",
    contact: "",
    licence_reference: "",
    estimated_fulfilment: "40-55 mins (sample estimate)",
  });

  async function loadDashboard() {
    setLoading(true);
    setError("");
    try {
      const [dashRes, medRes] = await Promise.all([
        api.getMyPharmacyDashboard(),
        api.searchMedicines({}),
      ]);
      const phList = dashRes.pharmacies || [];
      setPharmacies(phList);
      setOrders(dashRes.orders || []);
      setAllMedicines(medRes.results || []);
      if (phList.length > 0 && !selectedPharmacyId) setSelectedPharmacyId(phList[0].pharmacy_id);
    } catch (err) {
      setError(err.message || "Failed to load pharmacy dashboard.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  const activePharmacy = pharmacies.find((p) => p.pharmacy_id === selectedPharmacyId) || pharmacies[0] || null;

  async function handleSaveInventory(e) {
    e.preventDefault();
    if (!activePharmacy) return;
    setError("");
    setFeedback("");
    try {
      await api.upsertPharmacyInventory(activePharmacy.pharmacy_id, {
        medicine_id: Number(invForm.medicine_id),
        stock_quantity: Number(invForm.stock_quantity),
        listed_price: Number(invForm.listed_price),
      });
      setFeedback("Inventory updated and logged to Audit_Logs.");
      setInvForm({ medicine_id: "", stock_quantity: "50", listed_price: "" });
      await loadDashboard();
    } catch (err) {
      setError(err.message || "Failed to update inventory.");
    }
  }

  async function handleOrderAction(orderId, nextStatus) {
    setError("");
    setFeedback("");
    try {
      await api.updateOrderStatus(orderId, {
        order_status: nextStatus,
        pharmacy_note: notesByOrder[orderId] || "",
      });
      setFeedback(`Order #${orderId} updated to '${nextStatus}'.`);
      await loadDashboard();
    } catch (err) {
      setError(err.message || "Could not update order status.");
    }
  }

  async function handleRegisterPharmacy(e) {
    e.preventDefault();
    setError("");
    setFeedback("");
    try {
      await api.registerPharmacy(regForm);
      setFeedback("Pharmacy submitted for Admin verification (status: pending). Log in as Admin to approve it.");
      setShowRegister(false);
      setRegForm({
        name: "",
        address: "",
        area_locality: "",
        contact: "",
        licence_reference: "",
        estimated_fulfilment: "40-55 mins (sample estimate)",
      });
      await loadDashboard();
    } catch (err) {
      setError(err.message || "Pharmacy registration failed.");
    }
  }

  return (
    <div className="container py-4">
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
          <span className="badge bg-success mb-1">Module D • Partner Portal</span>
          <h2 className="fw-bold mb-0">Pharmacy Inventory &amp; Order Fulfilment Dashboard</h2>
        </div>
        <div className="d-flex gap-2">
          <button type="button" className="btn btn-outline-success btn-sm" onClick={() => setShowRegister((prev) => !prev)}>
            {showRegister ? "Close Registration Form" : "+ Register New Pharmacy"}
          </button>
          <button type="button" className="btn btn-outline-primary btn-sm" onClick={loadDashboard}>Refresh</button>
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      {showRegister && (
        <div className="card shadow-sm border-0 rounded-4 mb-4">
          <div className="card-header bg-white fw-bold">Register Participating Pharmacy (Submitted for Admin Review)</div>
          <div className="card-body">
            <form onSubmit={handleRegisterPharmacy} className="row g-2">
              <div className="col-md-4">
                <input type="text" className="form-control form-control-sm" placeholder="Pharmacy Business Name *" value={regForm.name} onChange={(e) => setRegForm({ ...regForm, name: e.target.value })} required />
              </div>
              <div className="col-md-4">
                <input type="text" className="form-control form-control-sm" placeholder="Lucknow Locality *" value={regForm.area_locality} onChange={(e) => setRegForm({ ...regForm, area_locality: e.target.value })} required />
              </div>
              <div className="col-md-4">
                <input type="text" className="form-control form-control-sm" placeholder="Drug Licence Reference *" value={regForm.licence_reference} onChange={(e) => setRegForm({ ...regForm, licence_reference: e.target.value })} required />
              </div>
              <div className="col-md-5">
                <input type="text" className="form-control form-control-sm" placeholder="Full Street Address *" value={regForm.address} onChange={(e) => setRegForm({ ...regForm, address: e.target.value })} required />
              </div>
              <div className="col-md-3">
                <input type="text" className="form-control form-control-sm" placeholder="Contact Phone *" value={regForm.contact} onChange={(e) => setRegForm({ ...regForm, contact: e.target.value })} required />
              </div>
              <div className="col-md-4">
                <button type="submit" className="btn btn-success btn-sm w-100 fw-semibold">Submit Pharmacy for Admin Verification</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {loading ? (
        <div className="text-center py-5 text-muted">Loading pharmacy dashboard...</div>
      ) : (
        <div className="row g-4">
          <div className="col-12">
            <div className="card shadow-sm border-0 rounded-4">
              <div className="card-header bg-white fw-bold d-flex justify-content-between">
                <span>Incoming Customer Orders &amp; Rx Verification Queue</span>
                <span className="badge bg-primary">{orders.length} order(s)</span>
              </div>
              <div className="card-body">
                {orders.length === 0 ? (
                  <div className="text-muted small">No orders received yet.</div>
                ) : (
                  <div className="d-flex flex-column gap-3">
                    {orders.map((ord) => (
                      <div key={ord.order_id} className="border rounded-3 p-3 bg-light">
                        <div className="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
                          <div>
                            <strong>Order #{ord.order_id}</strong> — {ord.pharmacy_name}
                            <div className="small text-muted">
                              Customer: <strong>{ord.user_name}</strong> ({ord.user_mobile || "N/A"}) • Address: {ord.delivery_address}
                            </div>
                          </div>
                          <div className="text-end">
                            <span className="badge bg-dark text-uppercase me-1">{ord.order_status.replace("_", " ")}</span>
                            <span className="fw-bold text-success">₹{Number(ord.total_amount).toFixed(2)}</span>
                          </div>
                        </div>

                        <div className="small mb-2">
                          <strong>Requested Items:</strong>{" "}
                          {ord.items.map((i) => `${i.brand_name} × ${i.quantity}${i.requires_prescription ? " [Rx]" : ""}`).join(", ")}
                        </div>

                        {ord.prescription_info && (
                          <div className="p-2 bg-warning-subtle border border-warning rounded-2 small mb-2 d-flex flex-wrap justify-content-between align-items-center gap-2">
                            <div>
                              <strong>Attached Prescription #{ord.prescription_info.prescription_id}:</strong>{" "}
                              {ord.prescription_info.original_filename} ({ord.prescription_info.processing_status}) — Verify manually before accepting!
                            </div>
                            <a href={ord.prescription_info.file_url} target="_blank" rel="noreferrer" className="btn btn-warning btn-sm fw-semibold">
                              Inspect Prescription File
                            </a>
                          </div>
                        )}

                        {!["delivered", "rejected", "cancelled"].includes(ord.order_status) && (
                          <div className="row g-2 align-items-center mt-2">
                            <div className="col-md-5">
                              <input
                                type="text"
                                className="form-control form-control-sm"
                                placeholder="Optional pharmacist note / clarification message..."
                                value={notesByOrder[ord.order_id] || ""}
                                onChange={(e) => setNotesByOrder((prev) => ({ ...prev, [ord.order_id]: e.target.value }))}
                              />
                            </div>
                            <div className="col-md-7 d-flex flex-wrap gap-2">
                              {["requested", "verification_pending", "clarification_needed"].includes(ord.order_status) && (
                                <>
                                  <button type="button" className="btn btn-success btn-sm" onClick={() => handleOrderAction(ord.order_id, "accepted")}>
                                    Verify &amp; Accept
                                  </button>
                                  <button type="button" className="btn btn-warning btn-sm" onClick={() => handleOrderAction(ord.order_id, "clarification_needed")}>
                                    Request Clarification
                                  </button>
                                  <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => handleOrderAction(ord.order_id, "rejected")}>
                                    Reject
                                  </button>
                                </>
                              )}
                              {ord.order_status === "accepted" && (
                                <button type="button" className="btn btn-primary btn-sm" onClick={() => handleOrderAction(ord.order_id, "packed")}>Mark Packed</button>
                              )}
                              {ord.order_status === "packed" && (
                                <button type="button" className="btn btn-primary btn-sm" onClick={() => handleOrderAction(ord.order_id, "dispatched")}>Dispatch Order</button>
                              )}
                              {ord.order_status === "dispatched" && (
                                <button type="button" className="btn btn-success btn-sm" onClick={() => handleOrderAction(ord.order_id, "delivered")}>Mark Delivered</button>
                              )}
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="col-12">
            <div className="card shadow-sm border-0 rounded-4">
              <div className="card-header bg-white d-flex flex-wrap justify-content-between align-items-center gap-2">
                <span className="fw-bold">Pharmacy Stock &amp; Price Inventory</span>
                <div className="d-flex flex-wrap gap-2">
                  {pharmacies.map((p) => (
                    <button
                      key={p.pharmacy_id}
                      type="button"
                      className={`btn btn-sm ${activePharmacy?.pharmacy_id === p.pharmacy_id ? "btn-primary" : "btn-outline-primary"}`}
                      onClick={() => setSelectedPharmacyId(p.pharmacy_id)}
                    >
                      {p.name} ({p.verification_status})
                    </button>
                  ))}
                </div>
              </div>

              {activePharmacy && (
                <div className="card-body">
                  <form onSubmit={handleSaveInventory} className="row g-2 align-items-end bg-light p-3 rounded-3 mb-3">
                    <div className="col-md-5">
                      <label className="form-label small fw-semibold mb-1">Add or Update Medicine Stock</label>
                      <select
                        className="form-select form-select-sm"
                        value={invForm.medicine_id}
                        onChange={(e) => setInvForm({ ...invForm, medicine_id: e.target.value })}
                        required
                      >
                        <option value="">— Select Medicine —</option>
                        {allMedicines.map((m) => (
                          <option key={m.medicine_id} value={m.medicine_id}>{m.brand_name} ({m.generic_name})</option>
                        ))}
                      </select>
                    </div>
                    <div className="col-md-2">
                      <label className="form-label small fw-semibold mb-1">Stock Qty</label>
                      <input type="number" min={0} className="form-control form-control-sm" value={invForm.stock_quantity} onChange={(e) => setInvForm({ ...invForm, stock_quantity: e.target.value })} required />
                    </div>
                    <div className="col-md-2">
                      <label className="form-label small fw-semibold mb-1">Price (INR)</label>
                      <input type="number" step="0.01" min={0.01} className="form-control form-control-sm" value={invForm.listed_price} onChange={(e) => setInvForm({ ...invForm, listed_price: e.target.value })} required />
                    </div>
                    <div className="col-md-3">
                      <button type="submit" className="btn btn-success btn-sm w-100 fw-semibold">Save Stock &amp; Price</button>
                    </div>
                  </form>

                  <div className="table-responsive">
                    <table className="table table-sm table-hover align-middle mb-0 small">
                      <thead className="table-light">
                        <tr>
                          <th>Medicine</th>
                          <th>Rule</th>
                          <th>Stock Qty</th>
                          <th>Listed Price</th>
                          <th>Quick Edit</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(activePharmacy.inventory || []).map((inv) => (
                          <tr key={inv.inventory_id}>
                            <td>
                              <strong>{inv.brand_name}</strong>
                              <div className="text-muted">{inv.generic_name}</div>
                            </td>
                            <td>{inv.requires_prescription ? "Rx" : "OTC"}</td>
                            <td className="fw-bold">{inv.stock_quantity}</td>
                            <td>₹{Number(inv.listed_price).toFixed(2)}</td>
                            <td>
                              <button
                                type="button"
                                className="btn btn-outline-secondary btn-sm py-0"
                                onClick={() =>
                                  setInvForm({
                                    medicine_id: String(inv.medicine_id),
                                    stock_quantity: String(inv.stock_quantity),
                                    listed_price: String(inv.listed_price),
                                  })
                                }
                              >
                                Load to Edit
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
