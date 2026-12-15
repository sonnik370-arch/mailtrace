import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import "./App.css";

function ForgotPassword() {
    const [email, setEmail] = useState("");
    const [message, setMessage] = useState("");
    const navigate = useNavigate();

    const handleSubmit = (e) => {
        e.preventDefault();
        setMessage("Reset link verified! Redirecting to reset password...");
        setTimeout(() => navigate("/reset-password"), 1500);
    };

    return (
        <div className="auth-page">
            <div className="auth-card">
                <h2>Forgot Password</h2>
                <p>Enter your official email address to reset your password.</p>

                {message && <div className="success-message">{message}</div>}

                <form onSubmit={handleSubmit}>
                    <input
                        type="email"
                        className="form-control"
                        placeholder="Enter Official Email address"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        required
                    />

                    <button type="submit" className="btn-login">
                        Continue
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

export default ForgotPassword;