import { useState, type FormEvent } from "react";
import { ConnectionNotice } from "../components/ConnectionNotice";
import { PageHeader } from "../components/PageHeader";
import { PetCard } from "../features/pets/PetCard";
import { describePetError, PET_NAME_MAX } from "../features/pets/petErrors";
import { usePets } from "../features/pets/PetsContext";
import { createPet } from "../services/api";

function AddPetForm() {
  const { reload } = usePets();
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await createPet(name.trim());
      setName("");
      await reload();
    } catch (caught) {
      setError(describePetError(caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h2>Add a pet</h2>
      <form className="stack" onSubmit={onSubmit}>
        <div className="field">
          <label htmlFor="pet-name">Name</label>
          <input
            id="pet-name"
            value={name}
            maxLength={PET_NAME_MAX}
            autoComplete="off"
            onChange={(event) => setName(event.target.value)}
          />
        </div>
        {error ? (
          <p className="notice" role="alert">
            {error}
          </p>
        ) : null}
        <div className="actions">
          <button className="btn" type="submit" disabled={busy || !name.trim()}>
            Add pet
          </button>
        </div>
      </form>
    </section>
  );
}

export function PetsPage() {
  const { status, pets, error } = usePets();
  return (
    <>
      <PageHeader title="Pets" description="Names and photos of your cats." />
      {error ? <ConnectionNotice error={error} /> : null}
      {status === "loading" ? <p className="muted">Loading pets…</p> : null}
      {status === "ready" ? (
        <div className="settings">
          {pets.length > 0 ? (
            <section>
              <ul className="events" aria-label="Pets">
                {pets.map((pet) => (
                  <PetCard key={pet.id} pet={pet} />
                ))}
              </ul>
              <p className="muted">
                {pets.length === 1
                  ? `Every cat that a camera sees is shown as ${pets[0].name}.`
                  : "Cameras cannot tell your cats apart yet, so events say “Cat”."}
              </p>
            </section>
          ) : (
            <p className="muted">
              No pets yet. With one pet, its name is shown when a camera sees a
              cat.
            </p>
          )}
          <AddPetForm />
        </div>
      ) : null}
    </>
  );
}
