---
paths:
  - "frontend/**"
---

# Frontend

React 19, strict TypeScript, Vite. Sections, their state and known limits: `docs/development/frontend.md`.

- All HTTP calls live in `src/services/api.ts`, the API address in `src/services/config.ts`.
- Handle loading, error and empty states.
- Mobile first. No global state libraries. Fonts come from npm, no CDN.
- Pets and Analytics are placeholders (`NotImplemented.tsx`): remove it when the feature is built.
- Event snapshots need the `Authorization` header, so use `EventSnapshot`, which fetches them as a blob; a plain `<img src>` fails.
- `nginx.conf` must keep `/api/v1/internal/` blocked.
