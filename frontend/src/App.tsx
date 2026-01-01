import React, { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useDigests, DigestFilters, DigestItem } from "./hooks/useDigests";
import { DigestCard } from "./components/DigestCard";
import { FilterBar } from "./components/FilterBar";
import { DetailDrawer } from "./components/DetailDrawer";

const queryClient = new QueryClient();

function DigestBrowser(): JSX.Element {
  const [activeFilters, setActiveFilters] = useState<DigestFilters>({});
  const [selectedDigest, setSelectedDigest] = useState<DigestItem | null>(null);

  const { data, isLoading, isError, error } = useDigests(activeFilters);

  return (
    <div className="app" style={{ fontFamily: "sans-serif", maxWidth: "1200px", margin: "0 auto" }}>
      <header style={{ padding: "1rem 0" }}>
        <h1>ClinIQ — Clinical Digest Browser</h1>
      </header>

      <FilterBar filters={activeFilters} onFilterChange={setActiveFilters} />

      <main style={{ padding: "1rem 0" }}>
        {isLoading && <p>Loading digests...</p>}
        {isError && <p style={{ color: "red" }}>Error: {error?.message ?? "Unknown error"}</p>}
        {!isLoading && !isError && data && (
          <>
            <p>{data.total} result{data.total !== 1 ? "s" : ""}</p>
            <div
              className="digest-grid"
              style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(340px, 1fr))", gap: "1rem" }}
            >
              {data.items.map((item) => (
                <DigestCard key={item.id} digest={item} onClick={setSelectedDigest} />
              ))}
            </div>
            {data.items.length === 0 && <p>No digests found.</p>}
          </>
        )}
      </main>

      <DetailDrawer digest={selectedDigest} onClose={() => setSelectedDigest(null)} />
    </div>
  );
}

export default function App(): JSX.Element {
  return (
    <QueryClientProvider client={queryClient}>
      <DigestBrowser />
    </QueryClientProvider>
  );
}
