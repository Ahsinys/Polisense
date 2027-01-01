// US-12 rules: three required amounts in Rs per month.
export const FIELDS = [
  { name: "income", label: "Monthly income", hint: "All household income", allowZero: false },
  { name: "transport", label: "Transport", hint: "Includes petrol for your own vehicle, fares and other transport", allowZero: true },
  { name: "food", label: "Food", hint: "Food and non-alcoholic drinks", allowZero: true },
];

export function parseAmount(text) {
  const clean = String(text ?? "").trim().replace(/,/g, "");
  return /^\d+(\.\d+)?$/.test(clean) ? Number(clean) : NaN;
}

export function validateExpenseForm(values) {
  const errors = {};
  for (const { name, label, allowZero } of FIELDS) {
    const raw = String(values[name] ?? "").trim();
    if (!raw) {
      errors[name] = `${label} is required`;
      continue;
    }
    const n = parseAmount(raw);
    if (!Number.isFinite(n) || (!allowZero && n === 0)) errors[name] = "Enter a valid amount";
  }
  return errors;
}
