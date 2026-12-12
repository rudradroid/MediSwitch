import React from "react";

const VISUALS = {
  burns: {
    bg: "#fff3cd",
    accent: "#d97706",
    label: "Cool Under Running Water (20 min)",
    svg: (
      <>
        <path d="M40 24 C40 24 22 44 22 58 A18 18 0 0 0 58 58 C58 44 40 24 40 24 Z" fill="#0d6efd" opacity="0.85" />
        <path d="M68 20 C68 20 58 34 58 44 A10 10 0 0 0 78 44 C78 34 68 20 68 20 Z" fill="#dc3545" opacity="0.85" />
        <rect x="20" y="76" width="60" height="8" rx="4" fill="#d97706" />
      </>
    ),
  },
  bleeding: {
    bg: "#fde8e8",
    accent: "#dc3545",
    label: "Firm Direct Pressure",
    svg: (
      <>
        <path d="M50 18 C50 18 28 46 28 62 A22 22 0 0 0 72 62 C72 46 50 18 50 18 Z" fill="#dc3545" />
        <rect x="44" y="48" width="12" height="26" rx="3" fill="#ffffff" />
        <rect x="37" y="55" width="26" height="12" rx="3" fill="#ffffff" />
      </>
    ),
  },
  choking: {
    bg: "#e0f2fe",
    accent: "#0284c7",
    label: "5 Back Blows • 5 Thrusts",
    svg: (
      <>
        <circle cx="50" cy="30" r="14" fill="#0284c7" />
        <path d="M32 78 C32 58 68 58 68 78 Z" fill="#0284c7" />
        <path d="M22 44 L36 44 M29 37 L36 44 L29 51" stroke="#dc3545" strokeWidth="4" fill="none" strokeLinecap="round" />
      </>
    ),
  },
  cardiac_arrest: {
    bg: "#fee2e2",
    accent: "#b91c1c",
    label: "Push Hard & Fast (100–120/min)",
    svg: (
      <>
        <path d="M50 78 C50 78 20 58 20 38 A15 15 0 0 1 50 32 A15 15 0 0 1 80 38 C80 58 50 78 50 78 Z" fill="#dc3545" />
        <polyline points="26,48 40,48 45,35 53,60 59,44 65,48 75,48" fill="none" stroke="#ffffff" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  stroke: {
    bg: "#ede9fe",
    accent: "#6d28d9",
    label: "F.A.S.T. — Act Immediately",
    svg: (
      <>
        <circle cx="50" cy="50" r="30" fill="#6d28d9" opacity="0.15" stroke="#6d28d9" strokeWidth="4" />
        <line x1="50" y1="50" x2="50" y2="30" stroke="#6d28d9" strokeWidth="5" strokeLinecap="round" />
        <line x1="50" y1="50" x2="66" y2="56" stroke="#dc3545" strokeWidth="4" strokeLinecap="round" />
        <circle cx="50" cy="50" r="4" fill="#6d28d9" />
      </>
    ),
  },
  seizures: {
    bg: "#fef3c7",
    accent: "#b45309",
    label: "Protect Head • Recovery Side",
    svg: (
      <>
        <circle cx="50" cy="50" r="28" fill="#f59e0b" opacity="0.2" stroke="#b45309" strokeWidth="4" />
        <polygon points="54,24 36,52 50,52 46,76 66,46 52,46" fill="#b45309" />
      </>
    ),
  },
  poisoning: {
    bg: "#ecfdf5",
    accent: "#047857",
    label: "Call 112 • Keep Label",
    svg: (
      <>
        <polygon points="50,18 82,76 18,76" fill="#fbbf24" stroke="#b45309" strokeWidth="4" strokeLinejoin="round" />
        <rect x="47" y="38" width="6" height="20" rx="3" fill="#1f2937" />
        <circle cx="50" cy="66" r="4" fill="#1f2937" />
      </>
    ),
  },
  injuries: {
    bg: "#e0e7ff",
    accent: "#1d4ed8",
    label: "Immobilize • Do Not Force",
    svg: (
      <>
        <rect x="20" y="38" width="60" height="24" rx="12" fill="#1d4ed8" opacity="0.2" stroke="#1d4ed8" strokeWidth="4" />
        <rect x="45" y="42" width="10" height="16" rx="2" fill="#dc3545" />
        <rect x="42" y="45" width="16" height="10" rx="2" fill="#dc3545" />
      </>
    ),
  },
};

export default function FirstAidIllustration({ category, compact = false }) {
  const visual = VISUALS[category] || VISUALS.injuries;
  const size = compact ? 52 : 92;

  return (
    <div className="d-inline-flex flex-column align-items-center justify-content-center rounded-3 p-2" style={{ backgroundColor: visual.bg }}>
      <svg width={size} height={size} viewBox="0 0 100 100" role="img" aria-label={visual.label}>
        {visual.svg}
      </svg>
      {!compact && (
        <span className="small fw-semibold text-center mt-1" style={{ color: visual.accent, maxWidth: "150px" }}>
          {visual.label}
        </span>
      )}
    </div>
  );
}
