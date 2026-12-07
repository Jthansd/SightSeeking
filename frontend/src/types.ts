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

/* =========================================================
   Explore, Species and Stats Types
   ========================================================= */

// Public sighting row returned by GET /api/sightings/ (with joins).
export type PublicSighting = SightingApiResponse & {
  observed_at: string | null;
  animal_count: number;
  behavior: Behavior;
  notes: string;
  common_name: string | null;
  species_id: number | null;
  scientific_name: string | null;
  category: string | null;
  region_id: number | null;
  region_name: string | null;
};

export type SightingFilters = {
  q: string;
  species: string;
  category: string;
  region: string;
  behavior: string;
  date_from: string;
  date_to: string;
};

export const EMPTY_FILTERS: SightingFilters = {
  q: "",
  species: "",
  category: "",
  region: "",
  behavior: "",
  date_from: "",
  date_to: "",
};

export type SpeciesSummary = {
  id: number;
  common_name: string;
  scientific_name: string;
  is_game_species: boolean;
  conservation_status: string;
  description: string;
  category: string;
  sighting_count: number;
};

export type Region = {
  id: number;
  name: string;
  region_type: string;
  min_lat: number | null;
  max_lat: number | null;
  min_lon: number | null;
  max_lon: number | null;
  elevation_ft: number | null;
};

export type MonthlyCount = {
  month: string; // YYYY-MM
  sightings: number;
  animals: number;
};

export type BehaviorCount = {
  behavior: Exclude<Behavior, "">;
  sightings: number;
};

export type HuntingSeason = {
  id: number;
  zone: string;
  weapon: string;
  open_month_day: string;
  close_month_day: string;
  notes: string;
};

export type SpeciesDetail = Omit<SpeciesSummary, "sighting_count"> & {
  stats: {
    sighting_count: number;
    animal_count: number;
    first_seen: string | null;
    last_seen: string | null;
    region_count: number;
  };
  top_regions: { id: number; name: string; sightings: number }[];
  behaviors: BehaviorCount[];
  monthly: MonthlyCount[];
  hunting_seasons: HuntingSeason[];
  recent_sightings: PublicSighting[];
};

export type StatsResponse = {
  totals: {
    sightings: number;
    animals: number;
    species: number;
    regions: number;
    contributors: number;
  };
  top_species: {
    id: number | null;
    name: string;
    category: string | null;
    sightings: number;
    animals: number;
  }[];
  regions: {
    id: number;
    name: string;
    region_type: string;
    sightings: number;
    species: number;
  }[];
  behaviors: BehaviorCount[];
  monthly: MonthlyCount[];
};

export const BEHAVIOR_LABELS: Record<Exclude<Behavior, "">, string> = {
  FEEDING: "Feeding",
  RESTING: "Resting",
  MOVING: "Moving",
  DRINKING: "Drinking",
  HUNTING: "Hunting",
  CALLING: "Calling",
  NESTING: "Nesting",
  MATING: "Rutting/Mating",
  FLEEING: "Fleeing",
  OTHER: "Other",
};
