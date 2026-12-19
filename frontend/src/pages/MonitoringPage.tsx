import { useSearchParams } from "react-router-dom";
import { CameraViewer } from "../components/CameraViewer";
import { ConnectionNotice } from "../components/ConnectionNotice";
import { PageHeader } from "../components/PageHeader";
import { useCameras } from "../features/cameras/CamerasContext";

export function MonitoringPage() {
  const { status, cameras, error } = useCameras();
  const [params, setParams] = useSearchParams();

  return (
    <>
      <PageHeader
        title="Monitoring"
        description="Live video from your cameras."
      />
      {status === "loading" ? <p className="muted">Loading cameras…</p> : null}
      {error ? <ConnectionNotice error={error} /> : null}
      {status === "ready" && cameras.length === 0 ? (
        <p className="muted">No cameras registered yet. Add one in Settings.</p>
      ) : null}
      {cameras.length > 0 ? (
        <CameraViewer
          cameras={cameras}
          selectedId={params.get("camera")}
          onSelect={(id) => setParams({ camera: id }, { replace: true })}
        />
      ) : null}
    </>
  );
}
