import { useEffect, useState } from "react";
import { ApiError, getEventStats } from "../../services/api";
import type { EventStats } from "../../types/stats";

interface State {
  // Kept while new numbers are loading, so that the charts do not jump.
  stats: EventStats | null;
  error: ApiError | null;
  loading: boolean;
}

export function useEventStats(days: number, cameraId: string | null): State {
  const [state, setState] = useState<State>({
    stats: null,
    error: null,
    loading: true,
  });

  useEffect(() => {
    let current = true;
    setState((prev) => ({ ...prev, loading: true }));
    const { timeZone } = Intl.DateTimeFormat().resolvedOptions();
    getEventStats({ days, cameraId, timezone: timeZone || "UTC" }).then(
      (stats) => {
        if (current) setState({ stats, error: null, loading: false });
      },
      (caught: unknown) => {
        if (!current) return;
        const error =
          caught instanceof ApiError
            ? caught
            : new ApiError(0, "Unexpected error");
        // Old numbers would not match the chosen filter.
        setState({ stats: null, error, loading: false });
      },
    );
    return () => {
      current = false;
    };
  }, [days, cameraId]);

  return state;
}
