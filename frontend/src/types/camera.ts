export interface StreamInfo {
  webrtc_url: string;
  rtsp_url: string;
}

export interface Camera {
  id: string;
  name: string;
  created_at: string;
  last_seen_at: string | null; // null: never connected
  online: boolean;
  stream: StreamInfo;
}

export interface CameraRegistered extends Camera {
  // Shown only once, in the response to registration.
  token: string;
}

export interface NewCamera {
  id: string;
  name: string;
}
