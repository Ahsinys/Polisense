import { useEffect, useState } from "react";
import LoginForm from "./LoginForm.jsx";
import ExpenseForm from "./ExpenseForm.jsx";
import { currentSession, logout } from "./api";

export default function App() {
  const [csrf, setCsrf] = useState(null);
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState("");
  const [profile, setProfile] = useState({ income: "", transport: "", food: "" });
  const isAdmin = window.location.pathname.startsWith("/admin");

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

  let page = <ExpenseForm values={profile} onChange={setProfile} />;
  if (isAdmin) {
    if (checking) return null;
    page = csrf ? (
      <section className="card">
        <h1>Admin panel</h1>
        <p>You are logged in.</p>
        {error && <p role="alert">{error}</p>}
        <button type="button" className="primary" onClick={handleLogout}>Logout</button>
      </section>
    ) : (
      <LoginForm onLoggedIn={setCsrf} />
    );
  }

  return (
    <>
      <header className="topbar">
        PoliSense
        {!isAdmin && <nav><a href="/">Home</a><span>Trends</span></nav>}
      </header>
      <main>{page}</main>
    </>
  );
}
