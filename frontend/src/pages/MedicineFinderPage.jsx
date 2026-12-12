import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { useAuth } from "../context/AuthContext";

const QUICK_SEARCHES = [
  "Dolo 650",
  "Augmentin 625 Duo",
  "Combiflam",
  "Pan 40",
  "Glycomet 500",
  "Paracetamol",
  "Electral ORS",
];

function formatInr(amount) {
  if (amount === null || amount === undefined) return "N/A";
  return `₹${Number(amount).toFixed(2)}`;
}

export default function MedicineFinderPage() {
  const { user } = useAuth();
  const [query, setQuery] = useState("");
  const [dosageForm, setDosageForm] = useState("");
  const [releaseType, setReleaseType] = useState("");
  const [filterOptions, setFilterOptions] = useState({
    dosage_forms: [],
    release_types: [],
  });

  const [medicines, setMedicines] = useState([]);
  const [loadingList, setLoadingList] = useState(true);
  const [listError, setListError] = useState("");

  const [selectedId, setSelectedId] = useState(null);
  const [subData, setSubData] = useState(null);
  const [loadingSub, setLoadingSub] = useState(false);
  const [subError, setSubError] = useState("");
  const [showExcluded, setShowExcluded] = useState(true);

  const [priceFormOpen, setPriceFormOpen] = useState(false);
  const [priceForm, setPriceForm] = useState({
    pack_size: "",
    unit_count: "",
    pack_unit: "tablet",
    price: "",
    source: "Admin Updated Reference",
    updated_at: new Date().toISOString().slice(0, 10),
  });
  const [priceFeedback, setPriceFeedback] = useState("");

  async function fetchMedicines(searchParams = {}) {
    setLoadingList(true);
    setListError("");
    try {
      const res = await api.searchMedicines({
        q: searchParams.q !== undefined ? searchParams.q : query,
        dosage_form:
          searchParams.dosage_form !== undefined ? searchParams.dosage_form : dosageForm,
        release_type:
          searchParams.release_type !== undefined ? searchParams.release_type : releaseType,
      });
      setMedicines(res.results || []);
      if (res.filters) setFilterOptions(res.filters);
      if (res.results && res.results.length > 0) {
        const stillPresent = res.results.some((m) => m.medicine_id === selectedId);
        if (!stillPresent) selectMedicine(res.results[0].medicine_id);
      } else {
        setSelectedId(null);
        setSubData(null);
      }
    } catch (err) {
      setListError(err.message || "Could not load medicines from backend.");
    } finally {
      setLoadingList(false);
    }
  }

  async function selectMedicine(medicineId) {
    setSelectedId(medicineId);
    setLoadingSub(true);
    setSubError("");
    setPriceFormOpen(false);
    setPriceFeedback("");
    try {
      const res = await api.getMedicineSubstitutes(medicineId);
      setSubData(res);
    } catch (err) {
      setSubError(err.message || "Failed to load substitute comparison.");
    } finally {
      setLoadingSub(false);
    }
  }

  useEffect(() => {
    fetchMedicines({ q: "", dosage_form: "", release_type: "" });
  }, []);

  function handleSearchSubmit(e) {
    e.preventDefault();
    fetchMedicines();
  }

  function handleQuickChip(term) {
    setQuery(term);
    setDosageForm("");
    setReleaseType("");
    fetchMedicines({ q: term, dosage_form: "", release_type: "" });
  }

  function handleClear() {
    setQuery("");
    setDosageForm("");
    setReleaseType("");
    fetchMedicines({ q: "", dosage_form: "", release_type: "" });
  }

  async function handleAddPriceSubmit(e) {
    e.preventDefault();
    if (!selectedId) return;
    setPriceFeedback("");
    try {
      await api.addMedicinePrice(selectedId, {
        pack_size: priceForm.pack_size,
        unit_count: priceForm.unit_count ? Number(priceForm.unit_count) : null,
        pack_unit: priceForm.unit_count ? priceForm.pack_unit : null,
        price: Number(priceForm.price),
        source: priceForm.source,
        updated_at: priceForm.updated_at,
      });
      setPriceFeedback("Price record saved and logged to Audit_Logs.");
      setPriceFormOpen(false);
      await fetchMedicines();
      await selectMedicine(selectedId);
    } catch (err) {
      setPriceFeedback(`Error: ${err.message}`);
    }
  }

  const target = subData?.medicine;

  return (
    <div className="container py-4">
      <div className="d-flex flex-column flex-md-row justify-content-between align-items-md-center mb-3 gap-2">
        <div>
          <span className="badge bg-primary mb-1">Module A</span>
          <h2 className="fw-bold mb-0">Generic Medicine Substitute Finder</h2>
          <p className="text-muted small mb-0">
            Strict matching across active ingredients, strengths, dosage form, route, and release
            type with transparent price sources.
          </p>
        </div>
      </div>

      <div className="card shadow-sm border-0 rounded-4 mb-4">
        <div className="card-body">
          <form onSubmit={handleSearchSubmit} className="row g-2 align-items-end">
            <div className="col-md-5">
              <label htmlFor="medSearchInput" className="form-label small fw-semibold mb-1">
                Search Brand, Generic Name, or Active Ingredient
              </label>
              <input
                id="medSearchInput"
                type="text"
                className="form-control"
                placeholder="e.g. Dolo 650, Augmentin, Paracetamol, Clavulanic Acid..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </div>

            <div className="col-md-3">
              <label htmlFor="dosageFormFilter" className="form-label small fw-semibold mb-1">
                Dosage Form
              </label>
              <select
                id="dosageFormFilter"
                className="form-select"
                value={dosageForm}
                onChange={(e) => {
                  setDosageForm(e.target.value);
                  fetchMedicines({ dosage_form: e.target.value });
                }}
              >
                <option value="">All Forms</option>
                {filterOptions.dosage_forms.map((f) => (
                  <option key={f} value={f}>{f}</option>
                ))}
              </select>
            </div>

            <div className="col-md-2">
              <label htmlFor="releaseTypeFilter" className="form-label small fw-semibold mb-1">
                Release Type
              </label>
              <select
                id="releaseTypeFilter"
                className="form-select"
                value={releaseType}
                onChange={(e) => {
                  setReleaseType(e.target.value);
                  fetchMedicines({ release_type: e.target.value });
                }}
              >
                <option value="">All Release Types</option>
                {filterOptions.release_types.map((r) => (
                  <option key={r} value={r}>{r}</option>
                ))}
              </select>
            </div>

            <div className="col-md-2 d-flex gap-2">
              <button type="submit" className="btn btn-primary flex-grow-1 fw-semibold">Search</button>
              <button type="button" className="btn btn-outline-secondary" onClick={handleClear}>Reset</button>
            </div>
          </form>

          <div className="mt-3 d-flex flex-wrap align-items-center gap-2">
            <span className="small text-muted fw-semibold">Try demo examples:</span>
            {QUICK_SEARCHES.map((term) => (
              <button
                key={term}
                type="button"
                className="btn btn-outline-primary btn-sm rounded-pill py-0 px-2"
                onClick={() => handleQuickChip(term)}
              >
                {term}
              </button>
            ))}
          </div>
        </div>
      </div>

      {listError && <div className="alert alert-danger">{listError}</div>}

      <div className="row g-4">
        <div className="col-lg-4">
          <div className="card shadow-sm border-0 rounded-4">
            <div className="card-header bg-white fw-bold d-flex justify-content-between align-items-center">
              <span>Medicines Found</span>
              <span className="badge bg-secondary">{medicines.length}</span>
            </div>
            <div className="list-group list-group-flush" style={{ maxHeight: "700px", overflowY: "auto" }}>
              {loadingList ? (
                <div className="p-4 text-center text-muted small">Loading medicines...</div>
              ) : medicines.length === 0 ? (
                <div className="p-4 text-center text-muted small">
                  No medicines matched your query. Try searching &ldquo;Paracetamol&rdquo; or click Reset.
                </div>
              ) : (
                medicines.map((med) => {
                  const isActive = med.medicine_id === selectedId;
                  return (
                    <button
                      key={med.medicine_id}
                      type="button"
                      onClick={() => selectMedicine(med.medicine_id)}
                      className={`list-group-item list-group-item-action text-start ${isActive ? "active" : ""}`}
                    >
                      <div className="d-flex justify-content-between align-items-start gap-2">
                        <div className="fw-bold">{med.brand_name}</div>
                        <span className={`badge ${med.requires_prescription ? "bg-warning text-dark" : isActive ? "bg-light text-primary" : "bg-success-subtle text-success border"}`}>
                          {med.requires_prescription ? "Rx" : "OTC"}
                        </span>
                      </div>
                      <div className={`small ${isActive ? "text-white-50" : "text-muted"}`}>{med.generic_name}</div>
                      <div className="d-flex flex-wrap gap-1 mt-1">
                        <span className={`badge ${isActive ? "bg-light text-dark" : "bg-light text-secondary border"}`}>{med.dosage_form}</span>
                        <span className={`badge ${isActive ? "bg-light text-dark" : "bg-light text-secondary border"}`}>{med.release_type}</span>
                        {med.latest_price && (
                          <span className={`badge ${isActive ? "bg-dark text-white" : "bg-primary-subtle text-primary"}`}>
                            {formatInr(med.latest_price.price)}
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })
              )}
            </div>
          </div>
        </div>

        <div className="col-lg-8">
          {loadingSub ? (
            <div className="card shadow-sm border-0 rounded-4 p-5 text-center">
              <div className="spinner-border text-primary mx-auto mb-2" role="status" />
              <div className="text-muted small">Running strict pharmaceutical attribute checks...</div>
            </div>
          ) : subError ? (
            <div className="alert alert-danger">{subError}</div>
          ) : !target ? (
            <div className="card shadow-sm border-0 rounded-4 p-5 text-center text-muted">
              Select a medicine on the left to inspect its ingredients and strictly matched potential substitutes.
            </div>
          ) : (
            <div className="d-flex flex-column gap-4">
              <div className="card shadow-sm border-0 rounded-4">
                <div className="card-body">
                  <div className="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
                    <div>
                      <span className="badge bg-primary-subtle text-primary border mb-1">Selected Medicine</span>
                      <h3 className="fw-bold mb-0">{target.brand_name}</h3>
                      <div className="text-muted">{target.generic_name}</div>
                    </div>
                    <div className="text-md-end">
                      {target.latest_price ? (
                        <>
                          <div className="fs-4 fw-bold text-primary">{formatInr(target.latest_price.price)}</div>
                          <div className="small text-muted">{target.latest_price.pack_size}</div>
                          {target.latest_price.per_unit_price !== null ? (
                            <div className="small fw-semibold text-success">
                              {formatInr(target.latest_price.per_unit_price)} / {target.latest_price.pack_unit}
                            </div>
                          ) : (
                            <div className="small text-secondary">{target.latest_price.per_unit_note}</div>
                          )}
                        </>
                      ) : (
                        <span className="badge bg-secondary">Price Unavailable</span>
                      )}
                    </div>
                  </div>

                  <div className="row g-2 small mt-2 pt-2 border-top">
                    <div className="col-sm-6 col-md-3">
                      <span className="text-muted d-block">Dosage Form</span>
                      <strong>{target.dosage_form}</strong>
                    </div>
                    <div className="col-sm-6 col-md-3">
                      <span className="text-muted d-block">Route</span>
                      <strong>{target.route}</strong>
                    </div>
                    <div className="col-sm-6 col-md-3">
                      <span className="text-muted d-block">Release Type</span>
                      <strong>{target.release_type}</strong>
                    </div>
                    <div className="col-sm-6 col-md-3">
                      <span className="text-muted d-block">Prescription Rule</span>
                      <strong>{target.requires_prescription ? "Prescription Required (Rx)" : "Standard / OTC"}</strong>
                    </div>
                  </div>

                  <div className="mt-3">
                    <div className="small text-muted fw-semibold mb-1">
                      Active Ingredients &amp; Exact Strengths ({target.ingredients.length}):
                    </div>
                    <div className="d-flex flex-wrap gap-2">
                      {target.ingredients.map((ing) => (
                        <span key={ing.ingredient_id} className="badge bg-info-subtle text-dark border border-info-subtle px-3 py-2">
                          {ing.display}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="mt-3 small text-muted d-flex flex-wrap justify-content-between gap-2">
                    <span><strong>Manufacturer:</strong> {target.manufacturer}</span>
                    {target.latest_price && (
                      <span><strong>Price Source:</strong> {target.latest_price.source} (Updated: {target.latest_price.updated_at})</span>
                    )}
                  </div>

                  {user?.role === "admin" && (
                    <div className="mt-3 pt-2 border-top">
                      <button type="button" className="btn btn-outline-dark btn-sm" onClick={() => setPriceFormOpen((prev) => !prev)}>
                        {priceFormOpen ? "Close Admin Price Form" : "Admin: Add Updated Price"}
                      </button>
                      {priceFeedback && <span className="ms-3 small fw-semibold text-success">{priceFeedback}</span>}
                      {priceFormOpen && (
                        <form onSubmit={handleAddPriceSubmit} className="row g-2 mt-2 bg-light p-3 rounded-3">
                          <div className="col-md-4">
                            <input type="text" className="form-control form-control-sm" placeholder="Pack Size" value={priceForm.pack_size} onChange={(e) => setPriceForm({ ...priceForm, pack_size: e.target.value })} required />
                          </div>
                          <div className="col-md-2">
                            <input type="number" step="0.01" className="form-control form-control-sm" placeholder="Price (INR)" value={priceForm.price} onChange={(e) => setPriceForm({ ...priceForm, price: e.target.value })} required />
                          </div>
                          <div className="col-md-2">
                            <input type="number" step="0.01" className="form-control form-control-sm" placeholder="Unit Count" value={priceForm.unit_count} onChange={(e) => setPriceForm({ ...priceForm, unit_count: e.target.value })} />
                          </div>
                          <div className="col-md-2">
                            <input type="text" className="form-control form-control-sm" placeholder="Unit (tablet/ml)" value={priceForm.pack_unit} onChange={(e) => setPriceForm({ ...priceForm, pack_unit: e.target.value })} />
                          </div>
                          <div className="col-md-2">
                            <button type="submit" className="btn btn-dark btn-sm w-100">Save Price</button>
                          </div>
                        </form>
                      )}
                    </div>
                  )}
                </div>
              </div>

              <div className="alert alert-warning border-warning mb-0 small shadow-sm">
                <strong>Medical Consultation Required:</strong> {subData.consultation_notice}
              </div>

              <div className="card shadow-sm border-0 rounded-4">
                <div className="card-header bg-white d-flex justify-content-between align-items-center">
                  <span className="fw-bold text-success">Strictly Matched Potential Alternatives ({subData.match_count})</span>
                  <span className="badge bg-success-subtle text-success border">100% Attribute &amp; Ingredient Match</span>
                </div>

                {subData.potential_matches.length === 0 ? (
                  <div className="card-body text-muted small">
                    No other medicine in the local database strictly matches all active ingredients, exact strengths, dosage form, route, and release type for <strong>{target.brand_name}</strong>.
                  </div>
                ) : (
                  <div className="table-responsive">
                    <table className="table table-hover align-middle mb-0 small">
                      <thead className="table-light">
                        <tr>
                          <th>Medicine &amp; Manufacturer</th>
                          <th>Pack &amp; Price</th>
                          <th>Per-Unit Comparison</th>
                          <th>Source &amp; Last Updated</th>
                        </tr>
                      </thead>
                      <tbody>
                        {subData.potential_matches.map((m) => {
                          const lp = m.latest_price;
                          const pc = m.price_comparison;
                          return (
                            <tr key={m.medicine_id}>
                              <td>
                                <div className="d-flex align-items-center gap-2 flex-wrap">
                                  <span className="fw-bold">{m.brand_name}</span>
                                  <span className="badge bg-success">{m.match_label}</span>
                                </div>
                                <div className="text-muted">{m.manufacturer}</div>
                                <div className="text-secondary mt-1">{m.ingredients.map((i) => i.display).join(" + ")}</div>
                              </td>
                              <td>
                                {lp ? (
                                  <>
                                    <div className="fw-bold">{formatInr(lp.price)}</div>
                                    <div className="text-muted">{lp.pack_size}</div>
                                  </>
                                ) : "N/A"}
                              </td>
                              <td>
                                {lp && lp.per_unit_price !== null ? (
                                  <>
                                    <div className="fw-bold text-primary">{formatInr(lp.per_unit_price)} / {lp.pack_unit}</div>
                                    {pc && pc.savings_percent > 0 && (
                                      <span className="badge bg-success-subtle text-success border">~{pc.savings_percent}% lower / {lp.pack_unit}</span>
                                    )}
                                    {pc && pc.savings_percent < 0 && (
                                      <span className="badge bg-light text-secondary border">~{Math.abs(pc.savings_percent)}% higher / {lp.pack_unit}</span>
                                    )}
                                  </>
                                ) : (
                                  <span className="text-muted">{pc?.comparison_note || "Per-unit N/A"}</span>
                                )}
                              </td>
                              <td>
                                {lp ? (
                                  <>
                                    <div>{lp.source}</div>
                                    <div className="text-muted">Updated: {lp.updated_at}</div>
                                  </>
                                ) : "—"}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {subData.excluded_near_matches && subData.excluded_near_matches.length > 0 && (
                <div className="card shadow-sm border-danger-subtle rounded-4">
                  <div className="card-header bg-danger-subtle d-flex justify-content-between align-items-center">
                    <span className="fw-bold text-danger">Safety Check — Excluded Similar Medicines ({subData.excluded_near_matches.length})</span>
                    <button type="button" className="btn btn-sm btn-outline-danger py-0" onClick={() => setShowExcluded((prev) => !prev)}>
                      {showExcluded ? "Hide" : "Show"}
                    </button>
                  </div>
                  {showExcluded && (
                    <div className="card-body">
                      <p className="small text-muted mb-3">
                        These medicines share at least one active ingredient with <strong>{target.brand_name}</strong> but were <strong>safely rejected</strong> because they failed MediSwitch&apos;s strict pharmaceutical matching rules:
                      </p>
                      <div className="d-flex flex-column gap-2">
                        {subData.excluded_near_matches.map((ex) => (
                          <div key={ex.medicine_id} className="border rounded-3 p-2 bg-light d-flex flex-column flex-md-row justify-content-between gap-2">
                            <div>
                              <div className="fw-bold small">{ex.brand_name}</div>
                              <div className="text-muted small">
                                {ex.ingredients.map((i) => i.display).join(" + ")} • {ex.dosage_form} • {ex.release_type}
                              </div>
                            </div>
                            <div className="d-flex flex-wrap gap-1 align-items-center">
                              {ex.mismatch_reasons.map((reason) => (
                                <span key={reason} className="badge bg-danger text-wrap text-start">{reason}</span>
                              ))}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              <div className="card border-0 bg-white shadow-sm rounded-4">
                <div className="card-body small text-muted">
                  <div className="fw-bold text-dark mb-1">Strict Matching Checks Enforced (Synopsis Sec. 5.1):</div>
                  <ul className="mb-0">
                    {subData.matching_rules_applied.map((rule) => (
                      <li key={rule}>{rule}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
