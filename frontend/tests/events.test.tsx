import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { EventSnapshot } from "../src/features/events/EventSnapshot";
import { setAdminToken } from "../src/services/auth";
import type { CameraEvent } from "../src/types/event";
import { formatEventTime } from "../src/utils/eventFormat";
import { json, makeCamera, mockFetch, renderApp } from "./helpers";

const LIST = "GET /api/v1/events?limit=20";
const cameras = {
  "GET /api/v1/health": () => json({ status: "ok" }),
  "GET /api/v1/cameras": () =>
    json([makeCamera("living", "Living room"), makeCamera("hall", "Hallway")]),
};

const makeEvent = (
  id: number,
  camera_id = "living",
  snapshot = false,
): CameraEvent => ({
  id,
  camera_id,
  type: "motion",
  occurred_at: `2026-12-24T10:15:${String(id).padStart(2, "0")}Z`,
  created_at: "2026-12-24T10:16:00Z",
  snapshot_url: snapshot ? `/api/v1/events/${id}/snapshot` : null,
});
const page = (items: CameraEvent[], next_cursor: string | null = null) =>
  json({ items, next_cursor });
const jpeg = () =>
  new Response("jpeg", { headers: { "Content-Type": "image/jpeg" } });

const createObjectURL = vi.fn(() => "blob:snapshot");
const revokeObjectURL = vi.fn();

beforeEach(() => {
  // jsdom has no object URLs.
  URL.createObjectURL = createObjectURL;
  URL.revokeObjectURL = revokeObjectURL;
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

const cards = async () =>
  within(await screen.findByRole("list", { name: "Events" })).getAllByRole(
    "listitem",
  );

describe("notifications", () => {
  it("names cat events", async () => {
    mockFetch({
      ...cameras,
      [LIST]: () => page([{ ...makeEvent(1), type: "cat" }]),
    });
    renderApp("/notifications");

    expect((await cards())[0]).toHaveTextContent("Cat");
  });

  it("lists events with camera name, local time and an authorized snapshot", async () => {
    setAdminToken("secret-token");
    const calls = mockFetch({
      ...cameras,
      [LIST]: () => page([makeEvent(2, "hall", true), makeEvent(1)]),
      "GET /api/v1/events/2/snapshot": jpeg,
    });
    renderApp("/notifications");

    const image = await screen.findByRole("img", { name: /Motion, Hallway/ });
    expect(image).toHaveAttribute("src", "blob:snapshot");
    const items = await cards();
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent(formatEventTime("2026-12-24T10:15:02Z"));
    expect(items[1]).toHaveTextContent("Living room");
    expect(items[1]).toHaveTextContent("No snapshot");

    const snapshots = calls.filter((call) => call.url.endsWith("/snapshot"));
    expect(snapshots).toHaveLength(1);
    expect(snapshots[0].headers.get("Authorization")).toBe(
      "Bearer secret-token",
    );
  });

  it("filters by camera on the server and can show all again", async () => {
    mockFetch({
      ...cameras,
      [LIST]: () => page([makeEvent(2, "hall"), makeEvent(1)]),
      "GET /api/v1/events?camera_id=hall&limit=20": () =>
        page([makeEvent(2, "hall")]),
    });
    renderApp("/notifications");
    expect(await cards()).toHaveLength(2);

    const filter = await screen.findByRole("button", { name: "Hallway" });
    await userEvent.click(filter);
    await waitFor(async () => expect(await cards()).toHaveLength(1));
    expect(filter).toHaveAttribute("aria-pressed", "true");

    await userEvent.click(screen.getByRole("button", { name: "All cameras" }));
    await waitFor(async () => expect(await cards()).toHaveLength(2));
  });

  it("ignores a late answer for the previous filter", async () => {
    let answerAll: (response: Response) => void = () => {};
    mockFetch({
      ...cameras,
      [LIST]: () =>
        new Promise<Response>((resolve) => {
          answerAll = resolve;
        }),
      "GET /api/v1/events?camera_id=hall&limit=20": () =>
        page([makeEvent(2, "hall")]),
    });
    renderApp("/notifications");
    await userEvent.click(
      await screen.findByRole("button", { name: "Hallway" }),
    );
    expect(await cards()).toHaveLength(1);
    await act(async () => answerAll(page([makeEvent(3), makeEvent(1)])));
    expect(await cards()).toHaveLength(1);
  });

  it("appends the next page and hides the button on the last one", async () => {
    mockFetch({
      ...cameras,
      [LIST]: () => page([makeEvent(2)], "a+b="),
      "GET /api/v1/events?limit=20&cursor=a%2Bb%3D": () => page([makeEvent(1)]),
    });
    renderApp("/notifications");
    await userEvent.click(
      await screen.findByRole("button", { name: "Load more" }),
    );
    await waitFor(async () => expect(await cards()).toHaveLength(2));
    expect(
      screen.queryByRole("button", { name: "Load more" }),
    ).not.toBeInTheDocument();
  });

  it("keeps the list when a refresh fails, then recovers", async () => {
    let healthy = true;
    mockFetch({
      ...cameras,
      [LIST]: () => (healthy ? page([makeEvent(1)]) : json({}, 500)),
    });
    renderApp("/notifications");
    await cards();
    const refresh = screen.getByRole("button", { name: "Refresh" });

    healthy = false;
    await userEvent.click(refresh);
    expect(await screen.findByRole("alert")).toHaveTextContent("500");
    expect(await cards()).toHaveLength(1);

    healthy = true;
    await userEvent.click(refresh);
    await waitFor(() =>
      expect(screen.queryByRole("alert")).not.toBeInTheDocument(),
    );
  });

  it("shows the empty state", async () => {
    mockFetch({ ...cameras, [LIST]: () => page([]) });
    renderApp("/notifications");
    expect(
      await screen.findByRole("heading", { name: "No events yet" }),
    ).toBeInTheDocument();
  });

  it("explains a missing token", async () => {
    mockFetch({ ...cameras, [LIST]: () => json({ detail: "no" }, 401) });
    renderApp("/notifications");
    expect(await screen.findByRole("alert")).toHaveTextContent("access token");
  });
});

describe("snapshot", () => {
  it("releases the object URL when it leaves the page", async () => {
    mockFetch({ "GET /api/v1/events/1/snapshot": jpeg });
    const view = render(
      <EventSnapshot event={makeEvent(1, "living", true)} alt="Motion" />,
    );
    await screen.findByRole("img");
    view.unmount();
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:snapshot");
  });

  it("says when the picture cannot be loaded", async () => {
    mockFetch({});
    render(<EventSnapshot event={makeEvent(1, "living", true)} alt="Motion" />);
    expect(await screen.findByText("Snapshot unavailable")).toBeInTheDocument();
  });
});

describe("recent activity on the dashboard", () => {
  it("shows the latest events and links to all of them", async () => {
    mockFetch({
      ...cameras,
      "GET /api/v1/events?limit=5": () => page([makeEvent(1, "hall")]),
    });
    renderApp();
    expect(
      await screen.findByText(formatEventTime("2026-12-24T10:15:01Z")),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "See all events" }),
    ).toHaveAttribute("href", "/notifications");
  });
});
