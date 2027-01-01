import { describe, expect, it } from "vitest";
import { validateExpenseForm } from "./validateExpenseForm";

const ok = { income: "60000", transport: "5000", food: "12000" };

describe("validateExpenseForm", () => {
  it("accepts valid values, commas and zero transport", () => {
    expect(validateExpenseForm(ok)).toEqual({});
    expect(validateExpenseForm({ ...ok, income: "60,000", transport: "0" })).toEqual({});
  });
  it.each(["-500", "abc", "0"])("rejects income %s", (income) => {
    expect(validateExpenseForm({ ...ok, income }).income).toBe("Enter a valid amount");
  });
  it("names the empty field", () => {
    expect(validateExpenseForm({ ...ok, food: "" }).food).toBe("Food is required");
  });
  it("accepts a decimal amount", () => {
    expect(validateExpenseForm({ ...ok, income: "1500.50" })).toEqual({});
  });
  it("treats an amount with only spaces as empty", () => {
    expect(validateExpenseForm({ ...ok, transport: "   " })).toEqual({ transport: "Transport is required" });
  });
});