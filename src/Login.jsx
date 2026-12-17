import React, { useState } from "react";
import "./App.css";

function Login({ onLoginSuccess }) {
  const [role, setRole] = useState("officer"); // "officer" | "user"
  const [email, setEmail] = useState("sonnik370@gmail.com");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!email.trim() || !password.trim()) {
      setError("Please enter both email and password.");
      return;
    }
    setError("");
    if (onLoginSuccess) {
      onLoginSuccess({ role, email: email.trim() });
    }
  };

  return (
    <div className="login-page-wrapper">
      {/* Official White Header with Logo from public/images.png */}
      <header className="official-header">
        <div className="official-logo-box">
          <img src="/images.png" alt="CyberSecurity Logo" className="official-logo-img" />
        </div>
        <div className="official-title-box">
          <h1>GOVERNMENT OF TAMIL NADU</h1>
          <p>DEPARTMENT OF CYBERSECURITY</p>
        </div>
        <div className="official-header-spacer" />
      </header>

      {/* Main Centered Login Card */}
      <main className="login-main-area">
        <div className="login-card">
          {/* Bilingual Security Notice Box */}
          <div className="security-notice-box">
            <div className="notice-header">
              <span className="notice-info-icon">i</span>
              <strong>Before you sign in</strong>
            </div>
            <p className="notice-text-en">
              Use your credentials only on this official Department of Cybersecurity portal. Do not share your password or enter it on unauthorized sites.
            </p>
            <p className="notice-text-ta">
              அதிகாரபூர்வமான இந்த இணையதளத்தில் மட்டும் கடவுச்சொல்லை பயன்படுத்தவும். கடவுச்சொல்லை பகிர வேண்டாம்.
            </p>
          </div>

          {/* Emerald Shield-Padlock Icon */}
          <div className="shield-lock-wrap">
            <svg width="42" height="42" viewBox="0 0 24 24" fill="#0d745a" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2L4 5.5V11.5C4 16.75 7.41 21.63 12 23C16.59 21.63 20 16.75 20 11.5V5.5L12 2Z" />
              <path
                d="M12 9.25C10.9 9.25 10 10.15 10 11.25V12.5H9.5C9.22 12.5 9 12.72 9 13V16.5C9 16.78 9.22 17 9.5 17H14.5C14.78 17 15 16.78 15 16.5V13C15 12.72 14.78 12.5 14.5 12.5H14V11.25C14 10.15 13.1 9.25 12 9.25ZM11.15 11.25C11.15 10.78 11.53 10.4 12 10.4C12.47 10.4 12.85 10.78 12.85 11.25V12.5H11.15V11.25Z"
                fill="#FFFFFF"
              />
            </svg>
          </div>

          <h2 className="login-card-title">Official Portal Login</h2>

          {/* Role Toggle: Officer vs Citizen/User */}
          <div className="role-toggle-group">
            <button
              type="button"
              className={`role-toggle-btn ${role === "officer" ? "active" : ""}`}
              onClick={() => setRole("officer")}
            >
              Cybersecurity Officer
            </button>
            <button
              type="button"
              className={`role-toggle-btn ${role === "user" ? "active" : ""}`}
              onClick={() => setRole("user")}
            >
              Citizen / User
            </button>
          </div>

          <form onSubmit={handleSubmit} className="login-form">
            <input
              type="email"
              className="login-input"
              placeholder={role === "officer" ? "officer@tn.gov.in" : "Enter your email"}
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setError("");
              }}
              required
            />

            <input
              type="password"
              className="login-input"
              placeholder="Enter password"
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                setError("");
              }}
              required
            />

            {error && <div className="login-error-msg">{error}</div>}

            <button type="submit" className="login-submit-btn">
              {role === "officer" ? "Login" : "Login & Raise Case"}
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}

export default Login;