import { describe, it, expect } from "vitest";
import { validateLogin } from "./validateLogin";

describe("validateLogin", () => {
  it("accepts a valid email and a password", () => {
    expect(validateLogin({ email: "admin@polisense.pk", password: "Admin@1234" })).toEqual({});
  });
  it("requires both fields", () => {
    expect(validateLogin({ email: "", password: "" })).toEqual({
      email: "Email is required",
      password: "Password is required",
    });
  });
  it("treats spaces-only email as missing", () => {
    expect(validateLogin({ email: "   ", password: "x" }).email).toBe("Email is required");
  });
  it("rejects a badly formed email", () => {
    expect(validateLogin({ email: "not-an-email", password: "x" }).email).toBe("Enter a valid email");
  });
});
