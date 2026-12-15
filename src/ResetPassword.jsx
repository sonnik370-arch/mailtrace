import React, { useState } from "react";
import { useSearchParams, Link, useNavigate } from "react-router-dom";
import "./App.css";

const API = "http://localhost:5000/api/auth";

function ResetPassword() {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const token = searchParams.get("token");

    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [message, setMessage] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setMessage("");
        setError("");

        if (password !== confirmPassword) {
            setError("Passwords do not match.");
            return;
        }

        setLoading(true);

        try {
            const response = await fetch(`${API}/reset-password`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ token, password })
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.message || "Password reset failed.");
            }

            setMessage("Password reset successful! Redirecting to login...");
            setTimeout(() => navigate("/"), 2000);
        } catch (err) {
            setError(err.message || "Backend connection failed.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="auth-page">
            <div className="auth-card">
                <h2>Reset Password</h2>
                <p>Enter your new password below.</p>

                {error && <div className="alert-error">{error}</div>}
                {message && <div className="success-message">{message}</div>}

                <form onSubmit={handleSubmit}>
                    <input
                        type="password"
                        className="form-control"
                        placeholder="New Password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                    />

                    <input
                        type="password"
                        className="form-control"
                        placeholder="Confirm New Password"
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        required
                    />

                    <button type="submit" className="btn-login" disabled={loading}>
                        {loading ? "Updating..." : "Reset Password"}
                    </button>
                </form>

                <div className="forgot-link-wrapper">
                    <Link to="/" className="forgot-link">
                        Back to Login
                    </Link>
                </div>
            </div>
        </div>
    );
}

export default ResetPassword;