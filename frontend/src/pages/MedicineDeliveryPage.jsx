import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { useAuth } from "../context/AuthContext";

const STATUS_TIMELINE = [
  { key: "requested", label: "Requested" },
  { key: "verification_pending", label: "Rx Verification" },
  { key: "accepted", label: "Accepted" },
  { key: "packed", label: "Packed" },
  { key: "dispatched", label: "Dispatched" },
  { key: "delivered", label: "Delivered" },
];

function getStatusBadgeClass(st) {
  const map = {
    requested: "bg-secondary",
    verification_pending: "bg-warning text-dark",
    clarification_needed: "bg-warning text-dark",
    accepted: "bg-info text-dark",
    packed: "bg-primary",
    dispatched: "bg-primary",
    delivered: "bg-success",
    rejected: "bg-danger",
    cancelled: "bg-dark",
  };
  return map[st] || "bg-secondary";
}

function getTimelineStepIndex(status) {
  const map = {
    requested: 0,
    verification_pending: 1,
    clarification_needed: 1,
    accepted: 2,
    packed: 3,
    dispatched: 4,
    delivered: 5,
  };
  return map[status] ?? -1;
}

export default function MedicineDeliveryPage() {
  const { isAuthenticated } = useAuth();

  const [presets, setPresets] = useState([]);
  const [selectedLocation, setSelectedLocation] = useState({
    name: "University of Lucknow (Babuganj)",
    lat: 26.8639,
    lng: 80.9355,
  });
  const [searchQuery, setSearchQuery] = useState("");
  const [pharmacies, setPharmacies] = useState([]);
  const [loadingPharmacies, setLoadingPharmacies] = useState(true);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const [cartPharmacy, setCartPharmacy] = useState(null);
  const [cartItems, setCartItems] = useState([]);
  const [deliveryAddress, setDeliveryAddress] = useState("Babuganj, University of Lucknow, Lucknow 226007");
  const [paymentMethod, setPaymentMethod] = useState("COD");
  const [selectedRxId, setSelectedRxId] = useState("");
  const [userPrescriptions, setUserPrescriptions] = useState([]);
  const [uploadingRx, setUploadingRx] = useState(false);
  const [placingOrder, setPlacingOrder] = useState(false);

  const [orders, setOrders] = useState([]);

  async function loadPharmacies(loc = selectedLocation, q = searchQuery) {
    setLoadingPharmacies(true);
    setError("");
    try {
      const res = await api.discoverPharmacies({ q, lat: loc?.lat ?? "", lng: loc?.lng ?? "" });
      setPharmacies(res.results || []);
      if (res.location_presets && res.location_presets.length > 0) setPresets(res.location_presets);
    } catch (err) {
      setError(err.message || "Failed to load Lucknow pharmacies.");
    } finally {
      setLoadingPharmacies(false);
    }
  }

  async function loadUserData() {
    if (!isAuthenticated) return;
    try {
      const [ordRes, rxRes] = await Promise.all([api.getOrders(), api.getPrescriptions()]);
      setOrders(ordRes.results || []);
      setUserPrescriptions(rxRes.results || []);
    } catch {
      // Ignore secondary fetch errors
    }
  }

  useEffect(() => {
    loadPharmacies();
  }, [selectedLocation]);

  useEffect(() => {
    loadUserData();
  }, [isAuthenticated]);

  function handleUseGps() {
    if (!navigator.geolocation) {
      setError("Browser geolocation is not available. Select a Lucknow locality from the dropdown.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setSelectedLocation({
          name: "My Current GPS Location",
          lat: Number(pos.coords.latitude.toFixed(5)),
          lng: Number(pos.coords.longitude.toFixed(5)),
        });
      },
      () => setError("Location permission denied. Using selected Lucknow locality preset.")
    );
  }

  function handleAddToCart(pharmacy, invItem) {
    setError("");
    setSuccessMsg("");
    if (cartPharmacy && cartPharmacy.pharmacy_id !== pharmacy.pharmacy_id) {
      setCartPharmacy(pharmacy);
      setCartItems([{ ...invItem, quantity: 1 }]);
      return;
    }
    setCartPharmacy(pharmacy);
    setCartItems((prev) => {
      const exists = prev.find((i) => i.medicine_id === invItem.medicine_id);
      if (exists) {
        return prev.map((i) =>
          i.medicine_id === invItem.medicine_id
            ? { ...i, quantity: Math.min(i.quantity + 1, invItem.stock_quantity) }
            : i
        );
      }
      return [...prev, { ...invItem, quantity: 1 }];
    });
  }

  function updateCartQty(medicineId, delta) {
    setCartItems((prev) => {
      const next = prev
        .map((i) =>
          i.medicine_id === medicineId
            ? { ...i, quantity: Math.min(i.stock_quantity, i.quantity + delta) }
            : i
        )
        .filter((i) => i.quantity > 0);
      if (next.length === 0) setCartPharmacy(null);
      return next;
    });
  }

  async function handleQuickRxUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingRx(true);
    setError("");
    try {
      const res = await api.analyzePrescription(file);
      const newRx = res.prescription;
      setUserPrescriptions((prev) => [newRx, ...prev]);
      setSelectedRxId(String(newRx.prescription_id));
      setSuccessMsg(`Prescription #${newRx.prescription_id} uploaded and attached for pharmacist verification.`);
    } catch (err) {
      setError(err.message || "Failed to upload prescription.");
    } finally {
      setUploadingRx(false);
    }
  }

  const cartNeedsRx = cartItems.some((i) => i.requires_prescription);
  const cartTotal = cartItems.reduce((sum, i) => sum + Number(i.listed_price) * i.quantity, 0);

  async function handlePlaceOrder(e) {
    e.preventDefault();
    if (!isAuthenticated) {
      setError("Please login first to place a medicine order request.");
      return;
    }
    if (!cartPharmacy || cartItems.length === 0) return;
    if (cartNeedsRx && !selectedRxId) {
      setError("Your cart contains Prescription-Required (Rx) medicines. Please select or upload a prescription before submitting.");
      return;
    }

    setPlacingOrder(true);
    setError("");
    setSuccessMsg("");
    try {
      const res = await api.createOrder({
        pharmacy_id: cartPharmacy.pharmacy_id,
        delivery_address: deliveryAddress,
        payment_method: paymentMethod,
        prescription_id: selectedRxId ? Number(selectedRxId) : null,
        items: cartItems.map((i) => ({ medicine_id: i.medicine_id, quantity: i.quantity })),
      });
      setSuccessMsg(`Order #${res.order.order_id} submitted (${res.order.order_status.replace("_", " ")}) to ${cartPharmacy.name}!`);
      setCartItems([]);
      setCartPharmacy(null);
      setSelectedRxId("");
      await loadUserData();
    } catch (err) {
      setError(err.message || "Order request failed.");
    } finally {
      setPlacingOrder(false);
    }
  }

  async function handleCancelOrder(orderId) {
    try {
      await api.updateOrderStatus(orderId, { order_status: "cancelled", pharmacy_note: "Cancelled by customer" });
      await loadUserData();
    } catch (err) {
      setError(err.message || "Could not cancel order.");
    }
  }

  return (
    <div className="container py-4">
      <div className="mb-3">
        <span className="badge bg-success mb-1">Module D • Pharmacy-Partner Model</span>
        <h2 className="fw-bold mb-1">Medicine Delivery System (Lucknow Prototype)</h2>
        <p className="text-muted small mb-0">
          Discover verified participating Lucknow pharmacies by distance, check real-time stock,
          attach prescriptions for Rx medicines, and track fulfilment status.
        </p>
      </div>

      <div className="alert alert-info border-info small shadow-sm mb-4">
        <strong>Pharmacy-Partner Prototype Compliance:</strong> MediSwitch coordinates orders
        with participating sample pharmacies and does not operate an unlicensed warehouse or live
        delivery fleet. Prescription-required (<strong>Rx</strong>) medicines are never approved
        solely via OCR—manual pharmacist verification is required before acceptance.
      </div>

      <div className="card shadow-sm border-0 rounded-4 mb-4">
        <div className="card-body">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              loadPharmacies();
            }}
            className="row g-2 align-items-end"
          >
            <div className="col-md-4">
              <label className="form-label small fw-semibold mb-1">Delivery Locality (Lucknow)</label>
              <select
                className="form-select form-select-sm"
                value={selectedLocation.name}
                onChange={(e) => {
                  const found = presets.find((p) => p.name === e.target.value);
                  if (found) {
                    setSelectedLocation(found);
                    setDeliveryAddress(`${found.name}, Lucknow, Uttar Pradesh`);
                  }
                }}
              >
                {presets.map((p) => (
                  <option key={p.name} value={p.name}>{p.name}</option>
                ))}
                {!presets.some((p) => p.name === selectedLocation.name) && (
                  <option value={selectedLocation.name}>{selectedLocation.name}</option>
                )}
              </select>
            </div>

            <div className="col-md-2">
              <button type="button" className="btn btn-outline-secondary btn-sm w-100" onClick={handleUseGps}>
                Use GPS Location
              </button>
            </div>

            <div className="col-md-4">
              <label className="form-label small fw-semibold mb-1">Search Medicine or Pharmacy</label>
              <input
                type="text"
                className="form-control form-control-sm"
                placeholder="e.g. Dolo 650, Jan Aushadhi, Augmentin, Gomti Nagar..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>

            <div className="col-md-2 d-flex gap-1">
              <button type="submit" className="btn btn-success btn-sm flex-grow-1 fw-semibold">Find Stock</button>
              <button
                type="button"
                className="btn btn-outline-secondary btn-sm"
                onClick={() => {
                  setSearchQuery("");
                  loadPharmacies(selectedLocation, "");
                }}
              >
                Reset
              </button>
            </div>
          </form>
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}
      {successMsg && <div className="alert alert-success">{successMsg}</div>}

      <div className="row g-4">
        <div className="col-lg-8">
          <h5 className="fw-bold mb-3">Verified Participating Pharmacies ({pharmacies.length})</h5>

          {loadingPharmacies ? (
            <div className="card border-0 shadow-sm p-5 text-center text-muted">Finding nearby pharmacies...</div>
          ) : pharmacies.length === 0 ? (
            <div className="card border-0 shadow-sm p-4 text-center text-muted">No verified pharmacies matched your search.</div>
          ) : (
            <div className="d-flex flex-column gap-3">
              {pharmacies.map((ph) => (
                <div key={ph.pharmacy_id} className="card shadow-sm border-0 rounded-4">
                  <div className="card-body">
                    <div className="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
                      <div>
                        <div className="d-flex align-items-center gap-2 flex-wrap">
                          <h5 className="fw-bold mb-0">{ph.name}</h5>
                          <span className="badge bg-success-subtle text-success border">Verified Partner</span>
                          {ph.distance_km !== null && (
                            <span className="badge bg-primary-subtle text-primary">~{ph.distance_km} km away</span>
                          )}
                        </div>
                        <div className="small text-muted mt-1">{ph.address}</div>
                        <div className="small text-secondary">
                          <strong>Licence:</strong> {ph.licence_reference} • <strong>Contact:</strong> {ph.contact} •{" "}
                          <strong>Est. Fulfilment:</strong> {ph.estimated_fulfilment}
                        </div>
                      </div>
                    </div>

                    <div className="table-responsive mt-3">
                      <table className="table table-sm table-hover align-middle mb-0 small">
                        <thead className="table-light">
                          <tr>
                            <th>Medicine</th>
                            <th>Rule</th>
                            <th>Stock</th>
                            <th>Price</th>
                            <th className="text-end">Action</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(ph.inventory || []).map((inv) => (
                            <tr key={inv.inventory_id}>
                              <td>
                                <div className="fw-semibold">{inv.brand_name}</div>
                                <div className="text-muted">{inv.generic_name}</div>
                              </td>
                              <td>
                                <span className={`badge ${inv.requires_prescription ? "bg-warning text-dark" : "bg-success-subtle text-success"}`}>
                                  {inv.requires_prescription ? "Rx Required" : "OTC"}
                                </span>
                              </td>
                              <td>
                                {inv.stock_quantity > 0 ? (
                                  <span className="text-success fw-semibold">{inv.stock_quantity} in stock</span>
                                ) : (
                                  <span className="text-danger">Out of stock</span>
                                )}
                              </td>
                              <td className="fw-bold">₹{Number(inv.listed_price).toFixed(2)}</td>
                              <td className="text-end">
                                <button
                                  type="button"
                                  className="btn btn-outline-success btn-sm py-0"
                                  disabled={inv.stock_quantity <= 0}
                                  onClick={() => handleAddToCart(ph, inv)}
                                >
                                  + Add
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="col-lg-4">
          <div className="card shadow-sm border-0 rounded-4 sticky-top" style={{ top: "80px" }}>
            <div className="card-header bg-white fw-bold d-flex justify-content-between">
              <span>Order Request Cart</span>
              <span className="badge bg-success">{cartItems.length} item(s)</span>
            </div>
            <div className="card-body">
              {cartItems.length === 0 ? (
                <div className="text-muted small text-center py-3">
                  Click <strong>+ Add</strong> beside any medicine to start an order request with a verified Lucknow pharmacy.
                </div>
              ) : (
                <form onSubmit={handlePlaceOrder}>
                  <div className="small fw-semibold text-primary mb-2">Pharmacy: {cartPharmacy?.name}</div>

                  <div className="d-flex flex-column gap-2 mb-3">
                    {cartItems.map((item) => (
                      <div key={item.medicine_id} className="border rounded-3 p-2 d-flex justify-content-between align-items-center small">
                        <div>
                          <div className="fw-semibold">
                            {item.brand_name} {item.requires_prescription && <span className="badge bg-warning text-dark">Rx</span>}
                          </div>
                          <div className="text-muted">₹{Number(item.listed_price).toFixed(2)} each</div>
                        </div>
                        <div className="d-flex align-items-center gap-1">
                          <button type="button" className="btn btn-outline-secondary btn-sm py-0 px-2" onClick={() => updateCartQty(item.medicine_id, -1)}>-</button>
                          <span className="fw-bold px-1">{item.quantity}</span>
                          <button type="button" className="btn btn-outline-secondary btn-sm py-0 px-2" onClick={() => updateCartQty(item.medicine_id, 1)}>+</button>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="d-flex justify-content-between fw-bold border-top pt-2 mb-3">
                    <span>Estimated Total</span>
                    <span className="text-success">₹{cartTotal.toFixed(2)}</span>
                  </div>

                  {!isAuthenticated ? (
                    <div className="alert alert-warning small">
                      Please <Link to="/login">login</Link> to submit this order request.
                    </div>
                  ) : (
                    <>
                      <div className="mb-3">
                        <label className="form-label small fw-semibold mb-1">Delivery Address *</label>
                        <textarea rows={2} className="form-control form-control-sm" value={deliveryAddress} onChange={(e) => setDeliveryAddress(e.target.value)} required />
                      </div>

                      <div className={`p-2 rounded-3 mb-3 border ${cartNeedsRx ? "border-warning bg-warning-subtle" : "bg-light"}`}>
                        <label className="form-label small fw-bold mb-1">
                          {cartNeedsRx ? "Prescription Required (Mandatory for Rx Items) *" : "Attach Prescription (Optional for OTC)"}
                        </label>
                        <select
                          className="form-select form-select-sm mb-2"
                          value={selectedRxId}
                          onChange={(e) => setSelectedRxId(e.target.value)}
                          required={cartNeedsRx}
                        >
                          <option value="">— Select uploaded prescription —</option>
                          {userPrescriptions.map((rx) => (
                            <option key={rx.prescription_id} value={rx.prescription_id}>
                              #{rx.prescription_id} • {rx.original_filename} ({rx.processing_status})
                            </option>
                          ))}
                        </select>
                        <label className="form-label small text-muted mb-1">Or upload a prescription image/PDF now:</label>
                        <input type="file" accept=".png,.jpg,.jpeg,.webp,.pdf" className="form-control form-control-sm" disabled={uploadingRx} onChange={handleQuickRxUpload} />
                        {uploadingRx && <div className="small text-primary mt-1">Uploading prescription...</div>}
                      </div>

                      <div className="mb-3">
                        <label className="form-label small fw-semibold mb-1">Payment Option (Prototype)</label>
                        <select className="form-select form-select-sm" value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                          <option value="COD">Cash on Delivery (COD)</option>
                          <option value="ONLINE_DEMO">Online Payment (Prototype Demo)</option>
                        </select>
                      </div>

                      <button type="submit" className="btn btn-success w-100 fw-semibold" disabled={placingOrder}>
                        {placingOrder ? "Submitting Order..." : "Submit Order Request"}
                      </button>
                    </>
                  )}
                </form>
              )}
            </div>
          </div>
        </div>
      </div>

      {isAuthenticated && (
        <div className="mt-5">
          <div className="d-flex justify-content-between align-items-center mb-3">
            <h4 className="fw-bold mb-0">My Order Requests &amp; Delivery Tracking ({orders.length})</h4>
            <button type="button" className="btn btn-outline-primary btn-sm" onClick={loadUserData}>Refresh Status</button>
          </div>

          {orders.length === 0 ? (
            <div className="card border-0 shadow-sm p-4 text-muted small">You have not placed any medicine order requests yet.</div>
          ) : (
            <div className="d-flex flex-column gap-3">
              {orders.map((ord) => {
                const activeIdx = getTimelineStepIndex(ord.order_status);
                const isTerminated = ord.order_status === "rejected" || ord.order_status === "cancelled";
                return (
                  <div key={ord.order_id} className="card shadow-sm border-0 rounded-4">
                    <div className="card-body">
                      <div className="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3">
                        <div>
                          <div className="d-flex align-items-center gap-2 flex-wrap">
                            <span className="fw-bold fs-5">Order #{ord.order_id}</span>
                            <span className={`badge text-uppercase ${getStatusBadgeClass(ord.order_status)}`}>
                              {ord.order_status.replace("_", " ")}
                            </span>
                            <span className="badge bg-light text-dark border">{ord.payment_method} ({ord.payment_status})</span>
                          </div>
                          <div className="small text-muted">
                            {ord.pharmacy_name} ({ord.pharmacy_area}) • Total: <strong>₹{Number(ord.total_amount).toFixed(2)}</strong>
                          </div>
                        </div>

                        {["requested", "verification_pending", "clarification_needed"].includes(ord.order_status) && (
                          <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => handleCancelOrder(ord.order_id)}>
                            Cancel Order
                          </button>
                        )}
                      </div>

                      {!isTerminated && (
                        <div className="d-flex flex-wrap gap-2 mb-3">
                          {STATUS_TIMELINE.map((step, idx) => (
                            <span
                              key={step.key}
                              className={`badge rounded-pill px-3 py-2 ${idx <= activeIdx ? "bg-success" : "bg-light text-secondary border"}`}
                            >
                              {idx + 1}. {step.label}
                            </span>
                          ))}
                        </div>
                      )}

                      {ord.pharmacy_note && (
                        <div className="alert alert-warning py-2 small mb-2">
                          <strong>Pharmacy Note:</strong> {ord.pharmacy_note}
                        </div>
                      )}

                      <div className="row g-2 small text-muted">
                        <div className="col-md-6">
                          <strong>Items:</strong> {ord.items.map((i) => `${i.brand_name} × ${i.quantity}`).join(", ")}
                        </div>
                        <div className="col-md-6">
                          <strong>Delivery Tracking:</strong> {ord.delivery?.tracking_reference || "Pending"} •{" "}
                          {ord.delivery?.delivery_partner} ({ord.delivery?.delivery_status?.replace("_", " ")})
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
