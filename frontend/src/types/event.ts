export interface CameraEvent {
  id: number;
  camera_id: string;
  type: string;
  occurred_at: string;
  created_at: string;
  // null when the event was stored without a picture.
  snapshot_url: string | null;
}

export interface EventPage {
  items: CameraEvent[];
  next_cursor: string | null;
}

export interface EventQuery {
  cameraId?: string | null;
  limit?: number;
  cursor?: string | null;
}
