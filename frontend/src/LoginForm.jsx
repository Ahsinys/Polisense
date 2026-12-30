import { useState } from "react";
import { validateLogin } from "./validateLogin";

// US-16 / POLI-24: admin login screen. Match the Figma frame "US-16 Admin Login".
// Backend: POST /api/admin/login  ->  200 {ok, csrf}  or  401 {error}
export default function LoginForm({ onLoggedIn }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setServerError("");
    const found = validateLogin({ email, password });
    setErrors(found);
    if (Object.keys(found).length) return;

    setBusy(true);
    try {
      const res = await fetch("/api/admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email: email.trim(), password }),
      });
      const data = await res.json();
      if (!res.ok) setServerError(data.error || "Something went wrong. Please try again.");
      else onLoggedIn?.(data.csrf);
    } catch {
      setServerError("Cannot reach the server. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card" onSubmit={handleSubmit} noValidate aria-label="Admin login">
      <h1>Admin sign in</h1>
      <p className="subtitle">Authorised team members only</p>

      <label htmlFor="email">Email</label>
      <input id="email" type="email" placeholder="Enter Email" autoComplete="username" required
             value={email} onChange={(e) => setEmail(e.target.value)} />
      {errors.email && <p role="alert">{errors.email}</p>}

      <label htmlFor="password">Password</label>
      <div className="password-field">
        <input id="password" type={showPassword ? "text" : "password"} placeholder="Enter Password"
               autoComplete="current-password" required aria-describedby="password-hint"
               value={password} onChange={(e) => setPassword(e.target.value)} />
        <button type="button" className="eye" onClick={() => setShowPassword((v) => !v)}
                aria-label={showPassword ? "Hide password" : "Show password"}>
          <EyeIcon off={showPassword} />
        </button>
      </div>
      <p id="password-hint" className="hint">
        8-20 characters with uppercase, lowercase, a number and a special character.
      </p>
      {errors.password && <p role="alert">{errors.password}</p>}

      {serverError && <p role="alert">{serverError}</p>}
      <button type="submit" className="primary" disabled={busy}>{busy ? "Signing in..." : "Login"}</button>
    </form>
  );
}

function EyeIcon({ off }) {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
      <circle cx="12" cy="12" r="3" />
      {off && <path d="M4 4l16 16" />}
    </svg>
  );
}
