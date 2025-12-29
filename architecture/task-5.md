# Task 5: React Browse & Filter UI

## System Overview

This task scaffolds the complete React 18 + TypeScript + Vite frontend. The UI presents a filterable card grid of digests fetched from the backend REST API via a `useDigests` React Query hook. Users can filter by specialty tag and date range using the `FilterBar`, view digest summaries in `DigestCard` tiles, and expand any card into a `DetailDrawer` that shows the full LLM summary, confidence score, tags, and source metadata. The frontend communicates with the backend at `/api` (proxied by Vite in development) and is served as a static build in production.

## Files to Implement

### frontend/src/hooks/useDigests.ts

**Responsibilities:**
- Export `useDigests(filters: DigestFilters)` hook using TanStack Query v5
- Build query string from `filters.tag`, `filters.dateFrom`, `filters.dateTo`
- Fetch from `GET /digests` and return typed `DigestListResponse`
- Export `useDigest(id: string)` hook for fetching a single digest by ID

**Public Interface:**
```typescript
import { useQuery } from "@tanstack/react-query";

export interface DigestFilters {
  tag?: string;
  dateFrom?: string;   // ISO date string "YYYY-MM-DD"
  dateTo?: string;
}

export interface DigestItem {
  id: string;
  article_id: string;
  summary: string;
  confidence: number;
  tags: string[];
  created_at: string;
  article_url: string;
  article_title: string | null;
}

export interface DigestListResponse {
  items: DigestItem[];
  total: number;
}

export function useDigests(filters: DigestFilters): {
  data: DigestListResponse | undefined;
  isLoading: boolean;
  isError: boolean;
  error: Error | null;
}

export function useDigest(id: string | null): {
  data: DigestItem | undefined;
  isLoading: boolean;
  isError: boolean;
}
```

**Dependencies:**
- `@tanstack/react-query ^5`
- Backend API at `/api/digests` (proxied via Vite config)

**Example Usage:**
```typescript
const { data, isLoading } = useDigests({ tag: "cardiology", dateFrom: "2024-01-01" });
if (isLoading) return <Spinner />;
return <DigestGrid items={data?.items ?? []} />;
```

---

### frontend/src/components/DigestCard.tsx

**Responsibilities:**
- Render a single digest card with title/URL, truncated summary, confidence bar, and tag chips
- Accept `onClick` callback to trigger the detail drawer
- Display confidence as a percentage with colour coding (≥0.8 green, ≥0.6 yellow, <0.6 red)

**Public Interface:**
```typescript
import React from "react";
import { DigestItem } from "../hooks/useDigests";

interface DigestCardProps {
  digest: DigestItem;
  onClick: (digest: DigestItem) => void;
}

export const DigestCard: React.FC<DigestCardProps> = ({ digest, onClick }) => {
  // renders: title/url, summary truncated to 120 chars, confidence %, tags
};
```

**Dependencies:**
- `DigestItem` from `../hooks/useDigests`

**Example Usage:**
```tsx
<DigestCard
  digest={item}
  onClick={(d) => setSelectedDigest(d)}
/>
```

---

### frontend/src/components/FilterBar.tsx

**Responsibilities:**
- Render a tag text input and two date pickers (date_from, date_to)
- Call `onFilterChange` callback with the updated `DigestFilters` on each change
- Debounce tag input by 300 ms before calling the callback

**Public Interface:**
```typescript
import React from "react";
import { DigestFilters } from "../hooks/useDigests";

interface FilterBarProps {
  filters: DigestFilters;
  onFilterChange: (filters: DigestFilters) => void;
}

export const FilterBar: React.FC<FilterBarProps> = ({ filters, onFilterChange }) => {
  // renders: tag input (debounced), date_from input, date_to input
};
```

**Dependencies:**
- `DigestFilters` from `../hooks/useDigests`

**Example Usage:**
```tsx
<FilterBar
  filters={activeFilters}
  onFilterChange={setActiveFilters}
/>
```

---

### frontend/src/components/DetailDrawer.tsx

**Responsibilities:**
- Render a slide-in drawer overlay when `digest` is non-null
- Display full summary text, confidence score, all tags, article URL (as link), article title, and `created_at` date
- Render a close button that calls `onClose`
- Trap focus inside the drawer when open (accessibility)

**Public Interface:**
```typescript
import React from "react";
import { DigestItem } from "../hooks/useDigests";

interface DetailDrawerProps {
  digest: DigestItem | null;
  onClose: () => void;
}

export const DetailDrawer: React.FC<DetailDrawerProps> = ({ digest, onClose }) => {
  // renders null when digest is null; otherwise renders drawer overlay
};
```

**Dependencies:**
- `DigestItem` from `../hooks/useDigests`

**Example Usage:**
```tsx
<DetailDrawer
  digest={selectedDigest}
  onClose={() => setSelectedDigest(null)}
/>
```

