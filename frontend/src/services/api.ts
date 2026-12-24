import type { Camera, CameraRegistered, NewCamera } from "../types/camera";
import type { CameraEvent, EventPage, EventQuery } from "../types/event";
import type { Pet } from "../types/pet";
import type { EventStats, StatsQuery } from "../types/stats";
import { getAdminToken } from "./auth";
import { API_BASE } from "./config";

export class ApiError extends Error {
  readonly status: number; // 0 means the server could not be reached.

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function send(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getAdminToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  // For a form the browser sets the type itself, with the boundary.
  if (typeof init.body === "string")
    headers.set("Content-Type", "application/json");

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "Cannot reach the server");
  }

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      // The body is not JSON; keep the status text.
    }
    throw new ApiError(response.status, detail);
  }
  return response;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await send(path, init);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const getHealth = () => request<{ status: string }>("/health");
export const listCameras = () => request<Camera[]>("/cameras");
export const registerCamera = (camera: NewCamera) =>
  request<CameraRegistered>("/cameras", {
    method: "POST",
    body: JSON.stringify(camera),
  });
export const deleteCamera = (id: string) =>
  request<void>(`/cameras/${encodeURIComponent(id)}`, { method: "DELETE" });

export function listEvents({ cameraId, limit, cursor }: EventQuery = {}) {
  const query = new URLSearchParams();
  if (cameraId) query.set("camera_id", cameraId);
  if (limit) query.set("limit", String(limit));
  if (cursor) query.set("cursor", cursor);
  const suffix = query.size > 0 ? `?${query}` : "";
  return request<EventPage>(`/events${suffix}`);
}

export function getEventStats({ days, timezone, cameraId }: StatsQuery) {
  const query = new URLSearchParams({ days: String(days), tz: timezone });
  if (cameraId) query.set("camera_id", cameraId);
  return request<EventStats>(`/events/stats?${query}`);
}

export async function getEventSnapshot(
  id: CameraEvent["id"],
  signal?: AbortSignal,
): Promise<Blob> {
  const response = await send(`/events/${id}/snapshot`, { signal });
  return response.blob();
}

export const listPets = () => request<Pet[]>("/pets");
export const createPet = (name: string) =>
  request<Pet>("/pets", { method: "POST", body: JSON.stringify({ name }) });
export const renamePet = (id: Pet["id"], name: string) =>
  request<Pet>(`/pets/${id}`, {
    method: "PATCH",
    body: JSON.stringify({ name }),
  });
export const deletePet = (id: Pet["id"]) =>
  request<void>(`/pets/${id}`, { method: "DELETE" });
export function setPetPhoto(id: Pet["id"], photo: Blob) {
  const body = new FormData();
  body.set("photo", photo, "photo.jpg");
  return request<Pet>(`/pets/${id}/photo`, { method: "PUT", body });
}
export async function getPetPhoto(
  id: Pet["id"],
  signal?: AbortSignal,
): Promise<Blob> {
  const response = await send(`/pets/${id}/photo`, { signal });
  return response.blob();
}
