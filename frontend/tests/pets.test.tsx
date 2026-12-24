import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Pet } from "../src/types/pet";
import { preparePhoto } from "../src/utils/photo";
import { json, makeCamera, mockFetch, renderApp } from "./helpers";

// jsdom has no canvas.
vi.mock("../src/utils/photo", () => ({ preparePhoto: vi.fn() }));

const base = {
  "GET /api/v1/health": () => json({ status: "ok" }),
  "GET /api/v1/cameras": () => json([makeCamera("hall", "Hallway")]),
};
const yuzik: Pet = {
  id: 1,
  name: "Юзик",
  created_at: "2026-12-25T10:00:00Z",
  photo_updated_at: null,
};
const catEvent = {
  id: 7,
  camera_id: "hall",
  type: "cat",
  occurred_at: "2026-12-25T10:15:00Z",
  created_at: "2026-12-25T10:15:01Z",
  snapshot_url: null,
};
const page = () => json({ items: [catEvent], next_cursor: null });

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => "blob:photo");
  URL.revokeObjectURL = vi.fn();
  vi.mocked(preparePhoto).mockResolvedValue(new Blob(["small"]));
});
afterEach(() => vi.unstubAllGlobals());

describe("pets page", () => {
  it("adds, renames and deletes a pet", async () => {
    let pets: Pet[] = [];
    const calls = mockFetch({
      ...base,
      "GET /api/v1/pets": () => json(pets),
      "POST /api/v1/pets": () => {
        pets = [{ ...yuzik, name: "Yuzik" }];
        return json(pets[0], 201);
      },
      "PATCH /api/v1/pets/1": () => {
        pets = [yuzik];
        return json(yuzik);
      },
      "DELETE /api/v1/pets/1": () => {
        pets = [];
        return new Response(null, { status: 204 });
      },
    });
    vi.stubGlobal("confirm", () => true);
    renderApp("/pets");
    await screen.findByText(/No pets yet/);

    await userEvent.type(screen.getByLabelText("Name"), " Yuzik ");
    await userEvent.click(screen.getByRole("button", { name: "Add pet" }));
    await screen.findByRole("heading", { name: "Yuzik" });

    await userEvent.click(screen.getByRole("button", { name: "Rename" }));
    const input = screen.getByLabelText("New name for Yuzik");
    await userEvent.clear(input);
    await userEvent.type(input, "Юзик");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByRole("heading", { name: "Юзик" });
    expect(screen.getByText(/is shown as Юзик/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await screen.findByText(/No pets yet/);
    const bodies = calls.filter((call) => call.body).map((call) => call.body);
    expect(bodies).toEqual(['{"name":"Yuzik"}', '{"name":"Юзик"}']);
  });

  it("uploads the reduced photo and shows it", async () => {
    let pet = yuzik;
    const calls = mockFetch({
      ...base,
      "GET /api/v1/pets": () => json([pet]),
      "PUT /api/v1/pets/1/photo": () => {
        pet = { ...yuzik, photo_updated_at: "2026-12-25T10:01:00Z" };
        return json(pet);
      },
      "GET /api/v1/pets/1/photo": () => new Response("jpeg"),
    });
    renderApp("/pets");
    const file = new File(["big"], "cat.png", { type: "image/png" });
    await userEvent.upload(await screen.findByLabelText("Photo of Юзик"), file);

    expect(await screen.findByRole("img", { name: "Юзик" })).toHaveAttribute(
      "src",
      "blob:photo",
    );
    expect(preparePhoto).toHaveBeenCalledWith(file);
    const put = calls.find((call) => call.method === "PUT");
    expect((put?.body as unknown as FormData).get("photo")).toBeInstanceOf(
      Blob,
    );
    // The browser has to add the multipart boundary itself.
    expect(put?.headers.has("Content-Type")).toBe(false);
  });

  it("explains a picture that cannot be opened", async () => {
    vi.mocked(preparePhoto).mockRejectedValue(new Error("bad image"));
    mockFetch({ ...base, "GET /api/v1/pets": () => json([yuzik]) });
    renderApp("/pets");
    await userEvent.upload(
      await screen.findByLabelText("Photo of Юзик"),
      new File(["x"], "x.png", { type: "image/png" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "could not be opened",
    );
  });

  it("explains a missing token", async () => {
    mockFetch({
      ...base,
      "GET /api/v1/pets": () => json({ detail: "no" }, 401),
    });
    renderApp("/pets");
    expect(await screen.findByRole("alert")).toHaveTextContent("access token");
    expect(screen.queryByLabelText("Name")).not.toBeInTheDocument();
  });
});

describe("cat events", () => {
  const show = async (pets: () => Response) => {
    mockFetch({
      ...base,
      "GET /api/v1/pets": pets,
      "GET /api/v1/events?limit=20": page,
    });
    renderApp("/notifications");
    return within(await screen.findByRole("list", { name: "Events" }));
  };

  it("show the name of the only pet", async () => {
    const list = await show(() => json([yuzik]));
    expect(await list.findByText("Юзик")).toBeInTheDocument();
  });

  it("stay unnamed with several pets", async () => {
    const list = await show(() => json([yuzik, { ...yuzik, id: 2 }]));
    await waitFor(() => expect(list.getByText("Cat")).toBeInTheDocument());
    expect(list.queryByText("Юзик")).not.toBeInTheDocument();
  });

  it("stay unnamed when pets cannot be loaded", async () => {
    const list = await show(() => json({}, 500));
    expect(await list.findByText("Cat")).toBeInTheDocument();
  });

  it("show the name on the dashboard", async () => {
    mockFetch({
      ...base,
      "GET /api/v1/pets": () => json([yuzik]),
      "GET /api/v1/events?limit=5": page,
    });
    renderApp();
    expect(await screen.findByText("Юзик")).toBeInTheDocument();
  });
});
