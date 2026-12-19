import type { Camera } from "../types/camera";
import { LivePlayer } from "./LivePlayer";

interface Props {
  cameras: Camera[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function CameraViewer({ cameras, selectedId, onSelect }: Props) {
  const selected =
    cameras.find((camera) => camera.id === selectedId) ?? cameras[0];
  if (!selected) return null;

  return (
    <section aria-label="Live view">
      {cameras.length > 1 ? (
        <div className="chips" role="tablist" aria-label="Cameras">
          {cameras.map((camera) => (
            <button
              key={camera.id}
              type="button"
              role="tab"
              className="chip"
              aria-selected={camera.id === selected.id}
              onClick={() => onSelect(camera.id)}
            >
              {camera.name}
            </button>
          ))}
        </div>
      ) : null}
      <LivePlayer camera={selected} />
    </section>
  );
}
