import type { ApiError } from "../services/api";

export function describeApiError(error: ApiError): string {
  switch (error.status) {
    case 0:
      return "Can't reach the server. Check that the Backend is running.";
    case 401:
      return "The access token is missing or wrong. Enter it in Settings.";
    case 409:
      return "A camera with this id already exists.";
    case 422:
      return "The server did not accept these values. Use letters, digits, - and _ in the id.";
    default:
      return `The server returned an error (${error.status}).`;
  }
}
