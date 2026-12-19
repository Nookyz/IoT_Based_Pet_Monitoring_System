// Same rule as the Backend and the device protocol.
export const CAMERA_ID_PATTERN = /^[a-z0-9_-]{1,32}$/;

export function toCameraId(name: string): string {
  return name
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, "-")
    .replace(/^-+/, "")
    .slice(0, 32)
    .replace(/-+$/, "");
}
