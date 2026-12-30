import { useEffect, useState } from "react";
import LoginForm from "./LoginForm.jsx";
import { currentSession, logout } from "./api";

export default function App() {
  const [csrf, setCsrf] = useState(null);
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    currentSession()
      .then(setCsrf)
      .catch(() => {})
      .finally(() => setChecking(false));
  }, []);

  async function handleLogout() {
    setError("");
    try {
      if (await logout(csrf)) setCsrf(null);
      else setError("Could not log out. Please refresh and try again.");
    } catch {
      setError("Cannot reach the server. Please try again.");
    }
  }

  if (checking) return null;

  return (
    <>
      <header className="topbar">PoliSense</header>
      <main>
        {csrf ? (
          <section className="card">
            <h1>Admin panel</h1>
            <p>You are logged in.</p>
            {error && <p role="alert">{error}</p>}
            <button type="button" className="primary" onClick={handleLogout}>Logout</button>
          </section>
        ) : (
          <LoginForm onLoggedIn={setCsrf} />
        )}
      </main>
    </>
  );
}
