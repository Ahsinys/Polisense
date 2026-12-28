// US-16 / POLI-24: client-side checks for the admin login form.
// Server-side checks in backend/auth.py are the real protection; this only gives quick feedback.

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function validateLogin({ email = "", password = "" }) {
  const errors = {};
  if (!email.trim()) errors.email = "Email is required";
  else if (!EMAIL_RE.test(email.trim())) errors.email = "Enter a valid email";
  if (!password) errors.password = "Password is required";
  return errors; // {} means valid
}
