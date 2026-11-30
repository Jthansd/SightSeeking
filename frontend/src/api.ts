
import type {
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
