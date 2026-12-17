import React, { useState, useEffect, useCallback } from "react";
import Login from "./Login";
import Dashboard from "./dashboard";
import UserDashboard from "./UserDashboard";

const API_BASE = "http://localhost:5000/api";
const STORAGE_KEY = "mailtrace_citizen_cases";

const loadLocalCases = () => {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    return saved ? JSON.parse(saved) : [];
  } catch {
    return [];
  }
};

const saveLocalCases = (data) => {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  } catch {
    // Ignore storage quota errors
  }
};

function App() {
  const [session, setSession] = useState(null); // { role: "officer" | "user", email }
  const [cases, setCases] = useState(loadLocalCases);

  const fetchCases = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/cases`);
      if (!res.ok) return;
      const data = await res.json();
      if (Array.isArray(data)) {
        setCases(data);
        saveLocalCases(data);
      }
    } catch {
      // Keep existing local state if backend is offline
    }
  }, []);

  // Keep localStorage synced whenever cases change
  useEffect(() => {
    saveLocalCases(cases);
  }, [cases]);

  // Initial load + auto-refresh every 10s
  useEffect(() => {
    fetchCases();
    const interval = setInterval(fetchCases, 10000);
    return () => clearInterval(interval);
  }, [fetchCases]);

  const handleAddCase = async (newCase) => {
    const fallbackCase = {
      ...newCase,
      id: `TN-CYB-2026-${Math.floor(100 + Math.random() * 900)}`,
      status: "Pending Review",
      submittedAt: new Date().toLocaleString()
    };

    try {
      const res = await fetch(`${API_BASE}/cases`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newCase)
      });

      if (res.ok) {
        const saved = await res.json();
        setCases((prev) => [saved, ...prev.filter((c) => c.id !== saved.id)]);
        return saved;
      }
    } catch {
      // Fall through to local fallback below
    }

    // Fallback when backend is offline or returns non-OK (e.g., 404/500)
    setCases((prev) => [fallbackCase, ...prev]);
    return fallbackCase;
  };

  const handleUpdateCaseStatus = async (caseId, newStatus) => {
    setCases((prev) =>
      prev.map((c) => (c.id === caseId ? { ...c, status: newStatus } : c))
    );

    try {
      await fetch(`${API_BASE}/cases/${caseId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus })
      });
    } catch {
      // Local state + localStorage already updated
    }
  };

  if (!session) {
    return <Login onLoginSuccess={(data) => setSession(data)} />;
  }

  if (session.role === "user") {
    const currentEmail = (session.email || "").trim().toLowerCase();
    return (
      <UserDashboard
        userEmail={session.email}
        onSignOut={() => setSession(null)}
        onAddCase={handleAddCase}
        userCases={cases.filter(
          (c) => (c.reporterEmail || "").trim().toLowerCase() === currentEmail
        )}
      />
    );
  }

  return (
    <Dashboard
      userEmail={session.email}
      onSignOut={() => setSession(null)}
      citizenCases={cases}
      onUpdateCaseStatus={handleUpdateCaseStatus}
      onRefreshCases={fetchCases}
    />
  );
}

export default App;