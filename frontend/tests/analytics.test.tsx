import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { axisTicks } from "../src/features/analytics/scale";
import type { EventStats } from "../src/types/stats";
import { json, makeCamera, mockFetch, renderApp } from "./helpers";

const ZONE = "Europe/Kyiv";
const url = (days: number, camera = "") =>
  `GET /api/v1/events/stats?days=${days}&tz=Europe%2FKyiv${camera}`;
const base = {
  "GET /api/v1/health": () => json({ status: "ok" }),
  "GET /api/v1/cameras": () =>
    json([makeCamera("hall", "Hallway"), makeCamera("yard", "Yard")]),
  "GET /api/v1/pets": () =>
    json([{ id: 1, name: "Юзик", created_at: "", photo_updated_at: null }]),
};

function makeStats(days: number, cat = 0, retention = 90): EventStats {
  const stats: EventStats = {
    days: Array.from({ length: days }, (_, index) => ({
      date: new Date(Date.UTC(2026, 11, 25 - (days - 1 - index)))
        .toISOString()
        .slice(0, 10),
      motion: 0,
      cat: 0,
    })),
    hours: Array.from({ length: 24 }, () => ({ motion: 0, cat: 0 })),
    retention_days: retention,
  };
  stats.days[days - 1].cat = cat;
  stats.hours[18].cat = cat;
  return stats;
}

beforeEach(() => {
  const options = Intl.DateTimeFormat().resolvedOptions();
  vi.spyOn(Intl.DateTimeFormat.prototype, "resolvedOptions").mockReturnValue({
    ...options,
    timeZone: ZONE,
  });
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const figure = (label: string) =>
  screen.getByText(label, { selector: "dt" }).nextElementSibling;

describe("analytics", () => {
  it("shows figures, charts and the same numbers as tables", async () => {
    mockFetch({ ...base, [url(7)]: () => json(makeStats(7, 3)) });
    renderApp("/analytics");

    await screen.findByRole("group", { name: "By day" });
    expect(figure("Today")).toHaveTextContent("3");
    expect(figure("Last 7 days")).toHaveTextContent("3");
    expect(figure("Most active hour")).toHaveTextContent("18:00–19:00");
    const [days, hours] = screen.getAllByRole("table", { hidden: true });
    expect(
      within(days).getByRole("row", { name: "Fri, 25 Dec 3", hidden: true }),
    ).toBeInTheDocument();
    expect(
      within(hours).getByRole("row", { name: "18:00–19:00 3", hidden: true }),
    ).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: "Юзик" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("reads the bars with the keyboard", async () => {
    mockFetch({ ...base, [url(7)]: () => json(makeStats(7, 3)) });
    renderApp("/analytics");
    const chart = await screen.findByRole("group", { name: "By day" });

    fireEvent.keyDown(chart, { key: "End" });
    expect(within(chart).getByRole("status")).toHaveTextContent(
      "3 Fri, 25 Dec",
    );
    fireEvent.keyDown(chart, { key: "ArrowLeft" });
    expect(within(chart).getByRole("status")).toHaveTextContent(
      "0 Thu, 24 Dec",
    );
  });

  it("asks the server again for another period and camera", async () => {
    mockFetch({
      ...base,
      [url(7)]: () => json(makeStats(7, 3)),
      [url(90)]: () => json(makeStats(90, 8, 30)),
      [url(90, "&camera_id=yard")]: () => json(makeStats(90, 5, 30)),
    });
    renderApp("/analytics");
    await screen.findByRole("group", { name: "By day" });

    await userEvent.click(screen.getByRole("button", { name: "90 days" }));
    await waitFor(() => expect(figure("Last 90 days")).toHaveTextContent("8"));
    expect(screen.getByText(/kept for 30 days/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Yard" }));
    await waitFor(() => expect(figure("Last 90 days")).toHaveTextContent("5"));
  });

  it("says when there is nothing to show", async () => {
    mockFetch({ ...base, [url(7)]: () => json(makeStats(7, 3)) });
    renderApp("/analytics");
    await userEvent.click(
      await screen.findByRole("button", { name: "Motion" }),
    );
    expect(
      await screen.findByRole("heading", { name: "Nothing in this period" }),
    ).toBeInTheDocument();
    expect(figure("Most active hour")).toHaveTextContent("—");
  });

  it("explains a missing token", async () => {
    mockFetch({ ...base, [url(7)]: () => json({ detail: "no" }, 401) });
    renderApp("/analytics");
    expect(await screen.findByRole("alert")).toHaveTextContent("access token");
  });
});

describe("axisTicks", () => {
  it.each([
    [0, [0, 1]],
    [1, [0, 1]],
    [4, [0, 1, 2, 3, 4]],
    [5, [0, 2, 4, 6]],
    [23, [0, 10, 20, 30]],
    [100, [0, 50, 100]],
    [130, [0, 50, 100, 150]],
  ])("covers %i with round numbers", (max, ticks) => {
    expect(axisTicks(max)).toEqual(ticks);
  });
});
