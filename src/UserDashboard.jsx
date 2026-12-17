import React, { useState } from "react";
import "./App.css";

function UserDashboard({ userEmail, onSignOut, onAddCase, userCases }) {
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [category, setCategory] = useState("Phishing Email");
  const [suspectDetail, setSuspectDetail] = useState("");
  const [description, setDescription] = useState("");
  const [submittedRef, setSubmittedRef] = useState(null);

  const uniformBtn = {
    padding: "8px 16px",
    background: "white",
    color: "#0f3d68",
    border: "1.5px solid #0f3d68",
    borderRadius: "8px",
    fontWeight: 600,
    fontSize: "0.88rem",
    cursor: "pointer",
    whiteSpace: "nowrap"
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!name.trim() || !phone.trim() || !description.trim()) return;

    const newCase = {
      id: `TN-CYB-2026-${Math.floor(100 + Math.random() * 900)}`,
      reporterName: name.trim(),
      reporterEmail: userEmail,
      phone: phone.trim(),
      category,
      suspectDetail: suspectDetail.trim() || "Not provided",
      description: description.trim(),
      status: "Pending Review",
      submittedAt: new Date().toLocaleString()
    };

    onAddCase(newCase);
    setSubmittedRef(newCase.id);
    setName("");
    setPhone("");
    setSuspectDetail("");
    setDescription("");
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        background: "#eef3f7",
        fontFamily: "Segoe UI, system-ui, sans-serif"
      }}
    >
      {/* Official Header with Centered Title */}
      <header
        className="official-header"
        style={{
          display: "grid",
          gridTemplateColumns: "1fr auto 1fr",
          alignItems: "center",
          gap: "16px",
          padding: "12px 32px"
        }}
      >
        <div
          className="official-logo-box"
          style={{ justifySelf: "start", width: "auto" }}
        >
          <img
            src="/images.png"
            alt="CyberSecurity Logo"
            className="official-logo-img"
          />
        </div>

        <div className="official-title-box" style={{ textAlign: "center" }}>
          <h1>GOVERNMENT OF TAMIL NADU</h1>
          <p>CITIZEN CYBER COMPLAINT PORTAL</p>
        </div>

        <div
          style={{
            justifySelf: "end",
            display: "flex",
            alignItems: "center",
            gap: "12px"
          }}
        >
          <span
            style={{ fontSize: "0.82rem", color: "#475569", fontWeight: 600 }}
          >
            {userEmail}
          </span>
          <button type="button" onClick={onSignOut} style={uniformBtn}>
            Sign Out
          </button>
        </div>
      </header>

      <main
        style={{ maxWidth: "820px", margin: "28px auto", padding: "0 16px" }}
      >
        {/* Raise a Case Form */}
        <div
          style={{
            background: "white",
            borderRadius: "12px",
            border: "1px solid #cbd5e1",
            padding: "26px",
            marginBottom: "24px",
            boxShadow: "0 4px 12px rgba(15,23,42,0.05)"
          }}
        >
          <h2
            style={{
              margin: "0 0 6px",
              color: "#0f3d68",
              fontSize: "1.25rem"
            }}
          >
            Raise a Cybercrime Complaint
          </h2>
          <p
            style={{
              margin: "0 0 20px",
              fontSize: "0.88rem",
              color: "#64748b"
            }}
          >
            Submit suspicious email, SMS, or phishing URL details directly to
            the Department of Cybersecurity Officers.
          </p>

          {submittedRef && (
            <div
              style={{
                background: "#dcfce7",
                border: "1.5px solid #22c55e",
                color: "#15803d",
                padding: "12px 16px",
                borderRadius: "8px",
                marginBottom: "18px",
                fontSize: "0.9rem",
                fontWeight: 600
              }}
            >
              ✓ Complaint submitted successfully! Your Reference ID is{" "}
              <strong>{submittedRef}</strong>. Officers can now view it in their
              portal.
            </div>
          )}

          <form
            onSubmit={handleSubmit}
            style={{ display: "flex", flexDirection: "column", gap: "14px" }}
          >
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr",
                gap: "14px"
              }}
            >
              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "0.82rem",
                    fontWeight: 600,
                    color: "#334155",
                    marginBottom: "5px"
                  }}
                >
                  Full Name *
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Enter your name"
                  className="login-input"
                />
              </div>
              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "0.82rem",
                    fontWeight: 600,
                    color: "#334155",
                    marginBottom: "5px"
                  }}
                >
                  Phone Number *
                </label>
                <input
                  type="tel"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="10-digit mobile number"
                  className="login-input"
                />
              </div>
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr",
                gap: "14px"
              }}
            >
              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "0.82rem",
                    fontWeight: 600,
                    color: "#334155",
                    marginBottom: "5px"
                  }}
                >
                  Incident Category
                </label>
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="login-input"
                  style={{ background: "#ebf2ff" }}
                >
                  <option>Phishing Email</option>
                  <option>Suspicious URL / Fake Website</option>
                  <option>Financial / UPI Fraud</option>
                  <option>Impersonation / Scam Message</option>
                </select>
              </div>
              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "0.82rem",
                    fontWeight: 600,
                    color: "#334155",
                    marginBottom: "5px"
                  }}
                >
                  Suspicious Email / URL (if any)
                </label>
                <input
                  type="text"
                  value={suspectDetail}
                  onChange={(e) => setSuspectDetail(e.target.value)}
                  placeholder="e.g., scam@example.com or https://..."
                  className="login-input"
                />
              </div>
            </div>

            <div>
              <label
                style={{
                  display: "block",
                  fontSize: "0.82rem",
                  fontWeight: 600,
                  color: "#334155",
                  marginBottom: "5px"
                }}
              >
                Complaint Description *
              </label>
              <textarea
                required
                rows="4"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe what happened in detail..."
                className="login-input"
                style={{ resize: "vertical" }}
              />
            </div>

            <div>
              <button
                type="submit"
                style={{
                  ...uniformBtn,
                  background: "#0d745a",
                  color: "white",
                  borderColor: "#0d745a",
                  padding: "11px 22px"
                }}
              >
                Submit Complaint
              </button>
            </div>
          </form>
        </div>

        {/* User's Submitted Cases List */}
        <div
          style={{
            background: "white",
            borderRadius: "12px",
            border: "1px solid #cbd5e1",
            padding: "22px"
          }}
        >
          <h3
            style={{
              margin: "0 0 14px",
              color: "#0f3d68",
              fontSize: "1.05rem"
            }}
          >
            Your Submitted Cases ({userCases.length})
          </h3>
          {userCases.length === 0 ? (
            <p style={{ color: "#64748b", fontSize: "0.88rem", margin: 0 }}>
              You have not raised any complaints yet.
            </p>
          ) : (
            <div
              style={{ display: "flex", flexDirection: "column", gap: "10px" }}
            >
              {userCases.map((c) => (
                <div
                  key={c.id}
                  style={{
                    border: "1px solid #e2e8f0",
                    borderRadius: "8px",
                    padding: "12px 14px",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: "8px"
                  }}
                >
                  <div>
                    <div
                      style={{
                        fontWeight: 700,
                        color: "#0f3d68",
                        fontSize: "0.92rem"
                      }}
                    >
                      {c.id} — {c.category}
                    </div>
                    <div
                      style={{
                        fontSize: "0.82rem",
                        color: "#475569",
                        marginTop: "2px"
                      }}
                    >
                      {c.suspectDetail}
                    </div>
                    <div
                      style={{
                        fontSize: "0.75rem",
                        color: "#94a3b8",
                        marginTop: "2px"
                      }}
                    >
                      {c.submittedAt}
                    </div>
                  </div>
                  <span
                    style={{
                      background: "#fef3c7",
                      color: "#b45309",
                      padding: "4px 10px",
                      borderRadius: "999px",
                      fontSize: "0.76rem",
                      fontWeight: 700
                    }}
                  >
                    {c.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default UserDashboard;