import { act, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { json, makeCamera, mockFetch, renderApp } from "./helpers";

const POLL_MS = 10_000;
const health = { "GET /api/v1/health": () => json({ status: "ok" }) };
const online = {
  ...makeCamera("hall", "Hallway"),
  online: true,
  last_seen_at: "2026-12-24T10:00:00Z",
};

const advance = (ms: number) =>
  act(() => vi.advanceTimersByTimeAsync(ms).then(() => undefined));

beforeEach(() => vi.useFakeTimers());
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("camera status", () => {
  it("shows online, offline and never connected cameras", async () => {
    mockFetch({
      ...health,
      "GET /api/v1/cameras": () =>
        json([
          online,
          { ...online, id: "yard", name: "Yard", online: false },
          makeCamera("attic", "Attic"),
        ]),
    });
    renderApp("/settings");
    await advance(0);

    expect(screen.getByText("Online")).toBeInTheDocument();
    expect(screen.getByText(/Offline, last seen/)).toHaveTextContent("2026");
    expect(screen.getByText("Never connected")).toBeInTheDocument();
  });

  it("updates the dashboard without a page reload", async () => {
    let cameras = [online];
    mockFetch({ ...health, "GET /api/v1/cameras": () => json(cameras) });
    renderApp();
    await advance(0);
    expect(screen.getByText("1 of 1 online")).toBeInTheDocument();

    cameras = [{ ...online, online: false }];
    await advance(POLL_MS);

    expect(screen.getByText("0 of 1 online")).toBeInTheDocument();
    expect(screen.getByText(/Offline, last seen/)).toBeInTheDocument();
  });

  it("keeps the video but not the status when an update fails", async () => {
    let fail = false;
    mockFetch({
      ...health,
      "GET /api/v1/cameras": () =>
        fail ? json({ detail: "broken" }, 500) : json([online]),
    });
    renderApp();
    await advance(0);
    const frame = screen.getByTitle("Live view of Hallway");

    fail = true;
    await advance(POLL_MS);

    expect(screen.getByTitle("Live view of Hallway")).toBe(frame);
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText("Status unknown")).toBeInTheDocument();
    expect(screen.queryByText("1 of 1 online")).not.toBeInTheDocument();

    fail = false;
    await advance(POLL_MS);

    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByText("1 of 1 online")).toBeInTheDocument();
  });
});
