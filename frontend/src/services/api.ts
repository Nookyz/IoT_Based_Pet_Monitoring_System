import type { Camera, CameraRegistered, NewCamera } from "../types/camera";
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

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getAdminToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body) headers.set("Content-Type", "application/json");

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
