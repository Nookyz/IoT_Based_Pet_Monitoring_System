import type { CameraEvent } from "../../types/event";
import { eventLabel, formatEventTime } from "../../utils/eventFormat";
import { EventSnapshot } from "./EventSnapshot";

interface Props {
  event: CameraEvent;
  cameraName: string;
}

export function EventCard({ event, cameraName }: Props) {
  const label = eventLabel(event.type);
  const time = formatEventTime(event.occurred_at);
  return (
    <li className="event">
      <EventSnapshot event={event} alt={`${label}, ${cameraName}, ${time}`} />
      <div>
        <strong>{label}</strong> · {cameraName}
        <br />
        <time className="muted small" dateTime={event.occurred_at}>
          {time}
        </time>
      </div>
    </li>
  );
}
