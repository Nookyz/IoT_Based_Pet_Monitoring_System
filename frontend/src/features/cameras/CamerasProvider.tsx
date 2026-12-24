import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { ApiError, listCameras } from "../../services/api";
import type { Camera } from "../../types/camera";
import { CamerasContext, type CamerasState } from "./CamerasContext";

type Loaded = Pick<CamerasState, "status" | "cameras" | "error">;

export function CamerasProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<Loaded>({
    status: "loading",
    cameras: [],
    error: null,
  });

  const reload = useCallback(async () => {
    try {
      const cameras: Camera[] = await listCameras();
      setState({ status: "ready", cameras, error: null });
    } catch (error) {
      setState({
        status: "error",
        cameras: [],
        error:
          error instanceof ApiError
            ? error
            : new ApiError(0, "Unexpected error"),
      });
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  const value = useMemo(
    () => ({
      ...state,
      cameraName: (id: string) =>
        state.cameras.find((camera) => camera.id === id)?.name ?? id,
      reload,
    }),
    [state, reload],
  );
  return (
    <CamerasContext.Provider value={value}>{children}</CamerasContext.Provider>
  );
}
