import { useQuery } from "@tanstack/react-query";

export interface DigestFilters {
  tag?: string;
  dateFrom?: string; // ISO date string "YYYY-MM-DD"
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

export function buildDigestUrl(filters: DigestFilters): string {
  const params = new URLSearchParams();
  if (filters.tag) params.set("tag", filters.tag);
  if (filters.dateFrom) params.set("date_from", filters.dateFrom);
  if (filters.dateTo) params.set("date_to", filters.dateTo);
  const queryString = params.toString();
  return queryString ? `/api/digests?${queryString}` : "/api/digests";
}

export function useDigests(filters: DigestFilters): {
  data: DigestListResponse | undefined;
  isLoading: boolean;
  isError: boolean;
  error: Error | null;
} {
  const url = buildDigestUrl(filters);
  return useQuery<DigestListResponse, Error>({
    queryKey: ["digests", filters],
    queryFn: async () => {
      const res = await fetch(url);
      if (!res.ok) throw new Error(`Failed to fetch digests: ${res.status}`);
      return res.json();
    },
  });
}

export function useDigest(id: string | null): {
  data: DigestItem | undefined;
  isLoading: boolean;
  isError: boolean;
} {
  return useQuery<DigestItem>({
    queryKey: ["digest", id],
    queryFn: async () => {
      const res = await fetch(`/api/digests/${id}`);
      if (!res.ok) throw new Error(`Failed to fetch digest: ${res.status}`);
      return res.json();
    },
    enabled: id !== null,
  });
}
