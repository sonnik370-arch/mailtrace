import React from "react";
import {
    BrowserRouter,
    Routes,
    Route,
    Navigate
} from "react-router-dom";

import Login from "./Login";
import Dashboard from "./dashboard";
import ForgotPassword from "./ForgotPassword";
import ResetPassword from "./ResetPassword";

function ProtectedRoute({ children }) {
    const isAuthenticated = localStorage.getItem("isLoggedIn") === "true";
    return isAuthenticated ? children : <Navigate to="/" replace />;
}

function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/" element={<Login />} />

                <Route
                    path="/dashboard"
                    element={
                        <ProtectedRoute>
                            <Dashboard />
                        </ProtectedRoute>
                    }
                />

                <Route
                    path="/forgot-password"
                    element={<ForgotPassword />}
                />

                <Route
                    path="/reset-password"
                    element={<ResetPassword />}
                />
            </Routes>
        </BrowserRouter>
    );
}

export default App;