import { useEffect, useState } from "react";
import { getEventSnapshot } from "../../services/api";
import type { CameraEvent } from "../../types/event";

// The snapshot needs the Authorization header, which <img src> cannot send, so it is fetched as a blob.
export function EventSnapshot({
  event,
  alt,
}: {
  event: CameraEvent;
  alt: string;
}) {
  const [url, setUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const hasSnapshot = event.snapshot_url !== null;

  useEffect(() => {
    if (!hasSnapshot) return;
    const controller = new AbortController();
    let objectUrl: string | null = null;
    setUrl(null);
    setFailed(false);
    getEventSnapshot(event.id, controller.signal).then(
      (blob) => {
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      },
      () => {
        if (!controller.signal.aborted) setFailed(true);
      },
    );
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [event.id, hasSnapshot]);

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
