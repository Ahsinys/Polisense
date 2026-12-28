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
    <form onSubmit={handleSubmit} noValidate aria-label="Admin login">
      <h1>Admin login</h1>

      <label htmlFor="email">Email</label>
      <input id="email" type="email" placeholder="Enter Email" value={email}
             onChange={(e) => setEmail(e.target.value)} />
      {errors.email && <p role="alert">{errors.email}</p>}

      <label htmlFor="password">Password</label>
      <input id="password" type={showPassword ? "text" : "password"} placeholder="Enter Password"
             value={password} onChange={(e) => setPassword(e.target.value)} />
      <button type="button" onClick={() => setShowPassword((s) => !s)}
              aria-label={showPassword ? "Hide password" : "Show password"}>
        {showPassword ? "Hide" : "Show"}
      </button>
      {errors.password && <p role="alert">{errors.password}</p>}

      {serverError && <p role="alert">{serverError}</p>}
      <button type="submit" disabled={busy}>{busy ? "Signing in..." : "Login"}</button>
    </form>
  );
}
