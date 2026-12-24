import { useState, type ChangeEvent, type FormEvent } from "react";
import { deletePet, renamePet, setPetPhoto } from "../../services/api";
import type { Pet } from "../../types/pet";
import { preparePhoto } from "../../utils/photo";
import { describePetError, PET_NAME_MAX } from "./petErrors";
import { PetPhoto } from "./PetPhoto";
import { usePets } from "./PetsContext";

export function PetCard({ pet }: { pet: Pet }) {
  const { reload } = usePets();
  const [name, setName] = useState<string | null>(null); // null: not renaming
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await action();
      await reload();
      setName(null);
    } catch (caught) {
      setError(describePetError(caught));
    } finally {
      setBusy(false);
    }
  }

  function onPhoto(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = ""; // The same file can be chosen again.
    if (file)
      void run(async () => setPetPhoto(pet.id, await preparePhoto(file)));
  }

  function onRename(event: FormEvent) {
    event.preventDefault();
    if (name?.trim()) void run(() => renamePet(pet.id, name.trim()));
  }

  function onDelete() {
    if (window.confirm(`Delete ${pet.name} and the photo?`))
      void run(() => deletePet(pet.id));
  }

  return (
    <li className="pet">
      <PetPhoto pet={pet} />
      {name === null ? (
        <h2>{pet.name}</h2>
      ) : (
        <form className="actions" onSubmit={onRename}>
          <input
            aria-label={`New name for ${pet.name}`}
            value={name}
            maxLength={PET_NAME_MAX}
            autoFocus
            onChange={(event) => setName(event.target.value)}
          />
          <button className="btn" disabled={busy || !name.trim()}>
            Save
          </button>
          <button
            className="btn secondary"
            type="button"
            onClick={() => setName(null)}
          >
            Cancel
          </button>
        </form>
      )}
      <div className="actions">
        <label className="btn secondary file-button">
          {pet.photo_updated_at ? "Change photo" : "Add photo"}
          <input
            className="sr-only"
            type="file"
            accept="image/*"
            aria-label={`Photo of ${pet.name}`}
            disabled={busy}
            onChange={onPhoto}
          />
        </label>
        {name === null ? (
          <button
            className="btn secondary"
            type="button"
            onClick={() => setName(pet.name)}
          >
            Rename
          </button>
        ) : null}
        <button
          className="btn danger"
          type="button"
          disabled={busy}
          onClick={onDelete}
        >
          Delete
        </button>
      </div>
      {error ? (
        <p className="notice" role="alert">
          {error}
        </p>
      ) : null}
    </li>
  );
}
