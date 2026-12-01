export type SightingType = "ANIMAL" | "VEGETATION" | "VIEWING" | "OTHER";

export type Behavior =
  | "FEEDING" | "RESTING" | "MOVING" | "DRINKING" | "HUNTING"
  | "CALLING" | "NESTING" | "MATING" | "FLEEING" | "OTHER"
  | "";                                   

export type Sighting = {
  id: number;
  user: number;                         
  sighting_type: SightingType;
  timestamp: string;
  description: string;
  locationLongitude: number;
  locationLatitude: number;
  observed_at: string | null;
  region: number | null;                
  habitat: number | null;
  weather: number | null;
  temperature_f: number | null;
  animal_count: number;
  behavior: Behavior;
  notes: string;
  is_public: boolean;
  updated_at: string;
};

export const SIGHTING_TYPE_LABELS: Record<SightingType, string> = {
  ANIMAL: "Animal",
  VEGETATION: "Vegetation",
  VIEWING: "Viewing",
  OTHER: "Other",
};

export type SightingApiResponse = {
  id: number;
  user_id: number;
  sighting_type: SightingType;
  timestamp: string;
  description: string;
  locationLongitude: number;
  locationLatitude: number;
  observed_at?: string | null;
  animal_count?: number;
  behavior?: string;
  notes?: string;
  common_name?: string | null;
};

/* =========================================================
   Personal Sighting Management Types
   ========================================================= */

// Response returned by the authenticated sighting endpoints.
export type PersonalSightingApiResponse = SightingApiResponse & {
  observed_at: string | null;
  animal_count: number;
  behavior: Behavior;
  notes: string;
  common_name: string | null;
  is_public: boolean;
};

// Fields supported by the PATCH sighting endpoint.
export type SightingUpdatePayload = {
  species?: string;
  latitude?: number;
  longitude?: number;
  observedAt?: string;
  animalCount?: number;
  behavior?: Behavior;
  notes?: string;
};

// Successful response returned after updating a sighting.
export type SightingUpdateResponse = {
  message: string;
  id: number;
};
