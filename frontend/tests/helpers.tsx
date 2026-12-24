import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { App } from "../src/App";
import type { Camera } from "../src/types/camera";

export function makeCamera(id: string, name: string): Camera {
  return {
    id,
    name,
    created_at: "2026-12-18T20:00:00Z",
    last_seen_at: null,
    online: false,
    stream: {
      webrtc_url: `http://localhost:8889/${id}`,
      rtsp_url: `rtsp://mediamtx:8554/${id}`,
    },
  };
}

export interface FetchCall {
  url: string;
  method: string;
  headers: Headers;
  body: string | null;
}

// Routes requests by "METHOD path"; anything else answers 404.
export function mockFetch(
  routes: Record<string, () => Response | Promise<Response>>,
) {
  const calls: FetchCall[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init: RequestInit = {}) => {
      const method = init.method ?? "GET";
      calls.push({
        url,
        method,
        headers: new Headers(init.headers),
        body: (init.body as string) ?? null,
      });
      const handler = routes[`${method} ${url}`];
      return handler ? handler() : new Response("{}", { status: 404 });
    }),
  );
  return calls;
}

export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });

export function renderApp(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}
