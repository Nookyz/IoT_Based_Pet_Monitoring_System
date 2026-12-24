import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { ApiError, listPets } from "../../services/api";
import { eventLabel } from "../../utils/eventFormat";
import { useCameras } from "../cameras/CamerasContext";
import { PetsContext, type PetsState } from "./PetsContext";

type Loaded = Pick<PetsState, "status" | "pets" | "error">;

export function PetsProvider({ children }: { children: ReactNode }) {
  const { status: connection } = useCameras();
  const [state, setState] = useState<Loaded>({
    status: "loading",
    pets: [],
    error: null,
  });
  // Only the answer to the latest request counts.
  const generation = useRef(0);

  const reload = useCallback(async () => {
    const current = ++generation.current;
    try {
      const pets = await listPets();
      if (current !== generation.current) return;
      setState({ status: "ready", pets, error: null });
    } catch (caught) {
      if (current !== generation.current) return;
      const error =
        caught instanceof ApiError
          ? caught
          : new ApiError(0, "Unexpected error");
      setState((prev) => ({
        ...prev,
        status: prev.status === "ready" ? "ready" : "error",
        error,
      }));
    }
  }, []);

  // Load again when the connection starts to work, for example after the token was entered.
  useEffect(() => {
    if (connection !== "loading") void reload();
  }, [connection, reload]);

  const value = useMemo(
    () => ({
      ...state,
      // The AI worker cannot tell cats apart, so a name is certain only when there is one pet.
      eventTitle: (type: string) =>
        type === "cat" && state.pets.length === 1
          ? state.pets[0].name
          : eventLabel(type),
      reload,
    }),
    [state, reload],
  );
  return <PetsContext.Provider value={value}>{children}</PetsContext.Provider>;
}
