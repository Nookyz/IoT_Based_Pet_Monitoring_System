import { useState, type FormEvent } from "react";
import { ConnectionNotice } from "../components/ConnectionNotice";
import { PageHeader } from "../components/PageHeader";
import { CameraStatus } from "../features/cameras/CameraStatus";
import { useCameras } from "../features/cameras/CamerasContext";
import { ApiError, deleteCamera, registerCamera } from "../services/api";
import { getAdminToken, setAdminToken } from "../services/auth";
import type { CameraRegistered } from "../types/camera";
import { CAMERA_ID_PATTERN, toCameraId } from "../utils/cameraId";
import { describeApiError } from "../utils/errors";

function ServerSection() {
  const { reload, status } = useCameras();
  const [token, setToken] = useState(getAdminToken());
  const [saved, setSaved] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setAdminToken(token.trim());
    setSaved(true);
    await reload();
  }

  return (
    <section>
      <h2>Server access</h2>
      <p className="muted">
        Enter the admin token from your .env file. It is kept in this browser
        only. This is temporary until user accounts exist.
      </p>
      <form onSubmit={onSubmit} className="stack">
        <div className="field">
          <label htmlFor="admin-token">Admin token</label>
          <input
            id="admin-token"
            type="password"
            autoComplete="off"
            value={token}
            onChange={(event) => {
              setToken(event.target.value);
              setSaved(false);
            }}
          />
        </div>
        <div className="actions">
          <button className="btn" type="submit">
            Save and connect
          </button>
          {saved && status === "ready" ? (
            <span className="status ok">Connected</span>
          ) : null}
        </div>
      </form>
    </section>
  );
}

function SecretPanel({
  camera,
  onClose,
}: {
  camera: CameraRegistered;
  onClose: () => void;
}) {
  const [copied, setCopied] = useState<"idle" | "done" | "failed">("idle");

  async function copy() {
    try {
      await navigator.clipboard.writeText(camera.token);
      setCopied("done");
    } catch {
      setCopied("failed");
    }
  }

  return (
    <div className="secret" role="status">
      <h3>Camera “{camera.name}” is registered</h3>
      <p>Copy this token into the camera now. It cannot be shown again.</p>
      <code>{camera.token}</code>
      <div className="actions">
        <button className="btn" type="button" onClick={copy}>
          Copy token
        </button>
        <button className="btn secondary" type="button" onClick={onClose}>
          I saved it
        </button>
        {copied === "done" ? <span className="status ok">Copied</span> : null}
        {copied === "failed" ? (
          <span className="status bad">
            Copy failed, select the token and copy it by hand
          </span>
        ) : null}
      </div>
    </div>
  );
}

function CamerasSection() {
  const { cameras, status, error, reload } = useCameras();
  const [name, setName] = useState("");
  const [id, setId] = useState("");
  const [idEdited, setIdEdited] = useState(false);
  const [formError, setFormError] = useState("");
  const [registered, setRegistered] = useState<CameraRegistered | null>(null);

  function onNameChange(value: string) {
    setName(value);
    if (!idEdited) setId(toCameraId(value));
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setFormError("");
    if (!CAMERA_ID_PATTERN.test(id)) {
      setFormError(
        "The id must be 1–32 characters: lowercase letters, digits, - and _.",
      );
      return;
    }
    try {
      const camera = await registerCamera({ id, name: name.trim() });
      setRegistered(camera);
      setName("");
      setId("");
      setIdEdited(false);
      await reload();
    } catch (caught) {
      setFormError(
        describeApiError(
          caught instanceof ApiError ? caught : new ApiError(0, ""),
        ),
      );
    }
  }

  async function onDelete(cameraId: string, cameraName: string) {
    if (
      !window.confirm(
        `Delete camera “${cameraName}”? Its token will stop working.`,
      )
    )
      return;
    try {
      await deleteCamera(cameraId);
      await reload();
    } catch (caught) {
      setFormError(
        describeApiError(
          caught instanceof ApiError ? caught : new ApiError(0, ""),
        ),
      );
    }
  }

  return (
    <section>
      <h2>Cameras</h2>
      {error ? <ConnectionNotice error={error} /> : null}
      {status === "ready" && cameras.length === 0 ? (
        <p className="muted">No cameras yet.</p>
      ) : null}
      {cameras.length > 0 ? (
        <ul className="rows">
          {cameras.map((camera) => (
            <li key={camera.id}>
              <span>
                <strong>{camera.name}</strong>
                <br />
                <span className="muted small">id: {camera.id}</span>
                <br />
                <CameraStatus camera={camera} />
              </span>
              <button
                className="btn danger"
                type="button"
                onClick={() => onDelete(camera.id, camera.name)}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      ) : null}

      {registered ? (
        <SecretPanel camera={registered} onClose={() => setRegistered(null)} />
      ) : null}

      <h3>Add a camera</h3>
      <form onSubmit={onSubmit} className="stack" noValidate>
        <div className="form-row">
          <div className="field">
            <label htmlFor="camera-name">Name</label>
            <input
              id="camera-name"
              value={name}
              onChange={(event) => onNameChange(event.target.value)}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="camera-id">Id</label>
            <input
              id="camera-id"
              value={id}
              onChange={(event) => {
                setId(event.target.value);
                setIdEdited(true);
              }}
              required
            />
          </div>
        </div>
        {formError ? (
          <p className="notice" role="alert">
            {formError}
          </p>
        ) : null}
        <div className="actions">
          <button className="btn" type="submit" disabled={!name.trim() || !id}>
            Add camera
          </button>
        </div>
      </form>
    </section>
  );
}

export function SettingsPage() {
  return (
    <>
      <PageHeader
        title="Settings"
        description="Connection to the server and your cameras."
      />
      <div className="settings">
        <ServerSection />
        <CamerasSection />
      </div>
    </>
  );
}
