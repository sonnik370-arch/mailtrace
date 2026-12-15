import React, { useEffect, useRef, useState } from "react";
import "./dashboard.css";

const API_BASE = "http://localhost:5000/api";

function Dashboard() {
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

  const fileRef = useRef(null);

  const chooseFile = (selected) => {
    if (!selected || !selected[0]) return;

    const selectedFile = selected[0];
    const valid = [".eml", ".msg", ".txt"];
    const name = selectedFile.name.toLowerCase();

    if (!valid.some(ext => name.endsWith(ext))) {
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
      if (file) {
        formData.append("file", file);
      }

      const response = await fetch(`${API_BASE}/analyze`, {
        method: "POST",
        credentials: "include",
        body: formData
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Analysis failed.");
      }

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
      const target = analysisData?.full_forensic_report?.header_analysis?.sender_email || email.trim();
      const res = await fetch(`${API_BASE}/trace/create?target_email=${encodeURIComponent(target)}`, {
        method: "POST"
      });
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
      setTraceData(prev => ({ ...prev, ...data }));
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
          setTraceData(prev => ({ ...prev, ...data }));
        }
      } catch {
        // Ignore transient poll errors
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

  const renderStatusBadge = (row) => {
    let status = row.status;

    if (!status) {
      const val = String(row.value || "").toLowerCase();
      if (row.category === "Metadata") {
        status = "info";
      } else if (
        val.includes("fake") ||
        val.includes("critical") ||
        val.includes("high") ||
        val.includes("malicious") ||
        val.includes("lookalike") ||
        val.includes("fail") ||
        val.includes("yes (suspicious)") ||
        val.includes("detected")
      ) {
        status = "unsafe";
      } else if (
        val.includes("safe") ||
        val.includes("clean") ||
        val.includes("legitimate") ||
        val.includes("verified") ||
        val.includes("none") ||
        val === "no" ||
        val.includes("no attachments")
      ) {
        status = "safe";
      } else {
        status = "warning";
      }
    }

    if (status === "safe") {
      return (
        <span style={{
          display: "inline-flex",
          alignItems: "center",
          gap: "5px",
          background: "#dcfce7",
          color: "#15803d",
          border: "1px solid #86efac",
          padding: "4px 10px",
          borderRadius: "999px",
          fontWeight: 700,
          fontSize: "0.78rem",
          whiteSpace: "nowrap"
        }}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
            <polyline points="20 6 9 17 4 12" />
          </svg>
          Safe
        </span>
      );
    }
    if (status === "unsafe") {
      return (
        <span style={{
          display: "inline-flex",
          alignItems: "center",
          gap: "5px",
          background: "#fee2e2",
          color: "#b91c1c",
          border: "1px solid #fca5a5",
          padding: "4px 10px",
          borderRadius: "999px",
          fontWeight: 700,
          fontSize: "0.78rem",
          whiteSpace: "nowrap"
        }}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
            <line x1="18" y1="6" x2="6" y2="18" />
            <line x1="6" y1="6" x2="18" y2="18" />
          </svg>
          Unsafe
        </span>
      );
    }
    if (status === "warning") {
      return (
        <span style={{
          display: "inline-flex",
          alignItems: "center",
          gap: "5px",
          background: "#fef3c7",
          color: "#b45309",
          border: "1px solid #fcd34d",
          padding: "4px 10px",
          borderRadius: "999px",
          fontWeight: 700,
          fontSize: "0.78rem",
          whiteSpace: "nowrap"
        }}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          Check
        </span>
      );
    }
    return (
      <span style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "5px",
        background: "#e0f2fe",
        color: "#0369a1",
        border: "1px solid #bae6fd",
        padding: "4px 10px",
        borderRadius: "999px",
        fontWeight: 600,
        fontSize: "0.78rem",
        whiteSpace: "nowrap"
      }}>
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
    geo.source_type !== "Domain Mail Server Hosting Location (Not Sender Personal GPS)";

  const latestHit = traceData?.hits?.length > 0 ? traceData.hits[traceData.hits.length - 1] : null;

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

  return (
    <div className="dashboard-page">
      <header className="dash-header">
        <div className="emblem-box">
          <img src="/images.png" alt="Cyber Intelligence Logo" />
        </div>

        <div className="header-title-block">
          <div className="shield-icon">
            <svg width="28" height="28" viewBox="0 0 24 24"
              fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              <polyline points="9 12 11 14 15 10"/>
            </svg>
          </div>
          <h1>Government of Tamil Nadu (Cybersecurity)</h1>
          <p>Examine suspicious emails using MailTrace Cyber Forensics</p>
        </div>
      </header>

      <main className="dash-container">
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
                <button type="button" className="text-action-btn"
                  onClick={pasteText}>Paste</button>
                <button type="button" className="text-action-btn"
                  onClick={() => {
                    setEmail("");
                    setAnalysisData(null);
                    setTraceData(null);
                    setUrlShot(null);
                  }}>Clear</button>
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
            <input
              ref={fileRef}
              type="file"
              accept=".eml,.msg,.txt"
              hidden
              onChange={(e) => chooseFile(e.target.files)}
            />

            <div className="cloud-icon-wrap">
              <svg width="28" height="28" viewBox="0 0 24 24"
                fill="none" stroke="currentColor" strokeWidth="2.1">
                <path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>
                <polyline points="12 13 12 21"/>
                <polyline points="9 16 12 13 15 16"/>
              </svg>
            </div>

            <div className="dropzone-heading">
              {file ? "Email Artifact Attached" : "Choose email file"}
            </div>

            <div className="dropzone-subtext">
              Drag and drop your .eml, .msg or .txt file
            </div>

            <div className="format-pills">
              <span className="format-pill">.EML</span>
              <span className="format-pill">.MSG</span>
              <span className="format-pill">.TXT</span>
            </div>

            <br />
            <span className="browse-link-btn">Browse Files</span>

            {file && (
              <div className="file-status-pill">
                <span>
                  {file.name} ({(file.size / 1024).toFixed(1)} KB)
                </span>
                <button type="button" className="remove-file-btn"
                  onClick={clearFile}>✕</button>
              </div>
            )}
          </div>

          {error && <div className="error-banner">{error}</div>}

          <button type="submit" className="analyze-submit-btn" disabled={loading}>
            <svg width="20" height="20" viewBox="0 0 24 24"
              fill="none" stroke="currentColor" strokeWidth="2.2">
              <circle cx="11" cy="11" r="3"/>
              <path d="m16 16-2.5-2.5"/>
              <path d="M3 7V5a2 2 0 0 1 2-2h2"/>
              <path d="M17 3h2a2 2 0 0 1 2 2v2"/>
              <path d="M21 17v2a2 2 0 0 1-2 2h-2"/>
              <path d="M7 21H5a2 2 0 0 1-2-2v-2"/>
            </svg>
            {loading ? "Analyzing Email / URL..." : "Analyze Email"}
          </button>

          <p className="security-caption">
            Secure email & URL inspection for cybercrime officers
          </p>
        </form>

        {/* PRIMARY RESULT SUMMARY */}
        {analysisData && (
          <div style={{
            marginTop: "28px",
            border: "1.5px solid #cbd5e1",
            borderRadius: "12px",
            padding: "22px",
            background: "#f8fafc"
          }}>
            <div style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
              gap: "16px",
              marginBottom: "18px"
            }}>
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
              <div style={{
                background: "#fef2f2",
                border: "1.5px solid #ef4444",
                color: "#991b1b",
                padding: "12px 16px",
                borderRadius: "8px",
                fontWeight: 700,
                fontSize: "0.94rem",
                marginBottom: "16px"
              }}>
                ⚠️ {analysisData.summary.domain_warning}
              </div>
            )}

            {/* ACTION BUTTONS - ALL MATCHING WHITE PILL STRUCTURE */}
            <div style={{ display: "flex", gap: "12px", flexWrap: "wrap", alignItems: "center" }}>
              <button
                type="button"
                onClick={() => setShowOriginalDetails(!showOriginalDetails)}
                style={uniformButtonStyle}
              >
                {showOriginalDetails ? "Hide Original Input & Full Details" : "Show Original Input"}
              </button>

              {detectedUrl && (
                <button
                  type="button"
                  onClick={fetchCloudScreenshot}
                  disabled={shotLoading}
                  style={uniformButtonStyle}
                >
                  {shotLoading ? "Capturing Cloud Screenshot..." : "Preview URL in Cloud Sandbox"}
                </button>
              )}

              <button
                type="button"
                onClick={generateActiveTraceLink}
                disabled={traceLoading}
                style={uniformButtonStyle}
              >
                {traceLoading ? "Generating..." : "Generate Active Location Trace Link"}
              </button>

              <a
                href={`${API_BASE}/reports/${analysisData.summary.analysis_id}/pdf`}
                target="_blank"
                rel="noreferrer"
                style={uniformButtonStyle}
              >
                Download PDF Report
              </a>

              <a
                href={`${API_BASE}/reports/${analysisData.summary.analysis_id}/html`}
                target="_blank"
                rel="noreferrer"
                style={uniformButtonStyle}
              >
                Printable HTML Report
              </a>
            </div>

            {/* ON-DEMAND ISOLATED CLOUD SANDBOX SCREENSHOT PREVIEW */}
            {urlShot && urlShot.available && (
              <div style={{
                marginTop: "18px",
                background: "#0f172a",
                border: "1.5px solid #334155",
                borderRadius: "10px",
                padding: "16px",
                color: "white"
              }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px", flexWrap: "wrap", gap: "8px" }}>
                  <span style={{ fontWeight: 700, fontSize: "0.95rem", color: "#38bdf8" }}>
                    🛡️ Isolated Cloud Sandbox Screenshot (Safe Preview)
                  </span>
                  <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                    <span style={{
                      background: "#1e293b",
                      color: "#4ade80",
                      border: "1px solid #22c55e",
                      padding: "3px 10px",
                      borderRadius: "999px",
                      fontSize: "0.75rem",
                      fontWeight: 600
                    }}>
                      {urlShot.sandbox_engine}
                    </span>
                    <button
                      type="button"
                      onClick={() => setUrlShot(null)}
                      style={{
                        background: "#334155",
                        color: "white",
                        border: "none",
                        borderRadius: "6px",
                        padding: "3px 8px",
                        cursor: "pointer",
                        fontSize: "0.75rem"
                      }}
                    >
                      Close
                    </button>
                  </div>
                </div>
                <div style={{ fontSize: "0.82rem", color: "#94a3b8", marginBottom: "10px", wordBreak: "break-all" }}>
                  Inspected URL: <strong>{urlShot.url}</strong> (Rendered remotely in cloud — isolated from local browser)
                </div>
                <img
                  src={urlShot.image_data_url}
                  alt="Cloud Sandbox URL Preview"
                  style={{
                    width: "100%",
                    maxHeight: "420px",
                    objectFit: "contain",
                    borderRadius: "8px",
                    border: "1px solid #475569",
                    background: "#ffffff"
                  }}
                />
              </div>
            )}

            {urlShot && !urlShot.available && (
              <div style={{
                marginTop: "16px",
                background: "#f1f5f9",
                border: "1px solid #cbd5e1",
                borderRadius: "8px",
                padding: "10px 14px",
                fontSize: "0.84rem",
                color: "#475569"
              }}>
                <strong>Cloud URL Preview:</strong> Could not capture screenshot for <code>{urlShot.url}</code> ({urlShot.reason}).
              </div>
            )}

            {/* ACTIVE CANARY TRACKING LINK BOX */}
            {traceData && (
              <div style={{
                marginTop: "18px",
                background: "#fffbeb",
                border: "1.5px solid #f59e0b",
                borderRadius: "10px",
                padding: "16px"
              }}>
                <div style={{ fontWeight: 700, color: "#92400e", marginBottom: "6px" }}>
                  Active Device & IP Canary Link (Token: {traceData.token}) — Auto-Monitoring Active
                </div>
                <p style={{ fontSize: "0.85rem", color: "#78350f", marginBottom: "10px" }}>
                  Open this URL in a browser tab (or send to target). Once clicked, IP, GPS coordinates (if permitted), device details, and map pin will automatically appear below.
                </p>
                <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
                  <input
                    type="text"
                    readOnly
                    value={traceData.tracking_url}
                    style={{
                      flex: 1,
                      minWidth: "240px",
                      padding: "8px 12px",
                      borderRadius: "6px",
                      border: "1px solid #d97706",
                      background: "white",
                      fontSize: "0.85rem"
                    }}
                  />
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard.writeText(traceData.tracking_url);
                      setCopiedLink(true);
                    }}
                    style={uniformButtonStyle}
                  >
                    {copiedLink ? "Copied!" : "Copy Link"}
                  </button>
                  <button
                    type="button"
                    onClick={checkTraceStatus}
                    style={uniformButtonStyle}
                  >
                    Refresh Now ({traceData.hits?.length || 0} Hits)
                  </button>
                </div>

                {latestHit && (
                  <div style={{
                    marginTop: "14px",
                    background: "white",
                    border: "1.5px solid #22c55e",
                    borderRadius: "8px",
                    padding: "14px"
                  }}>
                    <div style={{ fontWeight: 700, color: "#15803d", marginBottom: "6px", fontSize: "0.95rem" }}>
                      ✓ Location Captured ({latestHit.location?.accuracy_type || "IP Geolocation"})
                    </div>
                    <div style={{ fontSize: "0.88rem", color: "#0f172a" }}>
                      <strong>Live IP:</strong> {latestHit.ip} &nbsp;|&nbsp;
                      <strong>Location:</strong> {latestHit.location?.city}{latestHit.location?.region ? `, ${latestHit.location.region}` : ""}{latestHit.location?.country ? `, ${latestHit.location.country}` : ""} &nbsp;|&nbsp;
                      <strong>ISP:</strong> {latestHit.location?.isp}
                    </div>
                    {latestHit.location?.lat && latestHit.location?.lon && (
                      <div style={{ fontSize: "0.84rem", color: "#0f3d68", fontWeight: 600, marginTop: "4px" }}>
                        Coordinates: {latestHit.location.lat}, {latestHit.location.lon}
                      </div>
                    )}
                    <div style={{ fontSize: "0.82rem", color: "#475569", marginTop: "4px" }}>
                      <strong>Device / OS:</strong> {latestHit.device_user_agent}
                    </div>
                    {latestHit.location?.lat && latestHit.location?.lon && (
                      <iframe
                        title="Captured Target Map"
                        width="100%"
                        height="220"
                        style={{ border: "1px solid #cbd5e1", borderRadius: "8px", marginTop: "10px" }}
                        src={`https://www.openstreetmap.org/export/embed.html?bbox=${latestHit.location.lon - 0.05},${latestHit.location.lat - 0.05},${latestHit.location.lon + 0.05},${latestHit.location.lat + 0.05}&layer=mapnik&marker=${latestHit.location.lat},${latestHit.location.lon}`}
                      />
                    )}
                  </div>
                )}
              </div>
            )}

            {/* FULL ORIGINAL INPUT, REAL HEADER MAP & FORENSIC TABLE */}
            {showOriginalDetails && (
              <div style={{ marginTop: "22px" }}>
                <h3 style={{ fontSize: "1.05rem", color: "#0f3d68", marginBottom: "8px" }}>
                  Original Submitted Email Input
                </h3>
                <pre style={{
                  background: "#0f172a",
                  color: "#e2e8f0",
                  padding: "14px",
                  borderRadius: "8px",
                  fontSize: "0.82rem",
                  overflowX: "auto",
                  maxHeight: "220px",
                  marginBottom: "20px",
                  whiteSpace: "pre-wrap"
                }}>
                  {analysisData.original_input}
                </pre>

                {isRealHeaderTrace ? (
                  <div style={{
                    background: "white",
                    border: "1px solid #cbd5e1",
                    borderRadius: "10px",
                    padding: "16px",
                    marginBottom: "20px"
                  }}>
                    <h3 style={{ fontSize: "1.02rem", color: "#0f3d68", marginBottom: "8px" }}>
                      Originating IP & Network Location Trace
                    </h3>
                    <p style={{ fontSize: "0.9rem", color: "#1e293b", marginBottom: "6px" }}>
                      <strong>IP:</strong> {geo.ip} &nbsp;|&nbsp;
                      <strong>Location:</strong> {geo.city}, {geo.region}, {geo.country} &nbsp;|&nbsp;
                      <strong>ISP:</strong> {geo.isp} ({geo.asn})
                    </p>
                    <div style={{ fontSize: "0.82rem", color: "#475569", marginBottom: "10px" }}>
                      Trace Accuracy / Source: <strong>{geo.source_type}</strong>
                    </div>
                    <iframe
                      title="IP Geolocation Map"
                      width="100%"
                      height="220"
                      style={{ border: "1px solid #cbd5e1", borderRadius: "8px" }}
                      src={`https://www.openstreetmap.org/export/embed.html?bbox=${geo.longitude - 0.15},${geo.latitude - 0.15},${geo.longitude + 0.15},${geo.latitude + 0.15}&layer=mapnik&marker=${geo.latitude},${geo.longitude}`}
                    />
                  </div>
                ) : (
                  <div style={{
                    background: "#f1f5f9",
                    border: "1px solid #cbd5e1",
                    borderRadius: "8px",
                    padding: "12px 16px",
                    marginBottom: "20px",
                    fontSize: "0.88rem",
                    color: "#334155"
                  }}>
                    <strong>Location Trace Note:</strong> Direct sender IP headers were not present in this input (only mail server hosting IP was visible, so server map is hidden to prevent false location). Use <strong>Generate Active Location Trace Link</strong> above or the <strong>Sec 94 BNSS Trace Token</strong> in the table below.
                  </div>
                )}

                <h3 style={{ fontSize: "1.05rem", color: "#0f3d68", marginBottom: "10px" }}>
                  Complete Cyber Forensic Analysis Table
                </h3>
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
                          <td style={{ padding: "10px 14px", textAlign: "center" }}>
                            {renderStatusBadge(row)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

export default Dashboard;