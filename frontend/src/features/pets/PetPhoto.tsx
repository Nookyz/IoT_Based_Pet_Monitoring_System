import { useBlobUrl } from "../../hooks/useBlobUrl";
import { getPetPhoto } from "../../services/api";
import type { Pet } from "../../types/pet";

export function PetPhoto({ pet }: { pet: Pet }) {
  const { url, failed } = useBlobUrl(
    pet.photo_updated_at && `${pet.id} ${pet.photo_updated_at}`,
    (signal) => getPetPhoto(pet.id, signal),
  );
  return (
    <div className="pet-photo">
      {url ? (
        <img src={url} alt={pet.name} />
      ) : !pet.photo_updated_at ? (
        "No photo"
      ) : failed ? (
        "Photo unavailable"
      ) : (
        "Loading photo…"
      )}
    </div>
  );
}
