import { describe, expect, it } from "vitest";
import { CAMERA_ID_PATTERN, toCameraId } from "../src/utils/cameraId";

describe("toCameraId", () => {
  it("makes a valid id from a name", () => {
    expect(toCameraId("Living Room")).toBe("living-room");
    expect(toCameraId("  Kitchen #2! ")).toBe("kitchen-2");
  });

  it("limits the length to 32 characters without a trailing dash", () => {
    const id = toCameraId("a".repeat(31) + " b");
    expect(id.length).toBeLessThanOrEqual(32);
    expect(id.endsWith("-")).toBe(false);
  });

  it("returns an empty id when nothing usable is left", () => {
    expect(toCameraId("Кухня")).toBe("");
  });

  it("matches the Backend id rule", () => {
    expect(CAMERA_ID_PATTERN.test("cam-1_a")).toBe(true);
    expect(CAMERA_ID_PATTERN.test("Cam")).toBe(false);
    expect(CAMERA_ID_PATTERN.test("")).toBe(false);
  });
});
