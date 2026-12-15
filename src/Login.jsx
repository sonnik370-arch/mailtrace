import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import "./App.css";

function Login() {
    const navigate = useNavigate();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [errorMessage, setErrorMessage] = useState("");
    const [loading, setLoading] = useState(false);

    const handleLogin = (e) => {
        e.preventDefault();
        setErrorMessage("");

        if (!email.trim() || !password.trim()) {
            setErrorMessage("Please enter both email and password.");
            return;
        }

        setLoading(true);

        setTimeout(() => {
            localStorage.setItem("isLoggedIn", "true");
            localStorage.setItem("userEmail", email);
            setLoading(false);
            navigate("/dashboard");
        }, 400);
    };

    return (
        <div className="login-page">
            <header className="gov-header">
                <img
                    src="/images.png"
                    alt="Cyber Intelligence Logo"
                    className="gov-logo"
                />

                <div className="gov-title-block">
                    <h1>GOVERNMENT OF TAMIL NADU</h1>
                    <h2>DEPARTMENT OF CYBERSECURITY</h2>
                </div>
            </header>

            <main className="main-wrapper">
                <div className="login-card">
                    <div className="notice-box">
                        <div className="notice-header">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="#1e88e5">
                                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z"/>
                            </svg>
                            <span>Before you sign in</span>
                        </div>

                        <p className="notice-text">
                            Use your credentials only on this official
                            Department of Cybersecurity portal.
                            Do not share your password or enter it
                            on unauthorized sites.
                        </p>

                        <p className="notice-text-tamil">
                            அதிகாரபூர்வமான இந்த இணையதளத்தில் மட்டும்
                            கடவுச்சொல்லை பயன்படுத்தவும்.
                            கடவுச்சொல்லை பகிர வேண்டாம்.
                        </p>
                    </div>

                    <div className="login-header">
                        <svg className="portal-icon" viewBox="0 0 512 512">
                            <path d="M256 0c4.6 0 9.2 1 13.4 2.9L457.7 82.8c22 9.3 38.4 31 38.3 57.2c-.5 99.2-41.3 280.7-213.6 363.2c-16.7 8-36.1 8-52.8 0C57.3 420.7 16.5 239.2 16 140c-.1-26.2 16.3-47.9 38.3-57.2L242.7 2.9C246.8 1 251.4 0 256 0zm0 160c-26.5 0-48 21.5-48 48v32h-8c-13.3 0-24 10.7-24 24v80c0 13.3 10.7 24 24 24h112c13.3 0 24-10.7 24-24v-80c0-13.3-10.7-24-24-24h-8v-32c0-26.5-21.5-48-48-48zm-16 48c0-8.8 7.2-16 16-16s16 7.2 16 16v32h-32v-32z"/>
                        </svg>
                        <h3>Official Portal Login</h3>
                    </div>

                    {errorMessage && (
                        <div className="alert-error">{errorMessage}</div>
                    )}

                    <form onSubmit={handleLogin} autoComplete="off">
                        <div className="form-group">
                            <input
                                type="email"
                                className="form-control"
                                placeholder="Enter Official Email address"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                required
                            />
                        </div>

                        <div className="form-group">
                            <input
                                type="password"
                                className="form-control"
                                placeholder="Password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                required
                            />
                        </div>

                        <button
                            type="submit"
                            className="btn-login"
                            disabled={loading}
                        >
                            {loading ? "Signing in..." : "Login"}
                        </button>
                    </form>

                    <div className="forgot-link-wrapper">
                        <Link to="/forgot-password" className="forgot-link">
                            Forgot password
                        </Link>
                    </div>
                </div>
            </main>
        </div>
    );
}

export default Login;