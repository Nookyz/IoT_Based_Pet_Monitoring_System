import { CameraStatus } from "../features/cameras/CameraStatus";
import type { Camera } from "../types/camera";

export function LivePlayer({ camera }: { camera: Camera }) {
  const url = camera.stream.webrtc_url;
  return (
    <>
      <figure className="player">
        <iframe
          key={camera.id}
          title={`Live view of ${camera.name}`}
          src={url}
          allow="autoplay; fullscreen"
          allowFullScreen
        />
        <figcaption>
          <span className="dot" aria-hidden="true" />
          {camera.name}
        </figcaption>
      </figure>
      <CameraStatus camera={camera} />
      <p className="muted small">
        The picture appears when the camera sends video.{" "}
        <a href={url} target="_blank" rel="noreferrer">
          Open the stream in a new tab
        </a>
      </p>
    </>
  );
}
