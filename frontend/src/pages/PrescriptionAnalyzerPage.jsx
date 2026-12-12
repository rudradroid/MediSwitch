import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";

const WORKFLOW_STEPS = [
  "1. Upload / Capture",
  "2. OpenCV Preprocess",
  "3. Tesseract OCR",
  "4. Medicine Match",
  "5. User Review & Edit",
  "6. Structured Report",
];

function createEmptyItem() {
  return {
    localKey: `new_${Date.now()}_${Math.random()}`,
    matched_medicine_id: null,
    extracted_name: "",
    confirmed_name: "",
    strength: "",
    frequency: "",
    duration: "",
    dosage_text: "",
    is_uncertain: true,
    confidence_note: "Manually added — verify with doctor/pharmacist",
    matched_medicine_info: null,
  };
}

export default function PrescriptionAnalyzerPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const [history, setHistory] = useState([]);
  const [allMedicines, setAllMedicines] = useState([]);

  const [activeRx, setActiveRx] = useState(null);
  const [ocrSummary, setOcrSummary] = useState(null);
  const [editableItems, setEditableItems] = useState([]);
  const [acknowledged, setAcknowledged] = useState(false);
  const [showRawOcr, setShowRawOcr] = useState(false);

  const [cameraOpen, setCameraOpen] = useState(false);
  const [cameraError, setCameraError] = useState("");
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  async function loadInitialData() {
    try {
      const [rxRes, medRes] = await Promise.all([
        api.getPrescriptions(),
        api.searchMedicines({}),
      ]);
      setHistory(rxRes.results || []);
      setAllMedicines(medRes.results || []);
    } catch (err) {
      setError(err.message || "Failed to load saved prescriptions.");
    }
  }

  useEffect(() => {
    loadInitialData();
    return () => stopCamera();
  }, []);

  function hydrateEditorFromPrescription(rx) {
    setActiveRx(rx);
    setAcknowledged(rx.processing_status === "confirmed");
    const mapped = (rx.items || []).map((item, idx) => ({
      localKey: `item_${item.item_id || idx}`,
      item_id: item.item_id,
      matched_medicine_id: item.matched_medicine_id || "",
      extracted_name: item.extracted_name || "",
      confirmed_name: item.confirmed_name || item.extracted_name || "",
      strength: item.strength || "",
      frequency: item.frequency || "",
      duration: item.duration || "",
      dosage_text: item.dosage_text || "",
      is_uncertain: Boolean(item.is_uncertain),
      confidence_note: item.confidence_note || "",
      matched_medicine_info: item.matched_medicine_info || null,
    }));
    setEditableItems(mapped.length > 0 ? mapped : [createEmptyItem()]);
  }

  async function handleAnalyzeSubmit(e) {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please choose a prescription image (PNG, JPG, WEBP) or PDF file first.");
      return;
    }
    setAnalyzing(true);
    setError("");
    setSuccessMsg("");
    try {
      const res = await api.analyzePrescription(selectedFile);
      setOcrSummary(res.ocr_summary || null);
      hydrateEditorFromPrescription(res.prescription);
      setSuccessMsg(
        "OpenCV preprocessing and Tesseract OCR completed. Review every field carefully below before confirming."
      );
      await loadInitialData();
    } catch (err) {
      setError(err.message || "Failed to analyze prescription.");
    } finally {
      setAnalyzing(false);
    }
  }

  async function startCamera() {
    setCameraError("");
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCameraError("Live webcam capture is not supported in this browser. Use file upload instead.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      streamRef.current = stream;
      setCameraOpen(true);
      setTimeout(() => {
        if (videoRef.current) videoRef.current.srcObject = stream;
      }, 100);
    } catch {
      setCameraError("Camera permission denied or no camera detected. You can upload an image or PDF instead.");
    }
  }

  function stopCamera() {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraOpen(false);
  }

  function captureSnapshot() {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (blob) {
        const file = new File([blob], `camera_rx_${Date.now()}.png`, { type: "image/png" });
        setSelectedFile(file);
        stopCamera();
      }
    }, "image/png");
  }

  function updateItemField(index, field, value) {
    setEditableItems((prev) =>
      prev.map((row, i) => {
        if (i !== index) return row;
        const updated = { ...row, [field]: value };
        if (field === "matched_medicine_id") {
          const med = allMedicines.find((m) => String(m.medicine_id) === String(value));
          updated.matched_medicine_info = med || null;
          if (med && !updated.confirmed_name) updated.confirmed_name = med.brand_name;
        }
        return updated;
      })
    );
  }

  function handleAddRow() {
    setEditableItems((prev) => [...prev, createEmptyItem()]);
  }

  function handleRemoveRow(index) {
    setEditableItems((prev) => prev.filter((_, i) => i !== index));
  }

  async function handleConfirmSave(e) {
    e.preventDefault();
    if (!activeRx) return;
    if (!acknowledged) {
      setError("Please tick the review acknowledgement checkbox before saving.");
      return;
    }
    const cleanItems = editableItems
      .filter((r) => (r.confirmed_name || "").trim() !== "")
      .map((r) => ({
        matched_medicine_id: r.matched_medicine_id ? Number(r.matched_medicine_id) : null,
        extracted_name: r.extracted_name || r.confirmed_name,
        confirmed_name: r.confirmed_name.trim(),
        strength: r.strength.trim() || null,
        frequency: r.frequency.trim() || null,
        duration: r.duration.trim() || null,
        dosage_text:
          r.dosage_text.trim() ||
          [r.frequency.trim(), r.duration.trim()].filter(Boolean).join(" | ") ||
          null,
        is_uncertain: Boolean(r.is_uncertain),
        confidence_note: r.confidence_note || "Reviewed & confirmed by user",
      }));

    if (cleanItems.length === 0) {
      setError("Add at least one medicine name before confirming.");
      return;
    }

    setSaving(true);
    setError("");
    setSuccessMsg("");
    try {
      const res = await api.confirmPrescription(activeRx.prescription_id, {
        user_acknowledged_disclaimer: true,
        items: cleanItems,
      });
      hydrateEditorFromPrescription(res.prescription);
      setSuccessMsg("Structured prescription draft confirmed and saved to MySQL!");
      await loadInitialData();
    } catch (err) {
      setError(err.message || "Failed to save confirmed prescription.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDeletePrescription(prescriptionId) {
    try {
      await api.deletePrescription(prescriptionId);
      if (activeRx?.prescription_id === prescriptionId) {
        setActiveRx(null);
        setEditableItems([]);
        setOcrSummary(null);
      }
      await loadInitialData();
    } catch (err) {
      setError(err.message || "Could not delete prescription.");
    }
  }

  const currentStepIndex = !activeRx ? 0 : activeRx.processing_status === "confirmed" ? 5 : 4;

  return (
    <div className="container py-4">
      <div className="mb-3">
        <span className="badge bg-info text-dark mb-1">Module C • OpenCV + Tesseract OCR</span>
        <h2 className="fw-bold mb-1">Prescription Analyzer</h2>
        <p className="text-muted small mb-0">
          Upload a prescription image or PDF (or capture via camera) to extract readable text,
          match possible medicines, flag uncertain fields, and confirm a structured draft.
        </p>
      </div>

      <div className="alert alert-warning border-warning small shadow-sm mb-4">
        <strong>Cautious OCR Extraction Only:</strong> Automated OCR can misread handwriting,
        abbreviations, or low-quality scans. MediSwitch <strong>never</strong> infers missing
        dosage details or approves prescriptions. Always confirm your prescription with the
        prescribing doctor or a licensed pharmacist.
      </div>

      <div className="card shadow-sm border-0 rounded-4 mb-4">
        <div className="card-body py-3">
          <div className="d-flex flex-wrap gap-2 justify-content-between">
            {WORKFLOW_STEPS.map((label, idx) => (
              <span
                key={label}
                className={`badge rounded-pill px-3 py-2 ${
                  idx < currentStepIndex ? "bg-success" : idx === currentStepIndex ? "bg-primary" : "bg-light text-secondary border"
                }`}
              >
                {label}
              </span>
            ))}
          </div>
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}
      {successMsg && <div className="alert alert-success">{successMsg}</div>}

      <div className="row g-4">
        <div className="col-lg-4 d-flex flex-column gap-4">
          <div className="card shadow-sm border-0 rounded-4">
            <div className="card-header bg-white fw-bold">Upload or Capture Prescription</div>
            <div className="card-body">
              <form onSubmit={handleAnalyzeSubmit}>
                <div className="mb-3">
                  <label htmlFor="rxFileInput" className="form-label small fw-semibold">
                    Choose Image (PNG, JPG, WEBP) or PDF (max 10 MB)
                  </label>
                  <input
                    id="rxFileInput"
                    type="file"
                    accept=".png,.jpg,.jpeg,.webp,.pdf,image/*,application/pdf"
                    capture="environment"
                    className="form-control form-control-sm"
                    onChange={(e) => {
                      setSelectedFile(e.target.files?.[0] || null);
                      setError("");
                    }}
                  />
                  {selectedFile && (
                    <div className="small text-success mt-1 fw-semibold">
                      Selected: {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
                    </div>
                  )}
                </div>

                <div className="d-grid gap-2">
                  <button type="submit" className="btn btn-primary fw-semibold" disabled={analyzing}>
                    {analyzing ? "Running OpenCV + Tesseract OCR..." : "Analyze Prescription"}
                  </button>
                  <button type="button" className="btn btn-outline-secondary btn-sm" onClick={cameraOpen ? stopCamera : startCamera}>
                    {cameraOpen ? "Close Webcam" : "Capture Using Device Camera"}
                  </button>
                </div>
              </form>

              {cameraError && <div className="alert alert-warning py-2 small mt-3 mb-0">{cameraError}</div>}

              {cameraOpen && (
                <div className="mt-3 text-center">
                  <video ref={videoRef} autoPlay playsInline className="w-100 rounded-3 border mb-2" style={{ maxHeight: "220px", objectFit: "cover" }} />
                  <button type="button" className="btn btn-success btn-sm w-100 fw-semibold" onClick={captureSnapshot}>
                    Capture Prescription Photo
                  </button>
                </div>
              )}

              <div className="bg-light rounded-3 p-2 mt-3 small text-muted">
                <strong>5 Ready Test Prescriptions:</strong>
                <div className="mt-1">Upload any sample from <code>backend/sample_prescriptions/</code>:</div>
                <ul className="mb-0 ps-3 mt-1">
                  <li><code>sample_rx_fever_infection.png</code> (clean printed)</li>
                  <li><code>sample_rx_allergy_pain.png</code> (clean printed)</li>
                  <li><code>sample_rx_tilted_diabetes.png</code> (tilted + noisy)</li>
                  <li><code>sample_rx_blurry_uncertain.png</code> (low-confidence test)</li>
                  <li><code>sample_rx_digital.pdf</code> (PDF upload test)</li>
                </ul>
              </div>
            </div>
          </div>

          <div className="card shadow-sm border-0 rounded-4">
            <div className="card-header bg-white fw-bold d-flex justify-content-between">
              <span>My Saved Prescriptions</span>
              <span className="badge bg-secondary">{history.length}</span>
            </div>
            <div className="list-group list-group-flush">
              {history.length === 0 ? (
                <div className="p-3 small text-muted text-center">No prescriptions uploaded yet.</div>
              ) : (
                history.map((rx) => (
                  <div
                    key={rx.prescription_id}
                    className={`list-group-item d-flex justify-content-between align-items-center gap-2 ${
                      activeRx?.prescription_id === rx.prescription_id ? "bg-primary-subtle" : ""
                    }`}
                  >
                    <button
                      type="button"
                      className="btn btn-link text-start text-decoration-none p-0 flex-grow-1"
                      onClick={() => {
                        setOcrSummary(null);
                        hydrateEditorFromPrescription(rx);
                      }}
                    >
                      <div className="fw-semibold small text-dark text-truncate">
                        #{rx.prescription_id} • {rx.original_filename || "Prescription"}
                      </div>
                      <div className="small text-muted">
                        <span className={`badge me-1 ${rx.processing_status === "confirmed" ? "bg-success" : "bg-warning text-dark"}`}>
                          {rx.processing_status}
                        </span>
                        {rx.items?.length || 0} item(s)
                      </div>
                    </button>
                    <button type="button" className="btn btn-outline-danger btn-sm py-0 px-2" onClick={() => handleDeletePrescription(rx.prescription_id)}>
                      Delete
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        <div className="col-lg-8">
          {!activeRx ? (
            <div className="card shadow-sm border-0 rounded-4 p-5 text-center text-muted">
              <h5 className="fw-bold text-dark">Upload a Prescription to Begin</h5>
              <p className="small mb-0">
                MediSwitch will preprocess the image with OpenCV, extract readable text with
                Tesseract OCR, match against our medicine database, and highlight uncertain
                fields for your manual review.
              </p>
            </div>
          ) : (
            <div className="d-flex flex-column gap-4">
              <div className="card shadow-sm border-0 rounded-4">
                <div className="card-header bg-white d-flex flex-wrap justify-content-between align-items-center gap-2">
                  <span className="fw-bold">Prescription #{activeRx.prescription_id} — {activeRx.original_filename}</span>
                  <span className={`badge ${activeRx.processing_status === "confirmed" ? "bg-success" : "bg-warning text-dark"}`}>
                    Status: {activeRx.processing_status}
                  </span>
                </div>
                <div className="card-body">
                  {ocrSummary && (
                    <div className="row g-2 mb-3 small">
                      <div className="col-sm-4">
                        <div className="p-2 rounded-3 bg-light border">
                          <div className="text-muted">Avg OCR Confidence</div>
                          <strong className="fs-6">{ocrSummary.average_confidence}%</strong>
                        </div>
                      </div>
                      <div className="col-sm-4">
                        <div className="p-2 rounded-3 bg-light border">
                          <div className="text-muted">Items Needing Review</div>
                          <strong className="fs-6 text-warning">{ocrSummary.uncertain_item_count}</strong>
                        </div>
                      </div>
                      <div className="col-sm-4">
                        <div className="p-2 rounded-3 bg-light border">
                          <div className="text-muted">Skew Angle Check</div>
                          <strong className="fs-6">{ocrSummary.preprocessing?.skew_angle_deg ?? 0}°</strong>
                        </div>
                      </div>
                      {ocrSummary.preprocessing?.steps_applied && (
                        <div className="col-12 mt-2">
                          <div className="text-muted fw-semibold mb-1">OpenCV Preprocessing Pipeline Applied:</div>
                          <div className="d-flex flex-wrap gap-1">
                            {ocrSummary.preprocessing.steps_applied.map((st) => (
                              <span key={st} className="badge bg-info-subtle text-dark border">{st}</span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="row g-3 mb-3">
                    <div className="col-md-6">
                      <div className="small fw-semibold text-muted mb-1">Original Uploaded File</div>
                      {activeRx.original_filename?.toLowerCase().endsWith(".pdf") ? (
                        <div className="border rounded-3 p-4 bg-light text-center small">
                          <div className="fw-bold mb-1">PDF Document Uploaded</div>
                          <a href={activeRx.file_url} target="_blank" rel="noreferrer" className="btn btn-outline-primary btn-sm">
                            Open Original PDF
                          </a>
                        </div>
                      ) : (
                        <img src={activeRx.file_url} alt="Original uploaded prescription" className="img-fluid rounded-3 border" style={{ maxHeight: "240px", width: "100%", objectFit: "contain" }} />
                      )}
                    </div>
                    <div className="col-md-6">
                      <div className="small fw-semibold text-muted mb-1">OpenCV Preprocessed Output (Sent to Tesseract OCR)</div>
                      {activeRx.preprocessed_url ? (
                        <img src={activeRx.preprocessed_url} alt="OpenCV preprocessed prescription" className="img-fluid rounded-3 border" style={{ maxHeight: "240px", width: "100%", objectFit: "contain" }} />
                      ) : (
                        <div className="border rounded-3 p-4 bg-light text-muted small text-center">Preprocessed preview unavailable.</div>
                      )}
                    </div>
                  </div>

                  <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setShowRawOcr((prev) => !prev)}>
                    {showRawOcr ? "Hide Raw Tesseract OCR Text" : "Inspect Raw Tesseract OCR Text"}
                  </button>
                  {showRawOcr && (
                    <pre className="bg-dark text-light p-3 rounded-3 small mt-2 mb-0" style={{ whiteSpace: "pre-wrap", maxHeight: "220px", overflowY: "auto" }}>
                      {activeRx.raw_ocr_text || "(No text extracted)"}
                    </pre>
                  )}
                </div>
              </div>

              <div className="card shadow-sm border-0 rounded-4">
                <div className="card-header bg-white d-flex justify-content-between align-items-center">
                  <span className="fw-bold">Step 5: Review, Edit &amp; Confirm Extracted Medicines</span>
                  <button type="button" className="btn btn-outline-primary btn-sm" onClick={handleAddRow}>+ Add Medicine Row</button>
                </div>
                <div className="card-body">
                  <form onSubmit={handleConfirmSave}>
                    <div className="d-flex flex-column gap-3 mb-3">
                      {editableItems.map((row, idx) => (
                        <div key={row.localKey} className={`border rounded-3 p-3 ${row.is_uncertain ? "border-warning bg-warning-subtle" : "bg-light"}`}>
                          <div className="d-flex justify-content-between align-items-center mb-2 gap-2">
                            <div className="d-flex align-items-center gap-2 flex-wrap">
                              <span className="badge bg-dark">Item #{idx + 1}</span>
                              {row.is_uncertain ? (
                                <span className="badge bg-warning text-dark">Uncertain / Manual Review Required</span>
                              ) : (
                                <span className="badge bg-success">Reviewed</span>
                              )}
                            </div>
                            <button type="button" className="btn btn-outline-danger btn-sm py-0" onClick={() => handleRemoveRow(idx)}>
                              Remove
                            </button>
                          </div>

                          {row.confidence_note && (
                            <div className="small text-secondary mb-2"><strong>OCR Note:</strong> {row.confidence_note}</div>
                          )}

                          <div className="row g-2">
                            <div className="col-md-5">
                              <label className="form-label small fw-semibold mb-1">Confirmed Medicine Name *</label>
                              <input type="text" className="form-control form-control-sm" value={row.confirmed_name} onChange={(e) => updateItemField(idx, "confirmed_name", e.target.value)} required />
                            </div>
                            <div className="col-md-3">
                              <label className="form-label small fw-semibold mb-1">Strength (if present)</label>
                              <input type="text" className="form-control form-control-sm" placeholder="e.g. 650 mg" value={row.strength} onChange={(e) => updateItemField(idx, "strength", e.target.value)} />
                            </div>
                            <div className="col-md-4">
                              <label className="form-label small fw-semibold mb-1">Link Database Medicine</label>
                              <select className="form-select form-select-sm" value={row.matched_medicine_id || ""} onChange={(e) => updateItemField(idx, "matched_medicine_id", e.target.value)}>
                                <option value="">— No DB link / Unmatched —</option>
                                {allMedicines.map((m) => (
                                  <option key={m.medicine_id} value={m.medicine_id}>{m.brand_name} ({m.generic_name})</option>
                                ))}
                              </select>
                            </div>
                            <div className="col-md-4">
                              <label className="form-label small fw-semibold mb-1">Frequency (e.g. 1-0-1, BD)</label>
                              <input type="text" className="form-control form-control-sm" value={row.frequency} onChange={(e) => updateItemField(idx, "frequency", e.target.value)} />
                            </div>
                            <div className="col-md-3">
                              <label className="form-label small fw-semibold mb-1">Duration (e.g. 5 days)</label>
                              <input type="text" className="form-control form-control-sm" value={row.duration} onChange={(e) => updateItemField(idx, "duration", e.target.value)} />
                            </div>
                            <div className="col-md-5">
                              <label className="form-label small fw-semibold mb-1">Dosage Instructions</label>
                              <input type="text" className="form-control form-control-sm" placeholder="e.g. After food" value={row.dosage_text} onChange={(e) => updateItemField(idx, "dosage_text", e.target.value)} />
                            </div>
                          </div>

                          <div className="form-check mt-2">
                            <input
                              className="form-check-input"
                              type="checkbox"
                              id={`uncertain_${row.localKey}`}
                              checked={!row.is_uncertain}
                              onChange={(e) => updateItemField(idx, "is_uncertain", !e.target.checked)}
                            />
                            <label className="form-check-label small" htmlFor={`uncertain_${row.localKey}`}>
                              I have checked this row against the original prescription
                            </label>
                          </div>

                          {row.matched_medicine_info && (
                            <div className="mt-2 p-2 bg-white rounded-2 border small">
                              <div className="d-flex justify-content-between align-items-center flex-wrap gap-1">
                                <strong>
                                  General Reference: {row.matched_medicine_info.brand_name} ({row.matched_medicine_info.generic_name})
                                </strong>
                                <span className={`badge ${row.matched_medicine_info.requires_prescription ? "bg-warning text-dark" : "bg-success-subtle text-success"}`}>
                                  {row.matched_medicine_info.requires_prescription ? "Prescription Required (Rx)" : "Standard / OTC"}
                                </span>
                              </div>
                              {row.matched_medicine_info.common_uses && (
                                <div className="text-muted mt-1"><strong>Commonly Listed Uses:</strong> {row.matched_medicine_info.common_uses}</div>
                              )}
                              {row.matched_medicine_info.info_source && (
                                <div className="text-secondary mt-1"><strong>Source:</strong> {row.matched_medicine_info.info_source}</div>
                              )}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>

                    <div className="form-check mb-3">
                      <input id="rxConfirmAck" type="checkbox" className="form-check-input" checked={acknowledged} onChange={(e) => setAcknowledged(e.target.checked)} required />
                      <label htmlFor="rxConfirmAck" className="form-check-label small fw-semibold">
                        I have reviewed every extracted field and understand MediSwitch is an
                        informational draft only—I will confirm medicines and doses with a doctor
                        or licensed pharmacist.
                      </label>
                    </div>

                    <div className="d-flex flex-wrap gap-2">
                      <button type="submit" className="btn btn-success fw-semibold" disabled={saving}>
                        {saving ? "Saving Confirmed Summary..." : "Confirm & Save Structured Prescription Summary"}
                      </button>
                      {activeRx.processing_status === "confirmed" && (
                        <button type="button" className="btn btn-outline-dark" onClick={() => window.print()}>
                          Print Readable Report
                        </button>
                      )}
                    </div>
                  </form>
                </div>
              </div>

              {activeRx.processing_status === "confirmed" && (
                <div className="card shadow-sm border-success rounded-4">
                  <div className="card-header bg-success text-white fw-bold d-flex justify-content-between align-items-center">
                    <span>Step 6: Confirmed Structured Prescription Summary</span>
                    <Link to="/medicines" className="btn btn-light btn-sm text-success fw-semibold">
                      Compare Substitutes in Module A
                    </Link>
                  </div>
                  <div className="table-responsive">
                    <table className="table table-sm align-middle mb-0 small">
                      <thead className="table-light">
                        <tr>
                          <th>Medicine</th>
                          <th>Strength</th>
                          <th>Frequency</th>
                          <th>Duration</th>
                          <th>Instructions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {activeRx.items.map((item) => (
                          <tr key={item.item_id}>
                            <td className="fw-bold">{item.confirmed_name}</td>
                            <td>{item.strength || "—"}</td>
                            <td>{item.frequency || "—"}</td>
                            <td>{item.duration || "—"}</td>
                            <td>{item.dosage_text || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
