import { createContext, useContext } from "react";
import type { ApiError } from "../../services/api";
import type { Pet } from "../../types/pet";

export interface PetsState {
  status: "loading" | "ready" | "error";
  pets: Pet[];
  error: ApiError | null;
  // What an event is called on the page, for example "Motion" or the name of the pet.
  eventTitle: (type: string) => string;
  reload: () => Promise<void>;
}

export const PetsContext = createContext<PetsState | null>(null);

export function usePets(): PetsState {
  const value = useContext(PetsContext);
  if (!value) throw new Error("usePets must be used inside PetsProvider");
  return value;
}
