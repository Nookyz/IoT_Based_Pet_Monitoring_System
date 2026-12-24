import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { json, makeCamera, mockFetch, renderApp } from "./helpers";

afterEach(() => vi.unstubAllGlobals());

const health = { "GET /api/v1/health": () => json({ status: "ok" }) };

describe("navigation", () => {
  it("shows the six sections", async () => {
    mockFetch({ ...health, "GET /api/v1/cameras": () => json([]) });
    renderApp();
    const nav = screen.getByRole("navigation", { name: "Main" });
    for (const label of [
      "Dashboard",
      "Pets",
      "Monitoring",
      "Notifications",
      "Analytics",
      "Settings",
    ]) {
      expect(
        within(nav).getByRole("link", { name: label }),
      ).toBeInTheDocument();
    }
    await screen.findByText("Add your first camera");
  });

  it("marks sections that have no Backend yet", async () => {
    mockFetch({ ...health, "GET /api/v1/cameras": () => json([]) });
    renderApp("/analytics");
    expect(
      await screen.findByRole("heading", { name: "Not available yet" }),
    ).toBeInTheDocument();
  });
});

describe("dashboard", () => {
  it("shows the first camera and switches between cameras", async () => {
    mockFetch({
      ...health,
      "GET /api/v1/cameras": () =>
        json([
          makeCamera("living", "Living room"),
          makeCamera("hall", "Hallway"),
        ]),
    });
    renderApp();
    const frame = await screen.findByTitle("Live view of Living room");
    expect(frame).toHaveAttribute("src", "http://localhost:8889/living");

    await userEvent.click(screen.getByRole("tab", { name: "Hallway" }));
    expect(screen.getByTitle("Live view of Hallway")).toHaveAttribute(
      "src",
      "http://localhost:8889/hall",
    );
  });

  it("explains a missing token and links to Settings", async () => {
    mockFetch({
      ...health,
      "GET /api/v1/cameras": () =>
        json({ detail: "Invalid or missing token" }, 401),
    });
    renderApp();
    expect(await screen.findByRole("alert")).toHaveTextContent("access token");
    expect(screen.getByRole("link", { name: "Open Settings" })).toHaveAttribute(
      "href",
      "/settings",
    );
  });

  it("reports an unreachable server", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("down")));
    renderApp();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Can't reach the server",
    );
    await waitFor(() =>
      expect(screen.getByText("Not reachable")).toBeInTheDocument(),
    );
  });
});

describe("settings", () => {
  it("registers a camera, fills the id from the name and shows the token once", async () => {
    const cameras = [] as ReturnType<typeof makeCamera>[];
    const calls = mockFetch({
      ...health,
      "GET /api/v1/cameras": () => json(cameras),
      "POST /api/v1/cameras": () => {
        const camera = makeCamera("kitchen", "Kitchen");
        cameras.push(camera);
        return json({ ...camera, token: "token-shown-once" }, 201);
      },
    });
    renderApp("/settings");
    await screen.findByText("No cameras yet.");

    await userEvent.type(screen.getByLabelText("Name"), "Kitchen");
    expect(screen.getByLabelText("Id")).toHaveValue("kitchen");
    await userEvent.click(screen.getByRole("button", { name: "Add camera" }));

    expect(await screen.findByText("token-shown-once")).toBeInTheDocument();
    const post = calls.find((call) => call.method === "POST");
    expect(JSON.parse(post?.body ?? "{}")).toEqual({
      id: "kitchen",
      name: "Kitchen",
    });

    await userEvent.click(screen.getByRole("button", { name: "I saved it" }));
    expect(screen.queryByText("token-shown-once")).not.toBeInTheDocument();
    expect(screen.getByText("id: kitchen")).toBeInTheDocument();
  });

  it("rejects an invalid id before calling the server", async () => {
    const calls = mockFetch({
      ...health,
      "GET /api/v1/cameras": () => json([]),
    });
    renderApp("/settings");
    await screen.findByText("No cameras yet.");
    await userEvent.type(screen.getByLabelText("Name"), "Кухня");
    await userEvent.type(screen.getByLabelText("Id"), "Bad Id");
    await userEvent.click(screen.getByRole("button", { name: "Add camera" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "1–32 characters",
    );
    expect(calls.some((call) => call.method === "POST")).toBe(false);
  });

  it("saves the admin token and reloads cameras with it", async () => {
    const calls = mockFetch({
      ...health,
      "GET /api/v1/cameras": () => json([]),
    });
    renderApp("/settings");
    await screen.findByText("No cameras yet.");
    await userEvent.type(screen.getByLabelText("Admin token"), "my-token");
    await userEvent.click(
      screen.getByRole("button", { name: "Save and connect" }),
    );
    await screen.findByText("Connected");
    const last = [...calls]
      .reverse()
      .find((call) => call.url.endsWith("/cameras"));
    expect(last?.headers.get("Authorization")).toBe("Bearer my-token");
  });
});
