import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, deleteCamera, listCameras } from "../src/services/api";
import { setAdminToken } from "../src/services/auth";
import { json, mockFetch } from "./helpers";

afterEach(() => vi.unstubAllGlobals());

describe("api client", () => {
  it("sends the admin token as a bearer header", async () => {
    setAdminToken("secret-token");
    const calls = mockFetch({ "GET /api/v1/cameras": () => json([]) });
    await listCameras();
    expect(calls[0].headers.get("Authorization")).toBe("Bearer secret-token");
  });

  it("sends no Authorization header without a token", async () => {
    const calls = mockFetch({ "GET /api/v1/cameras": () => json([]) });
    await listCameras();
    expect(calls[0].headers.has("Authorization")).toBe(false);
  });

  it("turns an error response into an ApiError with the server detail", async () => {
    mockFetch({
      "GET /api/v1/cameras": () =>
        json({ detail: "Invalid or missing token" }, 401),
    });
    await expect(listCameras()).rejects.toMatchObject({
      status: 401,
      message: "Invalid or missing token",
    });
  });

  it("reports an unreachable server as status 0", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("network down")),
    );
    const error = await listCameras().catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(0);
  });

  it("handles 204 responses and encodes the camera id", async () => {
    const calls = mockFetch({
      "DELETE /api/v1/cameras/a%2Fb": () => new Response(null, { status: 204 }),
    });
    await expect(deleteCamera("a/b")).resolves.toBeUndefined();
    expect(calls[0].method).toBe("DELETE");
  });
});
