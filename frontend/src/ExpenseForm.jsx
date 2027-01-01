import { useState } from "react";
import { FIELDS, parseAmount, validateExpenseForm } from "./validateExpenseForm";

// US-12 / POLI-20. Figma frames: "US-12 Expense Profile" and "US-12b Expense Profile Error".
const TITLES = { income: "Monthly income", transport: "Transport expense", food: "Food expense" };
const EXAMPLES = { income: "e.g. 60000", transport: "e.g. 8000", food: "e.g. 20000" };
const STEPS = ["Headline", "Your expenses", "Results"];

// Values stay in the browser. They are never sent or logged.
export default function ExpenseForm({ values, onChange, onSubmit }) {
  const [errors, setErrors] = useState({});
  const [source, setSource] = useState("");
  const [message, setMessage] = useState("");

  async function useAverage() {
    setMessage("");
    try {
      const res = await fetch("/api/defaults");
      if (!res.ok) throw new Error();
      const d = await res.json();
      onChange({
        income: String(Math.round(d.receipts_rs)),
        transport: String(Math.round(d.transport_rs)),
        food: String(Math.round(d.food_rs)),
      });
      setSource(`${d.survey}, ${d.area}, ${d.unit}. You can edit these values.`);
      setErrors({});
    } catch {
      setMessage("Could not load the averages. You can type your own amounts.");
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    const found = validateExpenseForm(values);
    setErrors(found);
    setMessage("");
    if (Object.keys(found).length) return;
    onSubmit?.({
      income: parseAmount(values.income),
      transport: parseAmount(values.transport),
      food: parseAmount(values.food),
    });
    setMessage("Saved for this visit.");
  }

  return (
    <div className="expense-page">
      <ol className="steps">
        {STEPS.map((step, i) => (
          <li key={step} aria-current={i === 1 ? "step" : undefined}>
            <span>{i + 1}</span>{step}
          </li>
        ))}
      </ol>
      <h1>Your monthly expenses</h1>
      <form onSubmit={handleSubmit} noValidate aria-label="Your expenses">
        <div className="panel">
          <button type="button" className="average" onClick={useAverage}>Use average household</button>
          <div className="fields">
            {FIELDS.map(({ name, hint }) => (
              <div className="field" key={name}>
                <label htmlFor={name}>{TITLES[name]}</label>
                <div className="money">
                  <span aria-hidden="true">Rs</span>
                  <input id={name} inputMode="numeric" placeholder={EXAMPLES[name]} value={values[name]}
                         aria-describedby={`${name}-hint`} aria-invalid={Boolean(errors[name])}
                         onChange={(e) => onChange({ ...values, [name]: e.target.value })} />
                </div>
                <small id={`${name}-hint`}>{hint}</small>
                {errors[name] && <p role="alert">{errors[name]}</p>}
              </div>
            ))}
          </div>
          {source && <small>{source}</small>}
        </div>
        <button type="submit" className="primary">Calculate my impact</button>
        {message && <p role="status">{message}</p>}
        <button type="button" className="back" onClick={() => window.history.back()}>Back</button>
        <p className="privacy">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" />
          </svg>
          Your numbers stay on this screen and are never stored on our server.
        </p>
      </form>
    </div>
  );
}
