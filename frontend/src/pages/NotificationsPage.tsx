import { useSearchParams } from "react-router-dom";
import { ConnectionNotice } from "../components/ConnectionNotice";
import { PageHeader } from "../components/PageHeader";
import { useCameras } from "../features/cameras/CamerasContext";
import { EventCard } from "../features/events/EventCard";
import { useEvents } from "../features/events/useEvents";

const PAGE_SIZE = 20;

export function NotificationsPage() {
  const { cameras, cameraName } = useCameras();
  const [params, setParams] = useSearchParams();
  const cameraId = params.get("camera");
  const { status, events, nextCursor, error, busy, reload, loadMore } =
    useEvents({ cameraId, pageSize: PAGE_SIZE });

  const select = (id: string | null) =>
    setParams(id ? { camera: id } : {}, { replace: true });

  return (
    <>
      <PageHeader
        title="Notifications"
        description="Motion and cats seen by your cameras, newest first."
      />
      <div className="toolbar">
        {cameras.length > 1 || cameraId ? (
          <div className="chips" role="group" aria-label="Filter by camera">
            <button
              type="button"
              className="chip"
              aria-pressed={!cameraId}
              onClick={() => select(null)}
            >
              All cameras
            </button>
            {cameras.map((camera) => (
              <button
                key={camera.id}
                type="button"
                className="chip"
                aria-pressed={camera.id === cameraId}
                onClick={() => select(camera.id)}
              >
                {camera.name}
              </button>
            ))}
          </div>
        ) : null}
        <button
          type="button"
          className="btn secondary"
          disabled={busy !== "idle"}
          onClick={() => void reload()}
        >
          {busy === "refreshing" ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      {error ? <ConnectionNotice error={error} /> : null}
      {status === "loading" ? <p className="muted">Loading events…</p> : null}
      {status === "ready" && events.length === 0 ? (
        <div className="empty">
          <h2>No events yet</h2>
          <p>
            {cameraId
              ? "This camera has not reported anything yet."
              : "When a camera sees motion or a cat, it will be listed here with a snapshot."}
          </p>
        </div>
      ) : null}
      {events.length > 0 ? (
        <ul className="events" aria-label="Events">
          {events.map((event) => (
            <EventCard
              key={event.id}
              event={event}
              cameraName={cameraName(event.camera_id)}
            />
          ))}
        </ul>
      ) : null}
      {nextCursor ? (
        <button
          type="button"
          className="btn secondary"
          disabled={busy !== "idle"}
          onClick={() => void loadMore()}
        >
          {busy === "more" ? "Loading…" : "Load more"}
        </button>
      ) : null}
    </>
  );
}
