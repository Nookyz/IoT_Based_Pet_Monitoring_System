# Frontend

React 19, TypeScript, Vite, React Router. No state library: camera data lives in one context
(`src/features/cameras`), all HTTP calls are in `src/services/api.ts`.

## Run in Docker (served by Nginx)

```powershell
docker compose up -d --build frontend
```

Open http://localhost:8080. Nginx serves the app and forwards `/api/` to the Backend, so the browser
uses one address and CORS is not needed. `/api/v1/internal/` is blocked in Nginx.

First visit: open Settings, paste `ADMIN_TOKEN` from `.env`, press "Save and connect".

## Run for development (hot reload)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite forwards `/api` to http://localhost:8000 (change it with `VITE_BACKEND_URL`).

## Checks

```powershell
npm run typecheck
npm test
npm run build
```

## Sections

| Section | State |
|---|---|
| Dashboard | works: live video, camera switcher, the 5 latest events (updated every 30 s), server state, how many cameras are online |
| Monitoring | works: live video and status of the selected camera (`?camera=<id>`) |
| Settings | works: admin token, register and delete cameras, camera status, token shown once |
| Pets | works: add, rename and delete pets, one photo each. With exactly one pet, `cat` events show its name |
| Notifications | works: motion and cat events with snapshots, camera filter (`?camera=<id>`), "Load more", manual refresh |
| Analytics | placeholder: needs a statistics endpoint |

Placeholders use `src/components/NotImplemented.tsx`. Delete it from a page when the feature is built.

## Known limits

- The admin token is stored in the browser (localStorage). Temporary until user accounts exist.
- The interface is in English; there is no language switch yet.
- Live video is the MediaMTX WebRTC page in an iframe. The address comes from the Backend
  (`STREAM_PUBLIC_BASE`), so it must be reachable from the browser. On another device it cannot be `localhost`.
- Camera status is polled every 10 s, and a camera that stops is shown as offline after up to about 50 s. An offline
  camera still shows the MediaMTX "stream not found" message in the player.
- Fonts have no Cyrillic glyphs; Russian text falls back to the system font.
