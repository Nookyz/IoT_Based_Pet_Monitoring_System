import { useBlobUrl } from "../../hooks/useBlobUrl";
import { getEventSnapshot } from "../../services/api";
import type { CameraEvent } from "../../types/event";

export function EventSnapshot({
  event,
  alt,
}: {
  event: CameraEvent;
  alt: string;
}) {
  const hasSnapshot = event.snapshot_url !== null;
  const { url, failed } = useBlobUrl(
    hasSnapshot ? String(event.id) : null,
    (signal) => getEventSnapshot(event.id, signal),
  );

  if (url) {
    return (
      <a
        className="snapshot"
        href={url}
        target="_blank"
        rel="noreferrer"
        title="Open full size"
      >
        <img src={url} alt={alt} />
      </a>
    );
  }
  return (
    <div className="snapshot">
      {!hasSnapshot
        ? "No snapshot"
        : failed
          ? "Snapshot unavailable"
          : "Loading snapshot…"}
    </div>
  );
}
