import { NotImplemented } from "../components/NotImplemented";
import { PageHeader } from "../components/PageHeader";

export function PetsPage() {
  return (
    <>
      <PageHeader title="Pets" description="Profiles of your animals." />
      <NotImplemented
        summary="Pet profiles, photos and each pet's activity history will live here."
        waitingFor={[
          "Backend: pets API and database table",
          "AI worker: telling which pet is in the frame",
        ]}
      />
    </>
  );
}
