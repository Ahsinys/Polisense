import { afterEach, describe, expect, it, vi } from "vitest";
import { currentSession, logout } from "./api";

afterEach(() => vi.unstubAllGlobals());

describe("admin api", () => {
  it("sends the CSRF token on logout", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200 });
    vi.stubGlobal("fetch", fetchMock);
    expect(await logout("abc")).toBe(true);
    expect(fetchMock.mock.calls[0][1].headers["X-CSRF-Token"]).toBe("abc");
  });

  it("returns no session when the server says 401", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 401 }));
    expect(await currentSession()).toBeNull();
  });
});
