import React from "react";

export default function DisclaimerBanner() {
  return (
    <div className="ms-disclaimer-bar py-2" role="region" aria-label="Safety Disclaimer">
      <div className="container d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-2">
        <div>
          <strong>Informational &amp; Coordination Prototype:</strong> MediSwitch does{" "}
          <strong>not</strong> diagnose diseases, prescribe medicines, guarantee equivalence,
          independently approve prescriptions, or operate live unlicensed dispensing. Always
          consult a qualified doctor or licensed pharmacist.
        </div>
        <div className="text-nowrap fw-bold text-danger">India Emergency: Dial 112</div>
      </div>
    </div>
  );
}
