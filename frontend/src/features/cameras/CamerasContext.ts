import { createContext, useContext } from "react";
import type { ApiError } from "../../services/api";
import type { Camera } from "../../types/camera";

export interface CamerasState {
  status: "loading" | "ready" | "error";
  cameras: Camera[];
  error: ApiError | null;
  reload: () => Promise<void>;
}

export const CamerasContext = createContext<CamerasState | null>(null);

export function useCameras(): CamerasState {
  const value = useContext(CamerasContext);
  if (!value) throw new Error("useCameras must be used inside CamerasProvider");
  return value;
}
