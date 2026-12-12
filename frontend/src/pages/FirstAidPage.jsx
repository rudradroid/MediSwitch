import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import FirstAidIllustration from "../components/FirstAidIllustration";

const OFFLINE_STORAGE_KEY = "mediswitch_offline_first_aid_v1";

function loadOfflineStore() {
  try {
    const raw = localStorage.getItem(OFFLINE_STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function saveOfflineStore(store) {
  try {
    localStorage.setItem(OFFLINE_STORAGE_KEY, JSON.stringify(store));
  } catch {
    // Ignore storage quota errors
  }
}

export default function FirstAidPage() {
  const [language, setLanguage] = useState("en");
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  const [guides, setGuides] = useState([]);
  const [selectedGuide, setSelectedGuide] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [offlineFallbackMode, setOfflineFallbackMode] = useState(false);

  const [offlineMap, setOfflineMap] = useState(() => loadOfflineStore());
  const [cacheNotice, setCacheNotice] = useState("");

  const speechSupported = typeof window !== "undefined" && "speechSynthesis" in window;
  const [speechStatus, setSpeechStatus] = useState("idle");

  function stopVoice() {
    if (speechSupported) window.speechSynthesis.cancel();
    setSpeechStatus("idle");
  }

  useEffect(() => () => stopVoice(), []);

  async function loadCategoriesAndGuides(lang = language, cat = selectedCategory, q = searchQuery) {
    setLoading(true);
    setError("");
    setOfflineFallbackMode(false);
    stopVoice();

    try {
      const [catRes, guideRes] = await Promise.all([
        api.getFirstAidCategories(),
        api.getFirstAidGuides({ language: lang, category: cat, q }),
      ]);

      setCategories(catRes.categories || []);
      const fetchedGuides = guideRes.results || [];
      setGuides(fetchedGuides);

      if (fetchedGuides.length > 0) {
        const currentMatch =
          selectedGuide &&
          fetchedGuides.find((g) => g.category === selectedGuide.category && g.language === lang);
        setSelectedGuide(currentMatch || fetchedGuides[0]);
      } else {
        setSelectedGuide(null);
      }
    } catch {
      const cachedAll = Object.values(loadOfflineStore());
      const filtered = cachedAll.filter((g) => {
        const langOk = !lang || g.language === lang;
        const catOk = !cat || g.category === cat;
        const qLower = (q || "").toLowerCase();
        const qOk =
          !qLower ||
          g.title.toLowerCase().includes(qLower) ||
          g.warning.toLowerCase().includes(qLower) ||
          g.category.toLowerCase().includes(qLower);
        return langOk && catOk && qOk;
      });

      if (filtered.length > 0) {
        setOfflineFallbackMode(true);
        setGuides(filtered);
        setSelectedGuide(filtered[0]);
      } else {
        setError(
          "Could not reach the Django server, and no matching guides are saved offline yet. Connect once and click 'Save All Offline' to enable offline access."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCategoriesAndGuides(language, selectedCategory, searchQuery);
  }, [language, selectedCategory]);

  function handleSearchSubmit(e) {
    e.preventDefault();
    loadCategoriesAndGuides(language, selectedCategory, searchQuery);
  }

  function handleSaveGuideOffline(guide) {
    if (!guide) return;
    const updated = { ...offlineMap, [guide.guide_id]: guide };
    setOfflineMap(updated);
    saveOfflineStore(updated);
    setCacheNotice(
      language === "hi"
        ? `"${guide.title}" ऑफलाइन उपयोग के लिए सेव हो गया है।`
        : `Saved "${guide.title}" for offline access.`
    );
  }

  async function handleCacheAllOffline() {
    try {
      const allRes = await api.getFirstAidGuides({});
      const updated = { ...offlineMap };
      for (const g of allRes.results || []) updated[g.guide_id] = g;
      setOfflineMap(updated);
      saveOfflineStore(updated);
      setCacheNotice(
        language === "hi"
          ? `सभी ${allRes.count} प्राथमिक उपचार गाइड (English + हिंदी) ऑफलाइन सेव कर दिए गए हैं।`
          : `Cached all ${allRes.count} bilingual (English + Hindi) guides for offline PWA access.`
      );
    } catch {
      setCacheNotice("Unable to fetch all guides right now. Ensure the backend is running.");
    }
  }

  function handleSpeakGuide() {
    if (!speechSupported || !selectedGuide) return;
    if (speechStatus === "paused") {
      window.speechSynthesis.resume();
      setSpeechStatus("speaking");
      return;
    }

    window.speechSynthesis.cancel();
    const isHindi = selectedGuide.language === "hi";
    const parts = [
      selectedGuide.title,
      isHindi ? `चेतावनी: ${selectedGuide.warning}` : `Warning signs: ${selectedGuide.warning}`,
      isHindi ? `आपातकालीन सहायता: ${selectedGuide.emergency_help_note}` : `When to call 112: ${selectedGuide.emergency_help_note}`,
      ...selectedGuide.steps.map((s) =>
        isHindi
          ? `चरण ${s.sequence_no}: ${s.instruction}. क्या न करें: ${s.avoid_note || ""}`
          : `Step ${s.sequence_no}: ${s.instruction}. Avoid: ${s.avoid_note || ""}`
      ),
    ];

    const utterance = new SpeechSynthesisUtterance(parts.join(". "));
    utterance.lang = isHindi ? "hi-IN" : "en-IN";
    utterance.rate = 0.95;

    const voices = window.speechSynthesis.getVoices();
    const preferredVoice = voices.find((v) => v.lang.toLowerCase().startsWith(isHindi ? "hi" : "en-in"));
    if (preferredVoice) utterance.voice = preferredVoice;

    utterance.onend = () => setSpeechStatus("idle");
    utterance.onerror = () => setSpeechStatus("idle");

    window.speechSynthesis.speak(utterance);
    setSpeechStatus("speaking");
  }

  function handlePauseVoice() {
    if (!speechSupported) return;
    window.speechSynthesis.pause();
    setSpeechStatus("paused");
  }

  const savedOfflineCount = Object.keys(offlineMap).length;
  const isSelectedSavedOffline = Boolean(selectedGuide && offlineMap[selectedGuide.guide_id]);

  return (
    <div className="container py-4">
      <div className="alert alert-danger border-danger shadow-sm rounded-4 d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-3 mb-4">
        <div>
          <span className="badge bg-danger mb-1">Module B • Emergency First-Aid Library</span>
          <h3 className="fw-bold mb-1">
            {language === "hi"
              ? "जीवन के लिए खतरनाक आपातकाल? तुरंत 112 पर कॉल करें"
              : "Life-Threatening Emergency? Dial India's National Emergency Number 112"}
          </h3>
          <div className="small">
            {language === "hi"
              ? "प्राथमिक उपचार जानकारी आपातकालीन सहायता के लिए है — यह डॉक्टर या एंबुलेंस का विकल्प नहीं है।"
              : "First-aid guides assist with immediate steps and never replace emergency medical services or certified training."}
          </div>
        </div>
        <a href="tel:112" className="btn btn-danger btn-lg fw-bold text-nowrap px-4 shadow-sm">
          Call 112 Now
        </a>
      </div>

      <div className="card shadow-sm border-0 rounded-4 mb-4">
        <div className="card-body">
          <div className="row g-3 align-items-center">
            <div className="col-md-5">
              <form onSubmit={handleSearchSubmit} className="input-group">
                <input
                  type="text"
                  className="form-control"
                  placeholder={
                    language === "hi"
                      ? "खोजें (जैसे: जलना, CPR, चोकिंग, 112)..."
                      : "Search topics (e.g. burns, CPR, choking, FAST, bleeding)..."
                  }
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
                <button className="btn btn-primary" type="submit">
                  {language === "hi" ? "खोजें" : "Search"}
                </button>
              </form>
            </div>

            <div className="col-md-3 d-flex align-items-center gap-2">
              <span className="small fw-semibold text-muted">Language:</span>
              <div className="btn-group" role="group">
                <button
                  type="button"
                  className={`btn btn-sm ${language === "en" ? "btn-primary fw-bold" : "btn-outline-primary"}`}
                  onClick={() => setLanguage("en")}
                >
                  English
                </button>
                <button
                  type="button"
                  className={`btn btn-sm ${language === "hi" ? "btn-primary fw-bold" : "btn-outline-primary"}`}
                  onClick={() => setLanguage("hi")}
                >
                  हिंदी
                </button>
              </div>
            </div>

            <div className="col-md-4 d-flex flex-wrap justify-content-md-end align-items-center gap-2">
              <span className="badge bg-success-subtle text-success border">
                Offline Cached: {savedOfflineCount}
              </span>
              <button type="button" className="btn btn-outline-success btn-sm fw-semibold" onClick={handleCacheAllOffline}>
                Save All 16 Guides Offline (PWA)
              </button>
            </div>
          </div>

          {cacheNotice && <div className="alert alert-success py-2 small mt-3 mb-0">{cacheNotice}</div>}
          {offlineFallbackMode && (
            <div className="alert alert-info py-2 small mt-3 mb-0">
              <strong>Offline PWA Mode Active:</strong> Showing guides saved locally on your device.
            </div>
          )}
        </div>
      </div>

      <div className="mb-4">
        <div className="d-flex justify-content-between align-items-center mb-2">
          <h6 className="fw-bold text-secondary mb-0">
            {language === "hi" ? "8 आपातकालीन श्रेणियाँ (Category Filter)" : "8 Emergency Categories (Synopsis Sec. 5.2)"}
          </h6>
          {selectedCategory && (
            <button type="button" className="btn btn-link btn-sm p-0" onClick={() => setSelectedCategory("")}>
              {language === "hi" ? "सभी श्रेणियाँ दिखाएं" : "Show All Categories"}
            </button>
          )}
        </div>

        <div className="row g-2">
          {categories.map((cat) => {
            const active = selectedCategory === cat.key;
            return (
              <div className="col-6 col-md-3" key={cat.key}>
                <button
                  type="button"
                  onClick={() => setSelectedCategory(active ? "" : cat.key)}
                  className={`btn w-100 text-start p-2 rounded-3 border d-flex align-items-center gap-2 ${
                    active ? "btn-primary text-white shadow-sm" : "btn-white bg-white text-dark"
                  }`}
                >
                  <FirstAidIllustration category={cat.key} compact />
                  <div className="small fw-semibold lh-sm">{language === "hi" ? cat.label_hi : cat.label_en}</div>
                </button>
              </div>
            );
          })}
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <div className="row g-4">
        <div className="col-lg-4">
          <div className="card shadow-sm border-0 rounded-4">
            <div className="card-header bg-white fw-bold d-flex justify-content-between">
              <span>{language === "hi" ? "उपलब्ध गाइड" : "Approved First-Aid Guides"}</span>
              <span className="badge bg-secondary">{guides.length}</span>
            </div>
            <div className="list-group list-group-flush">
              {loading ? (
                <div className="p-4 text-center text-muted small">Loading guides...</div>
              ) : guides.length === 0 ? (
                <div className="p-4 text-center text-muted small">No guides matched your search.</div>
              ) : (
                guides.map((g) => {
                  const isActive = selectedGuide?.guide_id === g.guide_id;
                  const isOffline = Boolean(offlineMap[g.guide_id]);
                  return (
                    <button
                      key={g.guide_id}
                      type="button"
                      onClick={() => {
                        stopVoice();
                        setSelectedGuide(g);
                      }}
                      className={`list-group-item list-group-item-action text-start ${isActive ? "active" : ""}`}
                    >
                      <div className="d-flex justify-content-between align-items-start gap-2">
                        <span className="fw-semibold small">{g.title}</span>
                        {isOffline && (
                          <span className={`badge ${isActive ? "bg-light text-primary" : "bg-success-subtle text-success"}`}>
                            Offline
                          </span>
                        )}
                      </div>
                      <div className={`small mt-1 ${isActive ? "text-white-50" : "text-muted"}`}>
                        v{g.version} • Reviewed {g.review_date}
                      </div>
                    </button>
                  );
                })
              )}
            </div>
          </div>
        </div>

        <div className="col-lg-8">
          {!selectedGuide ? (
            <div className="card shadow-sm border-0 rounded-4 p-5 text-center text-muted">
              Select a first-aid category or guide to read structured emergency instructions.
            </div>
          ) : (
            <div className="card shadow-sm border-0 rounded-4">
              <div className="card-body p-4">
                <div className="d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-3 pb-3 border-bottom mb-3">
                  <div className="d-flex align-items-center gap-3">
                    <FirstAidIllustration category={selectedGuide.illustration_key || selectedGuide.category} />
                    <div>
                      <div className="d-flex flex-wrap gap-2 mb-1">
                        <span className="badge bg-danger text-uppercase">{selectedGuide.category.replace("_", " ")}</span>
                        <span className="badge bg-light text-dark border">
                          {selectedGuide.language === "hi" ? "हिंदी (Hindi)" : "English"}
                        </span>
                        <span className="badge bg-success-subtle text-success border">
                          Reviewed: {selectedGuide.review_date} • v{selectedGuide.version}
                        </span>
                      </div>
                      <h3 className="fw-bold mb-0">{selectedGuide.title}</h3>
                    </div>
                  </div>
                </div>

                <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 bg-light rounded-3 p-2 mb-3">
                  <div className="d-flex flex-wrap align-items-center gap-2">
                    {speechSupported ? (
                      <>
                        {speechStatus !== "speaking" ? (
                          <button type="button" className="btn btn-primary btn-sm fw-semibold" onClick={handleSpeakGuide}>
                            {speechStatus === "paused"
                              ? language === "hi" ? "आवाज़ जारी रखें" : "Resume Voice Reading"
                              : language === "hi" ? "गाइड सुनें (Voice)" : "Read Aloud (Voice)"}
                          </button>
                        ) : (
                          <button type="button" className="btn btn-warning btn-sm fw-semibold" onClick={handlePauseVoice}>
                            {language === "hi" ? "रोकें (Pause)" : "Pause Voice"}
                          </button>
                        )}
                        {speechStatus !== "idle" && (
                          <button type="button" className="btn btn-outline-secondary btn-sm" onClick={stopVoice}>
                            {language === "hi" ? "बंद करें" : "Stop"}
                          </button>
                        )}
                      </>
                    ) : (
                      <span className="small text-muted">Voice reading is not supported in this browser.</span>
                    )}
                  </div>

                  <button
                    type="button"
                    className={`btn btn-sm ${isSelectedSavedOffline ? "btn-success" : "btn-outline-success"}`}
                    onClick={() => handleSaveGuideOffline(selectedGuide)}
                  >
                    {isSelectedSavedOffline
                      ? language === "hi" ? "ऑफलाइन सेव है" : "Saved Offline"
                      : language === "hi" ? "इस गाइड को ऑफलाइन सेव करें" : "Save This Guide Offline"}
                  </button>
                </div>

                <div className="alert alert-warning border-warning mb-3">
                  <div className="fw-bold mb-1">{language === "hi" ? "चेतावनी के लक्षण (Warning Signs):" : "Warning Signs:"}</div>
                  <div className="small">{selectedGuide.warning}</div>
                </div>

                <div className="alert alert-danger border-danger mb-4">
                  <div className="fw-bold mb-1">
                    {language === "hi" ? "आपातकालीन सहायता (112) कब बुलाएं:" : "When to Seek Immediate Emergency Help (Dial 112):"}
                  </div>
                  <div className="small">{selectedGuide.emergency_help_note}</div>
                </div>

                <h5 className="fw-bold mb-3">
                  {language === "hi" ? "क्रमबद्ध प्राथमिक उपचार कदम (Ordered Steps)" : "Ordered First-Aid Steps & What to Avoid"}
                </h5>

                <div className="d-flex flex-column gap-3">
                  {selectedGuide.steps.map((step) => (
                    <div key={step.step_id} className="border rounded-3 p-3 bg-white shadow-sm">
                      <div className="d-flex align-items-start gap-3">
                        <span
                          className="badge bg-primary rounded-circle d-inline-flex align-items-center justify-content-center flex-shrink-0"
                          style={{ width: "30px", height: "30px", fontSize: "0.95rem" }}
                        >
                          {step.sequence_no}
                        </span>
                        <div className="flex-grow-1">
                          <div className="fw-semibold mb-2">{step.instruction}</div>
                          {step.avoid_note && (
                            <div className="bg-danger-subtle text-danger rounded-2 px-3 py-2 small">
                              <strong>{language === "hi" ? "क्या न करें (Avoid): " : "What to Avoid: "}</strong>
                              {step.avoid_note}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
