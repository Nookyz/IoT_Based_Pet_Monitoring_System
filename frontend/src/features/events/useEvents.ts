import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, listEvents } from "../../services/api";
import type { CameraEvent } from "../../types/event";

interface State {
  status: "loading" | "ready" | "error";
  events: CameraEvent[];
  nextCursor: string | null;
  // Can be set while events are shown: a failed refresh keeps the old list.
  error: ApiError | null;
  busy: "idle" | "refreshing" | "more";
}

interface Options {
  cameraId?: string | null;
  pageSize: number;
  pollMs?: number;
}

const INITIAL: State = {
  status: "loading",
  events: [],
  nextCursor: null,
  error: null,
  busy: "idle",
};

const toApiError = (error: unknown) =>
  error instanceof ApiError ? error : new ApiError(0, "Unexpected error");

export function useEvents({ cameraId = null, pageSize, pollMs }: Options) {
  const [state, setState] = useState<State>(INITIAL);
  // Answers to requests made before the last reload or filter change are ignored.
  const generation = useRef(0);

  const reload = useCallback(async () => {
    const current = ++generation.current;
    setState((prev) => ({ ...prev, busy: "refreshing" }));
    try {
      const page = await listEvents({ cameraId, limit: pageSize });
      if (current !== generation.current) return;
      setState({
        status: "ready",
        events: page.items,
        nextCursor: page.next_cursor,
        error: null,
        busy: "idle",
      });
    } catch (error) {
      if (current !== generation.current) return;
      setState((prev) => ({
        ...prev,
        status: prev.status === "ready" ? "ready" : "error",
        error: toApiError(error),
        busy: "idle",
      }));
    }
  }, [cameraId, pageSize]);

  useEffect(() => {
    setState(INITIAL);
    void reload();
    const timer = pollMs ? setInterval(() => void reload(), pollMs) : undefined;
    return () => {
      generation.current++;
      clearInterval(timer);
    };
  }, [reload, pollMs]);

  const { nextCursor } = state;
  const loadMore = useCallback(async () => {
    if (!nextCursor) return;
    const current = generation.current;
    setState((prev) => ({ ...prev, busy: "more" }));
    try {
      const page = await listEvents({
        cameraId,
        limit: pageSize,
        cursor: nextCursor,
      });
      if (current !== generation.current) return;
      setState((prev) => ({
        status: "ready",
        events: [...prev.events, ...page.items],
        nextCursor: page.next_cursor,
        error: null,
        busy: "idle",
      }));
    } catch (error) {
      if (current !== generation.current) return;
      setState((prev) => ({ ...prev, error: toApiError(error), busy: "idle" }));
    }
  }, [cameraId, pageSize, nextCursor]);

  return { ...state, reload, loadMore };
}
