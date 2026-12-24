import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { ApiError, listCameras } from "../../services/api";
import type { Camera } from "../../types/camera";
import { CamerasContext, type CamerasState } from "./CamerasContext";

// How often the camera status is updated.
const POLL_MS = 10_000;

type Loaded = Pick<CamerasState, "status" | "cameras" | "error">;

export function CamerasProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<Loaded>({
    status: "loading",
    cameras: [],
    error: null,
  });

  // Only the answer to the latest request counts.
  const generation = useRef(0);
  const pending = useRef(false);

  const load = useCallback(async (background: boolean) => {
    const current = ++generation.current;
    pending.current = true;
    try {
      const cameras: Camera[] = await listCameras();
      if (current !== generation.current) return;
      setState({ status: "ready", cameras, error: null });
    } catch (error) {
      if (current !== generation.current) return;
      const apiError =
        error instanceof ApiError ? error : new ApiError(0, "Unexpected error");
      setState((prev) =>
        // A short failure in the background must not interrupt the video.
        background && prev.status === "ready"
          ? { ...prev, error: apiError }
          : { status: "error", cameras: [], error: apiError },
      );
    } finally {
      if (current === generation.current) pending.current = false;
    }
  }, []);

  const reload = useCallback(() => load(false), [load]);

  useEffect(() => {
    void reload();
    const timer = setInterval(() => {
      if (!pending.current) void load(true);
    }, POLL_MS);
    return () => {
      generation.current++;
      clearInterval(timer);
    };
  }, [reload, load]);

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
