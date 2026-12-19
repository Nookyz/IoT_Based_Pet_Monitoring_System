import { useEffect, useState } from "react";
import { getHealth } from "../services/api";

export type BackendHealth = "checking" | "ok" | "down";

const POLL_MS = 15_000;

export function useBackendHealth(): BackendHealth {
  const [health, setHealth] = useState<BackendHealth>("checking");

  useEffect(() => {
    let active = true;
    const check = () =>
      getHealth().then(
        () => active && setHealth("ok"),
        () => active && setHealth("down"),
      );
    void check();
    const timer = setInterval(check, POLL_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  return health;
}
