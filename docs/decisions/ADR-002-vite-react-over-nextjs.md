# ADR-002: Vite + React (SPA) over Next.js

## Status

Accepted

## Context

ClinIQ needs a frontend that allows HCPs to browse, filter, and read article digests. The UI is essentially a read-heavy dashboard: fetch a list of digests, filter by specialty or date, and open a detail drawer for a selected item.

Two mainstream React-based options were considered:

1. **Next.js** — a full-stack React framework with server-side rendering (SSR), static site generation (SSG), file-based routing, and built-in API routes.
2. **Vite + React** — a lightweight single-page application (SPA) build tool with fast HMR and a minimal runtime.

## Decision

We will use **React 18 + Vite** as a plain SPA rather than Next.js.

## Rationale

- **SSR is unnecessary for this tool.** ClinIQ is an internal HCP dashboard, not a public-facing marketing page. There are no SEO requirements. All data is fetched client-side from the FastAPI backend via React Query.
- **Simpler architecture.** Vite has no server runtime, no edge functions, and no hydration lifecycle. The build output is a static `dist/` directory that can be served by any static file server or nginx container.
- **Faster development iteration.** Vite's native ESM dev server starts in milliseconds and has near-instant HMR, reducing the feedback loop during development.
- **Lower cognitive overhead.** Next.js introduces concepts like server components, the App Router, and hybrid rendering modes that add complexity without benefit for this use case.
- **Docker simplicity.** The Vite production build produces a static bundle that is trivially served from `nginx:alpine`. A Next.js app would require a Node.js runtime container.

## Consequences

**Positive:**
- Tiny nginx container for the frontend; no Node.js in production.
- Straightforward TypeScript + React + React Query setup.
- `npm run build` produces a static `dist/` compatible with any CDN or nginx.

**Negative:**
- No built-in SSR or SSG; if SEO or initial page load performance becomes a concern, migration to Next.js would be required.
- Client-side routing requires nginx to serve `index.html` for all routes (`try_files $uri /index.html`).
