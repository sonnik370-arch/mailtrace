import React, { useEffect, useRef, useState } from "react";
import "./dashboard.css";

const API_BASE = "http://localhost:5000/api";

function Dashboard({ userEmail, onSignOut, citizenCases = [] }) {
  // Navigation Tab: "scan" | "cases" | "history"
  const [activeTab, setActiveTab] = useState("scan");
  const [menuOpen, setMenuOpen] = useState(false);

  const [email, setEmail] = useState("");
  const [file, setFile] = useState(null);
  const [drag, setDrag] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [analysisData, setAnalysisData] = useState(null);
  const [showOriginalDetails, setShowOriginalDetails] = useState(false);

  // On-Demand Cloud URL Screenshot States
  const [urlShot, setUrlShot] = useState(null);
  const [shotLoading, setShotLoading] = useState(false);

  // Active Canary Tracking Link States
  const [traceData, setTraceData] = useState(null);
  const [traceLoading, setTraceLoading] = useState(false);
  const [copiedLink, setCopiedLink] = useState(false);

  // Citizen Cases States (Live from Backend + Prop Fallback)
  const [casesList, setCasesList] = useState(citizenCases);
  const [casesLoading, setCasesLoading] = useState(false);
  const [caseSearch, setCaseSearch] = useState("");
  const [caseStatusFilter, setCaseStatusFilter] = useState("");

  // History States
  const [historyCases, setHistoryCases] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historySearch, setHistorySearch] = useState("");
  const [historyRiskFilter, setHistoryRiskFilter] = useState("");

  const fileRef = useRef(null);

  const uniformButtonStyle = {
    padding: "10px 16px",
    background: "white",
    color: "#0f3d68",
    border: "1.5px solid #0f3d68",
    borderRadius: "8px",
    fontWeight: 600,
    textDecoration: "none",
    fontSize: "0.9rem",
    cursor: "pointer"
  };

  const smallBtnStyle = {
    padding: "6px 12px",
    background: "white",
    color: "#0f3d68",
    border: "1.5px solid #0f3d68",
    borderRadius: "6px",
    fontWeight: 600,
    textDecoration: "none",
    fontSize: "0.8rem",
    cursor: "pointer"
  };

  // Sync if App.jsx updates citizenCases prop
  useEffect(() => {
    if (Array.isArray(citizenCases) && citizenCases.length > 0) {
      setCasesList(citizenCases);
    }
  }, [citizenCases]);

  // Fetch Citizen Cases directly from backend
  const fetchCases = async () => {
    setCasesLoading(true);
    try {
      const res = await fetch(`${API_BASE}/cases`);
      if (!res.ok) return;
      const data = await res.json();
      if (Array.isArray(data)) {
        setCasesList(data);
      }
    } catch {
      // Keep existing casesList if backend is unreachable
    } finally {
      setCasesLoading(false);
    }
  };

  // Update Citizen Case Status in backend
  const handleUpdateCaseStatus = async (caseId, newStatus) => {
    setCasesList((prev) =>
      prev.map((c) => (c.id === caseId ? { ...c, status: newStatus } : c))
    );
    try {
      await fetch(`${API_BASE}/cases/${caseId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus })
      });
    } catch {
      // Ignore if offline
    }
  };

  useEffect(() => {
    fetchCases();
  }, []);

  useEffect(() => {
    if (activeTab === "cases") {
      fetchCases();
    }
  }, [activeTab]);

  const filteredCases = casesList.filter((c) => {
    const q = caseSearch.trim().toLowerCase();
    const matchesSearch =
      !q ||
      String(c.id || "").toLowerCase().includes(q) ||
      String(c.reporterName || "").toLowerCase().includes(q) ||
      String(c.reporterEmail || "").toLowerCase().includes(q) ||
      String(c.phone || "").toLowerCase().includes(q) ||
      String(c.category || "").toLowerCase().includes(q) ||
      String(c.suspectDetail || "").toLowerCase().includes(q);
    const matchesStatus = !caseStatusFilter || c.status === caseStatusFilter;
    return matchesSearch && matchesStatus;
  });

  const getCaseStatusColors = (status) => {
    if (status === "Resolved") return { bg: "#dcfce7", text: "#15803d" };
    if (status === "Under Investigation") return { bg: "#e0f2fe", text: "#0369a1" };
    return { bg: "#fef3c7", text: "#b45309" };
  };

  const fetchHistory = async () => {
    setHistoryLoading(true);
    try {
      const params = new URLSearchParams();
      if (historySearch.trim()) params.append("search", historySearch.trim());
      if (historyRiskFilter) params.append("risk_level", historyRiskFilter);
      params.append("sort_by", "timestamp");
      params.append("order", "desc");

      const res = await fetch(`${API_BASE}/history?${params.toString()}`);
      const data = await res.json();
      setHistoryCases(Array.isArray(data) ? data : []);
    } catch {
      setHistoryCases([]);
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === "history") {
      fetchHistory();
    }
  }, [activeTab, historyRiskFilter]);

  const handleToggleSave = async (id) => {
    try {
      await fetch(`${API_BASE}/history/${id}/save`, { method: "PATCH" });
      fetchHistory();
    } catch {
      // ignore
    }
  };

  const handleQuarantine = async (id) => {
    try {
      await fetch(`${API_BASE}/history/${id}/quarantine`, { method: "PATCH" });
      fetchHistory();
    } catch {
      // ignore
    }
  };

  const handleDeleteHistory = async (id) => {
    if (!window.confirm(`Delete case ${id} permanently?`)) return;
    try {
      await fetch(`${API_BASE}/history/${id}`, { method: "DELETE" });
      fetchHistory();
    } catch {
      // ignore
    }
  };

  const chooseFile = (selected) => {
    if (!selected || !selected[0]) return;
    const selectedFile = selected[0];
    const valid = [".eml", ".msg", ".txt"];
    const name = selectedFile.name.toLowerCase();

    if (!valid.some((ext) => name.endsWith(ext))) {
      setError("Please select an .eml, .msg or .txt file.");
      return;
    }
    if (selectedFile.size > 10 * 1024 * 1024) {
      setError("File size must be below 10 MB.");
      return;
    }
    setFile(selectedFile);
    setError("");
  };

  const pasteText = async () => {
    try {
      const text = await navigator.clipboard.readText();
      setEmail(text);
    } catch {
      setError("Clipboard access unavailable. Please paste manually.");
    }
  };

  const clearFile = (e) => {
    e.stopPropagation();
    setFile(null);
    fileRef.current.value = "";
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email.trim() && !file) {
      setError("Please enter email content or upload an email file.");
      return;
    }

    setError("");
    setLoading(true);
    setAnalysisData(null);
    setShowOriginalDetails(false);
    setTraceData(null);
    setUrlShot(null);

    try {
      const formData = new FormData();
      formData.append("email_content", email);
      if (file) formData.append("file", file);

      const response = await fetch(`${API_BASE}/analyze`, {
        method: "POST",
        credentials: "include",
        body: formData
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Analysis failed.");

      setAnalysisData(result);
    } catch (err) {
      setError(err.message || "Unable to connect to MailTrace backend server.");
    } finally {
      setLoading(false);
    }
  };

  const fetchCloudScreenshot = async () => {
    const targetUrl = analysisData?.summary?.detected_url;
    if (!targetUrl) return;
    setShotLoading(true);
    setUrlShot(null);
    try {
      const res = await fetch(`${API_BASE}/sandbox-screenshot`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: targetUrl })
      });
      const data = await res.json();
      setUrlShot(data);
    } catch {
      setUrlShot({
        available: false,
        url: targetUrl,
        reason: "Backend screenshot service unreachable"
      });
    } finally {
      setShotLoading(false);
    }
  };

  const generateActiveTraceLink = async () => {
    setTraceLoading(true);
    setCopiedLink(false);
    try {
      const target =
        analysisData?.full_forensic_report?.header_analysis?.sender_email ||
        email.trim();
      const res = await fetch(
        `${API_BASE}/trace/create?target_email=${encodeURIComponent(target)}`,
        { method: "POST" }
      );
      const data = await res.json();
      setTraceData({ ...data, status: "Waiting for target click", hits: [] });
    } catch {
      setError("Unable to create tracking link. Check backend connection.");
    } finally {
      setTraceLoading(false);
    }
  };

  const checkTraceStatus = async () => {
    if (!traceData?.token) return;
    setTraceLoading(true);
    try {
      const res = await fetch(`${API_BASE}/trace/status/${traceData.token}`);
      const data = await res.json();
      setTraceData((prev) => ({ ...prev, ...data }));
    } catch {
      setError("Unable to fetch live trace status.");
    } finally {
      setTraceLoading(false);
    }
  };

  useEffect(() => {
    if (!traceData?.token) return;
    const timer = setInterval(async () => {
      try {
        const res = await fetch(`${API_BASE}/trace/status/${traceData.token}`);
        const data = await res.json();
        if (data.hits && data.hits.length > 0) {
          setTraceData((prev) => ({ ...prev, ...data }));
        }
      } catch {
        // ignore transient poll errors
      }
    }, 3000);
    return () => clearInterval(timer);
  }, [traceData?.token]);

  const getScoreColor = (score) => {
    if (score >= 80) return "#b91c1c";
    if (score >= 55) return "#d97706";
    if (score >= 25) return "#ca8a04";
    return "#15803d";
  };

  const getRiskBadgeColors = (level) => {
    if (level === "Critical" || level === "High")
      return { bg: "#fee2e2", text: "#b91c1c" };
    if (level === "Medium") return { bg: "#fef3c7", text: "#b45309" };
    return { bg: "#dcfce7", text: "#15803d" };
  };

  const renderStatusBadge = (row) => {
    let status = row.status;
    if (!status) {
      const val = String(row.value || "").toLowerCase();
      if (row.category === "Metadata") status = "info";
      else if (
        val.includes("fake") ||
        val.includes("critical") ||
        val.includes("high") ||
        val.includes("malicious") ||
        val.includes("lookalike") ||
        val.includes("fail") ||
        val.includes("yes (suspicious)") ||
        val.includes("detected")
      )
        status = "unsafe";
      else if (
        val.includes("safe") ||
        val.includes("clean") ||
        val.includes("legitimate") ||
        val.includes("verified") ||
        val.includes("none") ||
        val === "no" ||
        val.includes("no attachments")
      )
        status = "safe";
      else status = "warning";
    }

    if (status === "safe")
      return (
        <span style={{ display: "inline-flex", alignItems: "center", gap: "5px", background: "#dcfce7", color: "#15803d", border: "1px solid #86efac", padding: "4px 10px", borderRadius: "999px", fontWeight: 700, fontSize: "0.78rem", whiteSpace: "nowrap" }}>
          Safe
        </span>
      );
    if (status === "unsafe")
      return (
        <span style={{ display: "inline-flex", alignItems: "center", gap: "5px", background: "#fee2e2", color: "#b91c1c", border: "1px solid #fca5a5", padding: "4px 10px", borderRadius: "999px", fontWeight: 700, fontSize: "0.78rem", whiteSpace: "nowrap" }}>
          Unsafe
        </span>
      );
    if (status === "warning")
      return (
        <span style={{ display: "inline-flex", alignItems: "center", gap: "5px", background: "#fef3c7", color: "#b45309", border: "1px solid #fcd34d", padding: "4px 10px", borderRadius: "999px", fontWeight: 700, fontSize: "0.78rem", whiteSpace: "nowrap" }}>
          Check
        </span>
      );
    return (
      <span style={{ display: "inline-flex", alignItems: "center", gap: "5px", background: "#e0f2fe", color: "#0369a1", border: "1px solid #bae6fd", padding: "4px 10px", borderRadius: "999px", fontWeight: 600, fontSize: "0.78rem", whiteSpace: "nowrap" }}>
        Info
      </span>
    );
  };

  const geo = analysisData?.summary?.geolocation;
  const detectedUrl = analysisData?.summary?.detected_url;
  const isRealHeaderTrace =
    geo &&
    geo.latitude &&
    geo.longitude &&
    geo.source_type !==
      "Domain Mail Server Hosting Location (Not Sender Personal GPS)";
  const latestHit =
    traceData?.hits?.length > 0
      ? traceData.hits[traceData.hits.length - 1]
      : null;

  return (
    <div className="dashboard-page">
      {/* Official White Header with Far-Left Hamburger Icon */}
      <header
        className="official-header"
        style={{
          display: "grid",
          gridTemplateColumns: "1fr auto 1fr",
          alignItems: "center",
          gap: "16px",
          padding: "12px 24px",
          backgroundColor: "#ffffff",
          borderBottom: "1px solid #d9e2ec",
          position: "sticky",
          top: 0,
          zIndex: 50
        }}
      >
        <div
          className="official-logo-box"
          style={{
            justifySelf: "start",
            width: "auto",
            display: "flex",
            alignItems: "center",
            gap: "14px"
          }}
        >
          <button
            type="button"
            onClick={() => setMenuOpen(true)}
            aria-label="Open Navigation Menu"
            title="Menu"
            style={{
              width: "40px",
              height: "40px",
              background: "#f8fafc",
              color: "#0f3d68",
              border: "1.5px solid #cbd5e1",
              borderRadius: "8px",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              cursor: "pointer",
              transition: "all 0.2s ease"
            }}
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round">
              <line x1="3" y1="6" x2="21" y2="6" />
              <line x1="3" y1="12" x2="21" y2="12" />
              <line x1="3" y1="18" x2="21" y2="18" />
            </svg>
          </button>

          <img
            src="/images.png"
            alt="CyberSecurity Logo"
            className="official-logo-img"
            style={{ height: "52px", width: "auto", objectFit: "contain" }}
          />
        </div>

        <div className="official-title-box" style={{ textAlign: "center" }}>
          <h1 style={{ margin: 0, fontSize: "1.45rem", fontWeight: 800, color: "#000000", letterSpacing: "0.4px" }}>
            GOVERNMENT OF TAMIL NADU
          </h1>
          <p style={{ margin: "2px 0 0", fontSize: "0.92rem", fontWeight: 700, color: "#000000", letterSpacing: "0.6px" }}>
            MAILTRACE CYBER FORENSICS PORTAL
          </p>
        </div>

        <div style={{ justifySelf: "end", display: "flex", alignItems: "center", gap: "12px" }}>
          {onSignOut && (
            <>
              {userEmail && (
                <span style={{ fontSize: "0.82rem", color: "#475569", fontWeight: 600 }}>
                  {userEmail}
                </span>
              )}
              <button
                type="button"
                onClick={onSignOut}
                style={{
                  padding: "8px 16px",
                  background: "white",
                  color: "#0f3d68",
                  border: "1.5px solid #0f3d68",
                  borderRadius: "8px",
                  fontWeight: 600,
                  fontSize: "0.88rem",
                  cursor: "pointer",
                  whiteSpace: "nowrap"
                }}
              >
                Sign Out
              </button>
            </>
          )}
        </div>
      </header>

      {/* Slide-Out Left Drawer Backdrop */}
      {menuOpen && (
        <div
          onClick={() => setMenuOpen(false)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.35)",
            backdropFilter: "blur(2px)",
            zIndex: 100
          }}
        />
      )}

      {/* Professional Slide-Out Left Navigation Drawer */}
      <aside
        style={{
          position: "fixed",
          top: 0,
          left: 0,
          height: "100vh",
          width: "260px",
          background: "#ffffff",
          borderRight: "1px solid #cbd5e1",
          boxShadow: menuOpen ? "8px 0 30px rgba(15, 23, 42, 0.14)" : "none",
          transform: menuOpen ? "translateX(0)" : "translateX(-100%)",
          transition: "transform 0.25s ease",
          zIndex: 110,
          display: "flex",
          flexDirection: "column",
          padding: "20px 16px"
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            paddingBottom: "16px",
            borderBottom: "1px solid #e2e8f0",
            marginBottom: "18px"
          }}
        >
          <span style={{ fontWeight: 800, fontSize: "0.98rem", color: "#0f3d68", letterSpacing: "0.3px" }}>
            MAILTRACE MENU
          </span>
          <button
            type="button"
            onClick={() => setMenuOpen(false)}
            aria-label="Close Menu"
            style={{
              width: "32px",
              height: "32px",
              borderRadius: "6px",
              border: "1px solid #cbd5e1",
              background: "#f8fafc",
              color: "#334155",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              cursor: "pointer"
            }}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        <nav style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
          <button
            type="button"
            onClick={() => {
              setActiveTab("scan");
              setMenuOpen(false);
            }}
            style={{
              ...uniformButtonStyle,
              display: "flex",
              alignItems: "center",
              gap: "10px",
              textAlign: "left",
              background: activeTab === "scan" ? "#0f3d68" : "white",
              color: activeTab === "scan" ? "white" : "#0f3d68"
            }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
            <span>New Scan</span>
          </button>

          <button
            type="button"
            onClick={() => {
              setActiveTab("cases");
              setMenuOpen(false);
            }}
            style={{
              ...uniformButtonStyle,
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              textAlign: "left",
              background: activeTab === "cases" ? "#0f3d68" : "white",
              color: activeTab === "cases" ? "white" : "#0f3d68"
            }}
          >
            <span style={{ display: "flex", alignItems: "center", gap: "10px" }}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
              </svg>
              <span>Cases</span>
            </span>
            <span
              style={{
                background: activeTab === "cases" ? "white" : "#0f3d68",
                color: activeTab === "cases" ? "#0f3d68" : "white",
                padding: "2px 8px",
                borderRadius: "999px",
                fontSize: "0.75rem",
                fontWeight: 700
              }}
            >
              {casesList.length}
            </span>
          </button>

          <button
            type="button"
            onClick={() => {
              setActiveTab("history");
              setMenuOpen(false);
            }}
            style={{
              ...uniformButtonStyle,
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              textAlign: "left",
              background: activeTab === "history" ? "#0f3d68" : "white",
              color: activeTab === "history" ? "white" : "#0f3d68"
            }}
          >
            <span style={{ display: "flex", alignItems: "center", gap: "10px" }}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 16 14" />
              </svg>
              <span>History</span>
            </span>
            <span
              style={{
                background: activeTab === "history" ? "white" : "#0f3d68",
                color: activeTab === "history" ? "#0f3d68" : "white",
                padding: "2px 8px",
                borderRadius: "999px",
                fontSize: "0.75rem",
                fontWeight: 700
              }}
            >
              {historyCases.length}
            </span>
          </button>
        </nav>

        <div style={{ marginTop: "auto", paddingTop: "14px", borderTop: "1px solid #e2e8f0", fontSize: "0.75rem", color: "#64748b" }}>
          Dept. of Cybersecurity
          <br />
          Government of Tamil Nadu
        </div>
      </aside>

      {/* Main Content Centered Cleanly */}
      <main className="dash-container" style={{ maxWidth: "1000px", margin: "24px auto", padding: "0 16px" }}>
        {/* TAB 1: NEW EMAIL / URL SCAN */}
        {activeTab === "scan" && (
          <>
            <form onSubmit={handleSubmit}>
              <div className="field-header">
                <label htmlFor="emailContent">Enter Email Address, URL, or Content</label>
                <span className="field-tip">
                  Paste sender email ID, suspicious URL, full SMTP headers, or email body
                </span>
              </div>

              <div className="email-input-wrapper">
                <textarea
                  id="emailContent"
                  className="email-textarea"
                  value={email}
                  onChange={(e) => {
                    setEmail(e.target.value);
                    setError("");
                  }}
                  placeholder="Enter email address, URL (https://...), or paste email content here..."
                />

                <div className="input-meta-bar">
                  <span>
                    {email.length} {email.length === 1 ? "character" : "characters"}
                  </span>
                  <div className="input-actions">
                    <button type="button" className="text-action-btn" onClick={pasteText}>
                      Paste
                    </button>
                    <button
                      type="button"
                      className="text-action-btn"
                      onClick={() => {
                        setEmail("");
                        setAnalysisData(null);
                        setTraceData(null);
                        setUrlShot(null);
                      }}
                    >
                      Clear
                    </button>
                  </div>
                </div>
              </div>

              <div className="or-divider">
                <span>OR UPLOAD EMAIL</span>
              </div>

              <div
                className={`upload-dropzone ${drag ? "is-dragover" : ""} ${file ? "has-file" : ""}`}
                onClick={() => fileRef.current.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDrag(true);
                }}
                onDragLeave={() => setDrag(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDrag(false);
                  chooseFile(e.dataTransfer.files);
                }}
              >
                <input ref={fileRef} type="file" accept=".eml,.msg,.txt" hidden onChange={(e) => chooseFile(e.target.files)} />
                <div className="cloud-icon-wrap">
                  <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1">
                    <path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z" />
                    <polyline points="12 13 12 21" />
                    <polyline points="9 16 12 13 15 16" />
                  </svg>
                </div>
                <div className="dropzone-heading">{file ? "Email Artifact Attached" : "Choose email file"}</div>
                <div className="dropzone-subtext">Drag and drop your .eml, .msg or .txt file</div>
                <div className="format-pills">
                  <span className="format-pill">.EML</span>
                  <span className="format-pill">.MSG</span>
                  <span className="format-pill">.TXT</span>
                </div>
                <br />
                <span className="browse-link-btn">Browse Files</span>
                {file && (
                  <div className="file-status-pill">
                    <span>{file.name} ({(file.size / 1024).toFixed(1)} KB)</span>
                    <button type="button" className="remove-file-btn" onClick={clearFile}>✕</button>
                  </div>
                )}
              </div>

              {error && <div className="error-banner">{error}</div>}

              <button type="submit" className="analyze-submit-btn" disabled={loading}>
                {loading ? "Analyzing Email / URL..." : "Analyze Email"}
              </button>
              <p className="security-caption">Secure email & URL inspection for cybercrime officers</p>
            </form>

            {analysisData && (
              <div style={{ marginTop: "28px", border: "1.5px solid #cbd5e1", borderRadius: "12px", padding: "22px", background: "#f8fafc" }}>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "16px", marginBottom: "18px" }}>
                  <div style={{ background: "white", padding: "16px", borderRadius: "10px", border: "1px solid #e2e8f0" }}>
                    <div style={{ fontSize: "0.8rem", color: "#64748b", fontWeight: 600 }}>RISK SCORE</div>
                    <div style={{ fontSize: "1.8rem", fontWeight: 800, color: getScoreColor(analysisData.summary.risk_score) }}>
                      {analysisData.summary.risk_score} / 100
                    </div>
                    <div style={{ fontSize: "0.82rem", fontWeight: 600, color: getScoreColor(analysisData.summary.risk_score) }}>
                      {analysisData.summary.risk_level} Risk
                    </div>
                  </div>
                  <div style={{ background: "white", padding: "16px", borderRadius: "10px", border: "1px solid #e2e8f0" }}>
                    <div style={{ fontSize: "0.8rem", color: "#64748b", fontWeight: 600 }}>SENDER NAME</div>
                    <div style={{ fontSize: "1.25rem", fontWeight: 700, color: "#0f172a", marginTop: "6px" }}>
                      {analysisData.summary.sender_name || "Unknown"}
                    </div>
                  </div>
                  <div style={{ background: "white", padding: "16px", borderRadius: "10px", border: "1px solid #e2e8f0" }}>
                    <div style={{ fontSize: "0.8rem", color: "#64748b", fontWeight: 600 }}>COMPANY / ORGANIZATION</div>
                    <div style={{ fontSize: "1.25rem", fontWeight: 700, color: "#0f3d68", marginTop: "6px" }}>
                      {analysisData.summary.sender_company || "Unknown"}
                    </div>
                  </div>
                </div>

                {analysisData.summary.domain_warning && (
                  <div style={{ background: "#fef2f2", border: "1.5px solid #ef4444", color: "#991b1b", padding: "12px 16px", borderRadius: "8px", fontWeight: 700, fontSize: "0.94rem", marginBottom: "16px" }}>
                    {analysisData.summary.domain_warning}
                  </div>
                )}

                <div style={{ display: "flex", gap: "12px", flexWrap: "wrap", alignItems: "center" }}>
                  <button type="button" onClick={() => setShowOriginalDetails(!showOriginalDetails)} style={uniformButtonStyle}>
                    {showOriginalDetails ? "Hide Original Input & Full Details" : "Show Original Input"}
                  </button>
                  {detectedUrl && (
                    <button type="button" onClick={fetchCloudScreenshot} disabled={shotLoading} style={uniformButtonStyle}>
                      {shotLoading ? "Capturing Cloud Screenshot..." : "Preview URL in Cloud Sandbox"}
                    </button>
                  )}
                  <button type="button" onClick={generateActiveTraceLink} disabled={traceLoading} style={uniformButtonStyle}>
                    {traceLoading ? "Generating..." : "Generate Active Location Trace Link"}
                  </button>
                  <a href={`${API_BASE}/reports/${analysisData.summary.analysis_id}/pdf`} target="_blank" rel="noreferrer" style={uniformButtonStyle}>
                    Download PDF Report
                  </a>
                  <a href={`${API_BASE}/reports/${analysisData.summary.analysis_id}/html`} target="_blank" rel="noreferrer" style={uniformButtonStyle}>
                    Printable HTML Report
                  </a>
                </div>

                {urlShot && urlShot.available && (
                  <div style={{ marginTop: "18px", background: "#0f172a", border: "1.5px solid #334155", borderRadius: "10px", padding: "16px", color: "white" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                      <span style={{ fontWeight: 700, fontSize: "0.95rem", color: "#38bdf8" }}>Isolated Cloud Sandbox Screenshot</span>
                      <button type="button" onClick={() => setUrlShot(null)} style={{ background: "#334155", color: "white", border: "none", borderRadius: "6px", padding: "3px 8px", cursor: "pointer" }}>
                        Close
                      </button>
                    </div>
                    <img src={urlShot.image_data_url} alt="Cloud Sandbox URL Preview" style={{ width: "100%", maxHeight: "420px", objectFit: "contain", borderRadius: "8px", background: "#ffffff" }} />
                  </div>
                )}

                {traceData && (
                  <div style={{ marginTop: "18px", background: "#fffbeb", border: "1.5px solid #f59e0b", borderRadius: "10px", padding: "16px" }}>
                    <div style={{ fontWeight: 700, color: "#92400e", marginBottom: "6px" }}>
                      Active Device & IP Canary Link (Token: {traceData.token})
                    </div>
                    <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
                      <input type="text" readOnly value={traceData.tracking_url} style={{ flex: 1, minWidth: "240px", padding: "8px 12px", borderRadius: "6px", border: "1px solid #d97706", background: "white" }} />
                      <button type="button" onClick={() => { navigator.clipboard.writeText(traceData.tracking_url); setCopiedLink(true); }} style={uniformButtonStyle}>
                        {copiedLink ? "Copied!" : "Copy Link"}
                      </button>
                      <button type="button" onClick={checkTraceStatus} style={uniformButtonStyle}>
                        Refresh Now ({traceData.hits?.length || 0} Hits)
                      </button>
                    </div>
                    {latestHit && (
                      <div style={{ marginTop: "14px", background: "white", border: "1.5px solid #22c55e", borderRadius: "8px", padding: "14px" }}>
                        <div style={{ fontWeight: 700, color: "#15803d", marginBottom: "6px" }}>
                          Location Captured ({latestHit.location?.accuracy_type || "IP Geolocation"})
                        </div>
                        <div style={{ fontSize: "0.88rem" }}>
                          <strong>Live IP:</strong> {latestHit.ip} | <strong>Location:</strong> {latestHit.location?.city}, {latestHit.location?.country} | <strong>ISP:</strong> {latestHit.location?.isp}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {showOriginalDetails && (
                  <div style={{ marginTop: "22px" }}>
                    <h3 style={{ fontSize: "1.05rem", color: "#0f3d68", marginBottom: "8px" }}>Original Submitted Email Input</h3>
                    <pre style={{ background: "#0f172a", color: "#e2e8f0", padding: "14px", borderRadius: "8px", fontSize: "0.82rem", overflowX: "auto", maxHeight: "220px", marginBottom: "20px", whiteSpace: "pre-wrap" }}>
                      {analysisData.original_input}
                    </pre>
                    {isRealHeaderTrace && (
                      <div style={{ background: "white", border: "1px solid #cbd5e1", borderRadius: "10px", padding: "16px", marginBottom: "20px" }}>
                        <h3 style={{ fontSize: "1.02rem", color: "#0f3d68", marginBottom: "8px" }}>Originating IP & Network Location Trace</h3>
                        <p style={{ fontSize: "0.9rem" }}>
                          <strong>IP:</strong> {geo.ip} | <strong>Location:</strong> {geo.city}, {geo.region}, {geo.country} | <strong>ISP:</strong> {geo.isp} ({geo.asn})
                        </p>
                      </div>
                    )}
                    <h3 style={{ fontSize: "1.05rem", color: "#0f3d68", marginBottom: "10px" }}>Complete Cyber Forensic Analysis Table</h3>
                    <div style={{ overflowX: "auto", background: "white", borderRadius: "8px", border: "1px solid #cbd5e1" }}>
                      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.88rem" }}>
                        <thead>
                          <tr style={{ background: "#0f3d68", color: "white", textAlign: "left" }}>
                            <th style={{ padding: "10px 14px", width: "17%" }}>Category</th>
                            <th style={{ padding: "10px 14px", width: "26%" }}>Forensic Check</th>
                            <th style={{ padding: "10px 14px" }}>Detailed Result</th>
                            <th style={{ padding: "10px 14px", width: "110px", textAlign: "center" }}>Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {analysisData.detailed_table_rows.map((row, idx) => (
                            <tr key={idx} style={{ borderBottom: "1px solid #e2e8f0", background: idx % 2 === 0 ? "#ffffff" : "#f8fafc" }}>
                              <td style={{ padding: "10px 14px", fontWeight: 600, color: "#0f3d68" }}>{row.category}</td>
                              <td style={{ padding: "10px 14px", fontWeight: 600, color: "#334155" }}>{row.parameter}</td>
                              <td style={{ padding: "10px 14px", color: "#0f172a", wordBreak: "break-word" }}>{row.value}</td>
                              <td style={{ padding: "10px 14px", textAlign: "center" }}>{renderStatusBadge(row)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            )}
          </>
        )}

        {/* TAB 2: CITIZEN SUBMITTED CASES (Enhanced with Search, Filter, Refresh & Status Update) */}
        {activeTab === "cases" && (
          <div style={{ background: "#f8fafc", border: "1.5px solid #cbd5e1", borderRadius: "12px", padding: "22px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "14px" }}>
              <h2 style={{ fontSize: "1.2rem", color: "#0f3d68", margin: 0 }}>
                Citizen Submitted Complaints ({filteredCases.length})
              </h2>
              <button type="button" onClick={fetchCases} disabled={casesLoading} style={smallBtnStyle}>
                {casesLoading ? "Refreshing..." : "Refresh Cases"}
              </button>
            </div>

            <div style={{ display: "flex", gap: "10px", flexWrap: "wrap", marginBottom: "16px" }}>
              <input
                type="text"
                placeholder="Search Case ID, name, phone, email, or suspect URL..."
                value={caseSearch}
                onChange={(e) => setCaseSearch(e.target.value)}
                style={{ flex: 1, minWidth: "220px", padding: "8px 12px", borderRadius: "8px", border: "1.5px solid #cbd5e1", fontSize: "0.88rem" }}
              />
              <select
                value={caseStatusFilter}
                onChange={(e) => setCaseStatusFilter(e.target.value)}
                style={{ padding: "8px 12px", borderRadius: "8px", border: "1.5px solid #cbd5e1", background: "white", fontSize: "0.88rem" }}
              >
                <option value="">All Statuses</option>
                <option value="Pending Review">Pending Review</option>
                <option value="Under Investigation">Under Investigation</option>
                <option value="Resolved">Resolved</option>
              </select>
            </div>

            {casesLoading && casesList.length === 0 ? (
              <p style={{ color: "#64748b", fontSize: "0.9rem" }}>Loading complaints...</p>
            ) : filteredCases.length === 0 ? (
              <p style={{ color: "#64748b", fontSize: "0.9rem" }}>No matching complaints found.</p>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                {filteredCases.map((c) => {
                  const statusColors = getCaseStatusColors(c.status);
                  return (
                    <div
                      key={c.id}
                      style={{
                        background: "white",
                        border: "1px solid #e2e8f0",
                        borderRadius: "10px",
                        padding: "16px",
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "flex-start",
                        flexWrap: "wrap",
                        gap: "12px"
                      }}
                    >
                      <div style={{ flex: 1, minWidth: "240px" }}>
                        <div style={{ fontWeight: 700, color: "#0f3d68", fontSize: "0.98rem" }}>
                          {c.id} — {c.category}
                        </div>
                        <div style={{ fontSize: "0.86rem", color: "#334155", marginTop: "4px" }}>
                          <strong>Reporter:</strong> {c.reporterName} ({c.phone}) | <strong>Email:</strong> {c.reporterEmail}
                        </div>
                        <div style={{ fontSize: "0.86rem", color: "#334155", marginTop: "4px", wordBreak: "break-word" }}>
                          <strong>Suspect Email / URL:</strong> {c.suspectDetail}
                        </div>
                        <div style={{ fontSize: "0.85rem", color: "#475569", marginTop: "6px" }}>
                          {c.description}
                        </div>
                        <div style={{ fontSize: "0.78rem", color: "#94a3b8", marginTop: "6px" }}>
                          Submitted: {c.submittedAt}
                        </div>
                      </div>

                      <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: "8px" }}>
                        <span
                          style={{
                            background: statusColors.bg,
                            color: statusColors.text,
                            padding: "4px 10px",
                            borderRadius: "999px",
                            fontSize: "0.76rem",
                            fontWeight: 700
                          }}
                        >
                          {c.status}
                        </span>

                        <select
                          value={c.status}
                          onChange={(e) => handleUpdateCaseStatus(c.id, e.target.value)}
                          style={{
                            padding: "5px 8px",
                            borderRadius: "6px",
                            border: "1px solid #cbd5e1",
                            background: "#f8fafc",
                            fontSize: "0.78rem",
                            fontWeight: 600,
                            color: "#0f3d68",
                            cursor: "pointer"
                          }}
                        >
                          <option value="Pending Review">Pending Review</option>
                          <option value="Under Investigation">Under Investigation</option>
                          <option value="Resolved">Resolved</option>
                        </select>

                        {c.suspectDetail && c.suspectDetail !== "Not provided" && (
                          <button
                            type="button"
                            style={smallBtnStyle}
                            onClick={() => {
                              setEmail(c.suspectDetail);
                              setActiveTab("scan");
                            }}
                          >
                            Scan in New Scan
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* TAB 3: CASE HISTORY */}
        {activeTab === "history" && (
          <div style={{ background: "#f8fafc", border: "1.5px solid #cbd5e1", borderRadius: "12px", padding: "22px" }}>
            <h2 style={{ fontSize: "1.2rem", color: "#0f3d68", marginTop: 0, marginBottom: "14px" }}>
              Case History & Forensic Archive ({historyCases.length})
            </h2>

            <div style={{ display: "flex", gap: "10px", flexWrap: "wrap", marginBottom: "16px" }}>
              <input
                type="text"
                placeholder="Search email, company, or Case ID..."
                value={historySearch}
                onChange={(e) => setHistorySearch(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && fetchHistory()}
                style={{ flex: 1, minWidth: "220px", padding: "8px 12px", borderRadius: "8px", border: "1.5px solid #cbd5e1", fontSize: "0.88rem" }}
              />
              <button type="button" onClick={fetchHistory} style={smallBtnStyle}>
                Search
              </button>
              <select
                value={historyRiskFilter}
                onChange={(e) => setHistoryRiskFilter(e.target.value)}
                style={{ padding: "8px 12px", borderRadius: "8px", border: "1.5px solid #cbd5e1", background: "white" }}
              >
                <option value="">All Risk Levels</option>
                <option value="Critical">Critical</option>
                <option value="High">High</option>
                <option value="Medium">Medium</option>
                <option value="Low">Low</option>
              </select>
            </div>

            <div style={{ overflowX: "auto", background: "white", borderRadius: "8px", border: "1px solid #cbd5e1" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.86rem" }}>
                <thead>
                  <tr style={{ background: "#0f3d68", color: "white", textAlign: "left" }}>
                    <th style={{ padding: "10px 12px" }}>Case ID</th>
                    <th style={{ padding: "10px 12px" }}>Sender</th>
                    <th style={{ padding: "10px 12px" }}>Risk</th>
                    <th style={{ padding: "10px 12px" }}>Status</th>
                    <th style={{ padding: "10px 12px" }}>Date</th>
                    <th style={{ padding: "10px 12px" }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {historyLoading ? (
                    <tr><td colSpan="6" style={{ padding: "20px", textAlign: "center", color: "#64748b" }}>Loading history...</td></tr>
                  ) : historyCases.length === 0 ? (
                    <tr><td colSpan="6" style={{ padding: "20px", textAlign: "center", color: "#64748b" }}>No history records found.</td></tr>
                  ) : (
                    historyCases.map((c) => {
                      const badge = getRiskBadgeColors(c.risk_level);
                      return (
                        <tr key={c.analysis_id} style={{ borderBottom: "1px solid #e2e8f0" }}>
                          <td style={{ padding: "10px 12px", fontWeight: 700, color: "#0f3d68" }}>{c.analysis_id}</td>
                          <td style={{ padding: "10px 12px" }}>
                            <div style={{ fontWeight: 600 }}>{c.sender_email}</div>
                            <div style={{ fontSize: "0.78rem", color: "#64748b" }}>{c.sender_company}</div>
                          </td>
                          <td style={{ padding: "10px 12px" }}>
                            <span style={{ background: badge.bg, color: badge.text, padding: "4px 10px", borderRadius: "999px", fontWeight: 700, fontSize: "0.76rem" }}>
                              {c.risk_score}/100 ({c.risk_level})
                            </span>
                          </td>
                          <td style={{ padding: "10px 12px", fontSize: "0.8rem" }}>
                            {c.is_saved ? "Saved " : ""}
                            {c.quarantined ? "Quarantined" : ""}
                            {!c.is_saved && !c.quarantined ? "Active" : ""}
                          </td>
                          <td style={{ padding: "10px 12px", fontSize: "0.8rem", color: "#475569" }}>
                            {c.timestamp ? new Date(c.timestamp).toLocaleString() : "-"}
                          </td>
                          <td style={{ padding: "10px 12px", display: "flex", gap: "6px", flexWrap: "wrap" }}>
                            <a href={`${API_BASE}/reports/${c.analysis_id}/pdf`} target="_blank" rel="noreferrer" style={smallBtnStyle}>
                              PDF
                            </a>
                            <a href={`${API_BASE}/reports/${c.analysis_id}/html`} target="_blank" rel="noreferrer" style={smallBtnStyle}>
                              HTML
                            </a>
                            <button type="button" onClick={() => handleToggleSave(c.analysis_id)} style={smallBtnStyle}>
                              {c.is_saved ? "Unsave" : "Save"}
                            </button>
                            {!c.quarantined && (
                              <button type="button" onClick={() => handleQuarantine(c.analysis_id)} style={smallBtnStyle}>
                                Quarantine
                              </button>
                            )}
                            <button type="button" onClick={() => handleDeleteHistory(c.analysis_id)} style={{ ...smallBtnStyle, color: "#b91c1c", borderColor: "#b91c1c" }}>
                              Delete
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default Dashboard;