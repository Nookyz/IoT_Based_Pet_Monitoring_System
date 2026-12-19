import { NotImplemented } from "../components/NotImplemented";
import { PageHeader } from "../components/PageHeader";

export function NotificationsPage() {
  return (
    <>
      <PageHeader title="Notifications" description="Motion and pet alerts." />
      <NotImplemented
        summary="Every detected event will be listed here with a time, the camera and a snapshot."
        waitingFor={[
          "Backend: events API with stored snapshots",
          "AI worker: motion detection that reports events",
        ]}
      />
    </>
  );
}
