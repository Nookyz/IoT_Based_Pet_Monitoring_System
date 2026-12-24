---
paths:
  - "frontend/**"
---

# Frontend

React 19, strict TypeScript, Vite. Sections, their state and known limits: `docs/development/frontend.md`.

- All HTTP calls live in `src/services/api.ts`, the API address in `src/services/config.ts`.
- Handle loading, error and empty states.
- Mobile first. No global state libraries. Fonts come from npm, no CDN.
- Analytics is a placeholder (`NotImplemented.tsx`): remove it when the feature is built.
- Snapshots and pet photos need the `Authorization` header, so load them with `useBlobUrl`; a plain `<img src>` fails.
- Name events with `eventTitle` from `usePets`, which puts the name of the pet in place of "Cat".
- `nginx.conf` must keep `/api/v1/internal/` blocked.
