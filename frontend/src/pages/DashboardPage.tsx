import { useState } from "react";
import { Link } from "react-router-dom";
import { CameraViewer } from "../components/CameraViewer";
import { ConnectionNotice } from "../components/ConnectionNotice";
import { PageHeader } from "../components/PageHeader";
import { useCameras } from "../features/cameras/CamerasContext";
import { RecentEvents } from "../features/events/RecentEvents";
import { useBackendHealth } from "../hooks/useBackendHealth";

export function DashboardPage() {
  const { status, cameras, error } = useCameras();
  const health = useBackendHealth();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const onlineCount = cameras.filter((camera) => camera.online).length;
  const cameraText =
    status !== "ready" || error
      ? "—"
      : cameras.length === 0
        ? "None"
        : `${onlineCount} of ${cameras.length} online`;

  const serverState =
    health === "ok" ? "ok" : health === "down" ? "bad" : "idle";
  const serverText =
    health === "ok"
      ? "Running"
      : health === "down"
        ? "Not reachable"
        : "Checking";

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="How your home looks right now."
      />
      <div className="dash">
        <div>
          {status === "loading" ? (
            <p className="muted">Loading cameras…</p>
          ) : null}
          {error ? <ConnectionNotice error={error} /> : null}
          {status === "ready" && cameras.length === 0 ? (
            <div className="empty">
              <h2>Add your first camera</h2>
              <p>Register a camera in Settings to see its live video here.</p>
              <Link className="btn" to="/settings">
                Add a camera
              </Link>
            </div>
          ) : null}
          {cameras.length > 0 ? (
            <CameraViewer
              cameras={cameras}
              selectedId={selectedId}
              onSelect={setSelectedId}
            />
          ) : null}
        </div>

        <div className="side">
          <section>
            <h2>Recent activity</h2>
            <RecentEvents />
          </section>
          <section>
            <h2>System</h2>
            <ul className="rows">
              <li>
                <span>Server</span>
                <span className={`status ${serverState}`}>{serverText}</span>
              </li>
              <li>
                <span>Cameras</span>
                <span>{cameraText}</span>
              </li>
              <li>
                <span>Pet detection</span>
                <span className="status idle">Not running</span>
              </li>
            </ul>
          </section>
        </div>
      </div>
    </>
  );
}
