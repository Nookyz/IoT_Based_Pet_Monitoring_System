import { Link } from "react-router-dom";
import type { ApiError } from "../services/api";
import { describeApiError } from "../utils/errors";

export function ConnectionNotice({ error }: { error: ApiError }) {
  return (
    <div className="notice" role="alert">
      <p>{describeApiError(error)}</p>
      {error.status === 401 ? <Link to="/settings">Open Settings</Link> : null}
    </div>
  );
}