---

### frontend/src/App.tsx

**Responsibilities:**
- Manage `activeFilters` state and `selectedDigest` state
- Render `FilterBar`, the digest grid (map `DigestItem[]` to `DigestCard`), and `DetailDrawer`
- Wrap with `QueryClientProvider` from React Query
- Show loading and error states

**Public Interface:**
```typescript
import React from "react";
export default function App(): JSX.Element;
```

---

### frontend/src/main.tsx

**Responsibilities:**
- Mount `App` into `document.getElementById("root")`
- Wrap with `React.StrictMode`

---

### frontend/vite.config.ts

**Responsibilities:**
- Use `@vitejs/plugin-react`
- Configure `server.proxy`: `/api` → `http://localhost:8000` (strips `/api` prefix)

**Public Interface:**
```typescript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
```

---

### frontend/package.json

**Responsibilities:**
- Define `name: "cliniq-frontend"`, `"type": "module"`
- Scripts: `dev`, `build`, `preview`, `lint` (via eslint), `type-check` (tsc --noEmit)
- Dependencies: `react ^18`, `react-dom ^18`, `@tanstack/react-query ^5`
- DevDependencies: `typescript ^5`, `vite ^5`, `@vitejs/plugin-react ^4`, `@types/react ^18`, `@types/react-dom ^18`

---

### frontend/index.html

**Responsibilities:**
- Root HTML with `<div id="root">` and `<script type="module" src="/src/main.tsx">`

## Dependency Contracts (Read-Only)

### From task-3 (REST API shape): Backend endpoint responses

```typescript
// GET /digests response shape
{
  "items": [
    {
      "id": "uuid-string",
      "article_id": "uuid-string",
      "summary": "string",
      "confidence": 0.87,
      "tags": ["cardiology", "RCT"],
      "created_at": "2024-01-15T12:00:00",
      "article_url": "https://...",
      "article_title": "string | null"
    }
  ],
  "total": 1
}

// GET /digests/{id} response shape — same as single item above
```

## Test Expectations

### Unit Tests

- [ ] `test_useDigests_fetches_from_correct_url`: Mock `fetch`; call `useDigests({})`; assert fetch was called with `/api/digests`
- [ ] `test_useDigests_includes_tag_filter_in_url`: Call `useDigests({ tag: "cardiology" })`; assert URL includes `?tag=cardiology`
- [ ] `test_useDigests_includes_date_filters_in_url`: Call `useDigests({ dateFrom: "2024-01-01", dateTo: "2024-12-31" })`; assert URL params include both dates
- [ ] `test_DigestCard_renders_summary`: Render `<DigestCard digest={mockDigest} onClick={noop} />`; assert summary text appears (truncated)
- [ ] `test_DigestCard_calls_onClick_when_clicked`: Render card; simulate click; assert `onClick` was called with the digest object
- [ ] `test_DigestCard_shows_green_for_high_confidence`: Confidence=0.9 → confidence indicator has green styling
- [ ] `test_DigestCard_shows_red_for_low_confidence`: Confidence=0.4 → confidence indicator has red styling
- [ ] `test_FilterBar_calls_onFilterChange_on_tag_input`: Simulate typing in tag field (after debounce); assert `onFilterChange` called with `{ tag: "cardiology" }`
- [ ] `test_FilterBar_calls_onFilterChange_on_date_change`: Simulate date_from input; assert `onFilterChange` called with updated `dateFrom`
- [ ] `test_DetailDrawer_renders_null_when_no_digest`: Render `<DetailDrawer digest={null} onClose={noop} />`; assert nothing is visible
- [ ] `test_DetailDrawer_renders_summary_when_digest_provided`: Render with `mockDigest`; assert full summary text is present
- [ ] `test_DetailDrawer_calls_onClose_when_close_clicked`: Render with `mockDigest`; simulate close button click; assert `onClose` was called

### Test Data Requirements

```typescript
const mockDigest: DigestItem = {
  id: "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  article_id: "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  summary: "Aspirin reduced cardiac events in this RCT. The effect was dose-dependent. No major bleeding was observed.",
  confidence: 0.88,
  tags: ["cardiology", "RCT", "aspirin"],
  created_at: "2024-06-15T10:30:00",
  article_url: "https://pubmed.ncbi.nlm.nih.gov/99999",
  article_title: "Aspirin RCT in Cardiology"
};

const mockListResponse: DigestListResponse = {
  items: [mockDigest],
  total: 1
};
```

### Mocking Requirements

- Use `vitest` + `@testing-library/react` for component tests
- Mock `fetch` with `vi.fn()` returning `mockListResponse`
- Wrap components under test in `QueryClientProvider` with a fresh `QueryClient`
- Use `@testing-library/user-event` for simulating user interactions
- Do NOT make real HTTP requests in tests
