// Calls to the admin API (see backend/auth.py).

// Returns the CSRF token when a session is already open (for example after a page refresh).
export async function currentSession() {
  const res = await fetch("/api/admin/me", { credentials: "include" });
  if (!res.ok) return null;
  return (await res.json()).csrf;
}

// Logout changes state, so it must send the CSRF token.
export async function logout(csrf) {
  const res = await fetch("/api/admin/logout", {
    method: "POST",
    credentials: "include",
    headers: { "X-CSRF-Token": csrf },
  });
  // 401 means the session already expired, so the admin is logged out anyway.
  return res.ok || res.status === 401;
}
