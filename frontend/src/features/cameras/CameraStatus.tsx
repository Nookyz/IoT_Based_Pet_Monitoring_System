import type { Camera } from "../../types/camera";
import { formatEventTime } from "../../utils/eventFormat";
import { useCameras } from "./CamerasContext";

export function CameraStatus({ camera }: { camera: Camera }) {
  const { error } = useCameras();
  // The last update failed, so the known status may be out of date.
  if (error) return <span className="status idle">Status unknown</span>;
  if (camera.online) return <span className="status ok">Online</span>;
  if (!camera.last_seen_at)
    return <span className="status idle">Never connected</span>;
  return (
    <span className="status bad">
      <span>
        Offline, last seen{" "}
        <time dateTime={camera.last_seen_at}>
          {formatEventTime(camera.last_seen_at)}
        </time>
      </span>
    </span>
  );
}
