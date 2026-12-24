import { Link } from "react-router-dom";
import { formatEventTime } from "../../utils/eventFormat";
import { useCameras } from "../cameras/CamerasContext";
import { usePets } from "../pets/PetsContext";
import { useEvents } from "./useEvents";

const RECENT_COUNT = 5;
const POLL_MS = 30_000;

export function RecentEvents() {
  const { cameraName } = useCameras();
  const { eventTitle } = usePets();
  const { status, events } = useEvents({
    pageSize: RECENT_COUNT,
    pollMs: POLL_MS,
  });

  if (status === "loading") return <p className="muted">Loading events…</p>;
  // The page already explains connection problems, so this stays short.
  if (status === "error")
    return <p className="muted">Recent events could not be loaded.</p>;
  if (events.length === 0)
    return (
      <p className="muted">No events yet. Motion and cats will appear here.</p>
    );

  return (
    <>
      <ul className="rows">
        {events.map((event) => (
          <li key={event.id}>
            <span>
              <strong>{eventTitle(event.type)}</strong> ·{" "}
              {cameraName(event.camera_id)}
              <br />
              <time className="muted small" dateTime={event.occurred_at}>
                {formatEventTime(event.occurred_at)}
              </time>
            </span>
          </li>
        ))}
      </ul>
      <Link to="/notifications">See all events</Link>
    </>
  );
}
