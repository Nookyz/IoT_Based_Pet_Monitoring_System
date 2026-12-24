import { ApiError } from "../../services/api";
import { describeApiError } from "../../utils/errors";

export const PET_NAME_MAX = 50;

export function describePetError(error: unknown): string {
  // Not an answer of the server: the browser could not read the picture.
  if (!(error instanceof ApiError))
    return "This picture could not be opened. Try a JPEG or PNG file.";
  if (error.status === 404)
    return "This pet no longer exists. Reload the page.";
  if (error.status === 413 || error.status === 422)
    return `The server did not accept this: ${error.message}.`;
  return describeApiError(error);
}
