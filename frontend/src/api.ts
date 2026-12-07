
import type {
  PublicSighting,
  Region,
  SightingFilters,
  SpeciesDetail,
  SpeciesSummary,
  StatsResponse,
  PersonalSightingApiResponse,
  SightingUpdatePayload,
  SightingUpdateResponse,
} from "./types";

// Base URL of the Django backend.
// - Local dev: leave VITE_API_URL empty so requests stay relative ("/api/...")
//   and the Vite proxy in vite.config.ts forwards them to localhost:8000.
// - Production (Cloudflare Pages): set VITE_API_URL to the Render URL in the
//   Pages build settings; Vite bakes it into the build at `npm run build` time.
export const API_URL = import.meta.env.VITE_API_URL ?? "";

/* =========================================================
   Personal Sighting Management API
   ========================================================= */

// Custom error containing the HTTP response status.
export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// Reusable authenticated API request.
async function authenticatedRequest<T>(
  path: string,
  token: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);

  headers.set("Authorization", `Token ${token}`);

  if (options.body !== undefined && options.body !== null) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const data = await response.json().catch(() => null);

    const message =
      typeof data?.error === "string"
        ? data.error
        : `Request failed (HTTP ${response.status}).`;

    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

// Retrieve all sightings owned by the authenticated user.
export function getMySightings(
  token: string,
  signal?: AbortSignal
): Promise<PersonalSightingApiResponse[]> {
  return authenticatedRequest<PersonalSightingApiResponse[]>(
    "/api/sightings/mine/",
    token,
    {
      method: "GET",
      signal,
    }
  );
}

// Retrieve one sighting owned by the authenticated user.
export function getSightingDetail(
  sightingId: number,
  token: string,
  signal?: AbortSignal
): Promise<PersonalSightingApiResponse> {
  return authenticatedRequest<PersonalSightingApiResponse>(
    `/api/sightings/${sightingId}/`,
    token,
    {
      method: "GET",
      signal,
    }
  );
}

// Update editable fields of an owned animal sighting.
export function updateSighting(
  sightingId: number,
  token: string,
  updates: SightingUpdatePayload,
  signal?: AbortSignal
): Promise<SightingUpdateResponse> {
  return authenticatedRequest<SightingUpdateResponse>(
    `/api/sightings/${sightingId}/`,
    token,
    {
      method: "PATCH",
      body: JSON.stringify(updates),
      signal,
    }
  );
}

// Permanently delete a sighting owned by the authenticated user.
export function deleteSighting(
  sightingId: number,
  token: string,
  signal?: AbortSignal
): Promise<void> {
  return authenticatedRequest<void>(
    `/api/sightings/${sightingId}/`,
    token,
    {
      method: "DELETE",
      signal,
    }
  );
}

/* =========================================================
   Public Explore / Species / Stats API
   ========================================================= */

async function publicRequest<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, { signal });

  if (!response.ok) {
    const data = await response.json().catch(() => null);

    throw new ApiError(
      typeof data?.error === "string"
        ? data.error
        : `Request failed (HTTP ${response.status}).`,
      response.status
    );
  }

  return (await response.json()) as T;
}

// Only non-empty filters are sent to the backend.
export function filtersToQuery(filters: Partial<SightingFilters>): string {
  const params = new URLSearchParams();

  for (const [key, value] of Object.entries(filters)) {
    if (value) params.set(key, value);
  }

  const query = params.toString();
  return query ? `?${query}` : "";
}

export function getSightings(
  filters: Partial<SightingFilters> = {},
  signal?: AbortSignal
): Promise<PublicSighting[]> {
  return publicRequest(`/api/sightings/${filtersToQuery(filters)}`, signal);
}

export function getSpeciesList(signal?: AbortSignal): Promise<SpeciesSummary[]> {
  return publicRequest("/api/species/", signal);
}

export function getSpeciesDetail(
  speciesId: number,
  signal?: AbortSignal
): Promise<SpeciesDetail> {
  return publicRequest(`/api/species/${speciesId}/`, signal);
}

export function getRegions(signal?: AbortSignal): Promise<Region[]> {
  return publicRequest("/api/regions/", signal);
}

export function getStats(signal?: AbortSignal): Promise<StatsResponse> {
  return publicRequest("/api/stats/", signal);
}

export async function lookupRegion(
  latitude: number,
  longitude: number,
  signal?: AbortSignal
): Promise<Pick<Region, "id" | "name" | "region_type"> | null> {
  const data = await publicRequest<{
    region: Pick<Region, "id" | "name" | "region_type"> | null;
  }>(`/api/regions/lookup/?lat=${latitude}&lon=${longitude}`, signal);

  return data.region;
}

export type HuntingSeasonRow = {
  id: number;
  species: string;
  zone: string;
  weapon: string;
  open_month_day: string;
  close_month_day: string;
  notes: string;
};

export function getHuntingSeasons(signal?: AbortSignal): Promise<HuntingSeasonRow[]> {
  return publicRequest("/api/hunting_seasons/", signal);
}

export function getHabitats(
  signal?: AbortSignal
): Promise<{ id: number; name: string }[]> {
  return publicRequest("/api/habitats/", signal);
}
