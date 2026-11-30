import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { API_URL, ApiError, getSightingDetail, updateSighting } from "../api";

import { useAuth } from "../auth/authContext";

import type {
  Behavior,
  PersonalSightingApiResponse,
  SightingUpdatePayload,
} from "../types";

type SpeciesOption = {
  id: number;
  common_name: string;
  scientific_name: string;
  category: string;
};

type EditFormData = {
  species: string;
  latitude: string;
  longitude: string;
  observedAt: string;
  animalCount: string;
  behavior: Behavior;
  notes: string;
};

type EditSightingProps = {
  sightingId: number;
  token: string;
};

type LoadState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | {
      status: "success";
      sighting: PersonalSightingApiResponse;
    };

const behaviorOptions: {
  value: Behavior;
  label: string;
}[] = [
  { value: "", label: "Select behavior" },
  { value: "FEEDING", label: "Feeding" },
  { value: "RESTING", label: "Resting" },
  { value: "MOVING", label: "Moving" },
  { value: "DRINKING", label: "Drinking" },
  { value: "HUNTING", label: "Hunting" },
  { value: "CALLING", label: "Calling" },
  { value: "NESTING", label: "Nesting" },
  { value: "MATING", label: "Rutting/Mating" },
  { value: "FLEEING", label: "Fleeing" },
  { value: "OTHER", label: "Other" },
];

/* =========================================================
   FORM DATA CONVERSION
   ========================================================= */

function toLocalDateTime(value: string | null): string {
  if (!value) {
    return "";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "";
  }

  const pad = (number: number) => String(number).padStart(2, "0");

  return (
    `${date.getFullYear()}-` +
    `${pad(date.getMonth() + 1)}-` +
    `${pad(date.getDate())}T` +
    `${pad(date.getHours())}:` +
    `${pad(date.getMinutes())}`
  );
}

function createFormData(sighting: PersonalSightingApiResponse): EditFormData {
  return {
    species: sighting.common_name ?? "",
    latitude: String(sighting.locationLatitude),
    longitude: String(sighting.locationLongitude),
    observedAt: toLocalDateTime(sighting.observed_at),
    animalCount: String(sighting.animal_count),
    behavior: sighting.behavior ?? "",
    notes: sighting.notes ?? "",
  };
}

/* =========================================================
   PARTIAL UPDATE VALIDATION
   ========================================================= */

function createUpdatePayload(
  original: EditFormData,
  current: EditFormData,
): SightingUpdatePayload {
  const updates: SightingUpdatePayload = {};

  if (current.species !== original.species) {
    const species = current.species.trim();

    if (!species || species.length > 100) {
      throw new Error("Please select a valid species.");
    }

    updates.species = species;
  }

  if (
    current.latitude !== original.latitude ||
    current.longitude !== original.longitude
  ) {
    const latitude = Number(current.latitude);
    const longitude = Number(current.longitude);

    if (
      current.latitude.trim() === "" ||
      !Number.isFinite(latitude) ||
      latitude < -90 ||
      latitude > 90
    ) {
      throw new Error("Latitude must be between -90 and 90.");
    }

    if (
      current.longitude.trim() === "" ||
      !Number.isFinite(longitude) ||
      longitude < -180 ||
      longitude > 180
    ) {
      throw new Error("Longitude must be between -180 and 180.");
    }

    if (current.latitude !== original.latitude) {
      updates.latitude = latitude;
    }

    if (current.longitude !== original.longitude) {
      updates.longitude = longitude;
    }
  }

  if (current.observedAt !== original.observedAt) {
    const date = new Date(current.observedAt);

    if (!current.observedAt || Number.isNaN(date.getTime())) {
      throw new Error("Please enter a valid observation date and time.");
    }

    updates.observedAt = date.toISOString();
  }

  if (current.animalCount !== original.animalCount) {
    const count = Number(current.animalCount);

    if (!Number.isInteger(count) || count < 1 || count > 2147483647) {
      throw new Error(
        "Number spotted must be a whole number between 1 and 2147483647.",
      );
    }

    updates.animalCount = count;
  }

  if (current.behavior !== original.behavior) {
    if (!behaviorOptions.some((option) => option.value === current.behavior)) {
      throw new Error("Please select a valid behavior.");
    }

    updates.behavior = current.behavior;
  }

  if (current.notes !== original.notes) {
    updates.notes = current.notes.trim();
  }

  return updates;
}

/* =========================================================
   EDIT SIGHTING FORM
   ========================================================= */

function EditSightingForm({
  sighting,
  token,
}: {
  sighting: PersonalSightingApiResponse;
  token: string;
}) {
  const navigate = useNavigate();
  const { clearSession } = useAuth();

  const [original] = useState(() => createFormData(sighting));

  const [formData, setFormData] = useState<EditFormData>(() =>
    createFormData(sighting),
  );

  const [speciesOptions, setSpeciesOptions] = useState<SpeciesOption[]>([]);

  const [speciesLoading, setSpeciesLoading] = useState(true);

  const [speciesError, setSpeciesError] = useState<string | null>(null);

  const [submitting, setSubmitting] = useState(false);

  const [error, setError] = useState<string | null>(null);

  const updateControllerRef =
    useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
    updateControllerRef.current?.abort();
   };
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    async function loadSpecies() {
      try {
        const response = await fetch(`${API_URL}/api/species/`, {
          signal: controller.signal,
        });

        if (!response.ok) {
          throw new Error("Failed to load species.");
        }

        const data: SpeciesOption[] = await response.json();

        if (!controller.signal.aborted) {
          setSpeciesOptions(data);
        }
      } catch {
        if (!controller.signal.aborted) {
          setSpeciesError(
            "Species options could not be loaded. You can still update other fields.",
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setSpeciesLoading(false);
        }
      }
    }

    void loadSpecies();

    return () => controller.abort();
  }, []);

  function updateField<K extends keyof EditFormData>(
    field: K,
    value: EditFormData[K],
  ) {
    setFormData((previous) => ({
      ...previous,
      [field]: value,
    }));

    setError(null);
  }

  const hasChanges = (Object.keys(original) as (keyof EditFormData)[]).some(
    (field) => original[field] !== formData[field],
  );

  const hasOriginalSpecies = speciesOptions.some(
    (species) => species.common_name === original.species,
  );

  async function handleSubmit(event: FormEvent) {
  event.preventDefault();

  if (submitting || updateControllerRef.current) {
    return;
  }

  setError(null);

  let updates: SightingUpdatePayload;

  try {
    updates = createUpdatePayload(original, formData);

    if (Object.keys(updates).length === 0) {
      setError("No changes to save.");
      return;
    }
  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Invalid sighting information."
    );
    return;
  }

  const controller = new AbortController();

  updateControllerRef.current = controller;
  setSubmitting(true);

  try {
    await updateSighting(
      sighting.id,
      token,
      updates,
      controller.signal
    );

    if (controller.signal.aborted) {
      return;
    }

    navigate("/my-sightings", {
      replace: true,
    });
  } catch (err) {
    if (controller.signal.aborted) {
      return;
    }

    if (err instanceof ApiError) {
      if (err.status === 401) {
        clearSession();
        return;
      }

      if (err.status === 404) {
        setError(
          "This sighting is no longer available."
        );
        return;
      }
    }

    setError(
      err instanceof Error
        ? err.message
        : "Unable to update the sighting."
    );
  } finally {
    if (updateControllerRef.current === controller) {
      updateControllerRef.current = null;
    }

    if (!controller.signal.aborted) {
      setSubmitting(false);
    }
  }
}

  return (
    <form className="report-form card" onSubmit={handleSubmit} noValidate>
      <div className="form-grid">
        <div className="form-group">
          <label htmlFor="species">Species</label>

          <select
            id="species"
            name="species"
            value={formData.species}
            onChange={(event) => updateField("species", event.target.value)}
            disabled={submitting || speciesLoading || Boolean(speciesError)}
          >
            <option value="">
              {speciesLoading ? "Loading species..." : "Select a species"}
            </option>

            {original.species && !hasOriginalSpecies && (
              <option value={original.species}>{original.species}</option>
            )}

            {speciesOptions.map((species) => (
              <option key={species.id} value={species.common_name}>
                {species.common_name}
                {species.scientific_name ? ` — ${species.scientific_name}` : ""}
              </option>
            ))}
          </select>

          {speciesError && <p role="status">{speciesError}</p>}
        </div>

        <div className="form-group">
          <label htmlFor="observedAt">Date &amp; Time</label>

          <input
            id="observedAt"
            name="observedAt"
            type="datetime-local"
            value={formData.observedAt}
            onChange={(event) => updateField("observedAt", event.target.value)}
            disabled={submitting}
          />
        </div>

        <div className="form-group">
          <label htmlFor="latitude">Latitude</label>

          <input
            id="latitude"
            name="latitude"
            type="number"
            step="any"
            min="-90"
            max="90"
            value={formData.latitude}
            onChange={(event) => updateField("latitude", event.target.value)}
            disabled={submitting}
          />
        </div>

        <div className="form-group">
          <label htmlFor="longitude">Longitude</label>

          <input
            id="longitude"
            name="longitude"
            type="number"
            step="any"
            min="-180"
            max="180"
            value={formData.longitude}
            onChange={(event) => updateField("longitude", event.target.value)}
            disabled={submitting}
          />
        </div>

        <div className="form-group">
          <label htmlFor="animalCount">Number Spotted</label>

          <input
            id="animalCount"
            name="animalCount"
            type="number"
            min="1"
            max="2147483647"
            step="1"
            value={formData.animalCount}
            onChange={(event) => updateField("animalCount", event.target.value)}
            disabled={submitting}
          />
        </div>

        <div className="form-group">
          <label htmlFor="behavior">Behavior</label>

          <select
            id="behavior"
            name="behavior"
            value={formData.behavior}
            onChange={(event) =>
              updateField("behavior", event.target.value as Behavior)
            }
            disabled={submitting}
          >
            {behaviorOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group full-width">
          <label htmlFor="notes">Notes</label>

          <textarea
            id="notes"
            name="notes"
            rows={5}
            value={formData.notes}
            onChange={(event) => updateField("notes", event.target.value)}
            disabled={submitting}
          />
        </div>
      </div>

      {error && (
        <p
          role="alert"
          style={{
            color: "#a12626",
            marginBottom: "16px",
            fontWeight: 600,
          }}
        >
          {error}
        </p>
      )}

      {!hasChanges && <p>No unsaved changes.</p>}

      <div className="hero-actions">
        <button
          type="submit"
          className="primary-button"
          disabled={submitting || !hasChanges}
        >
          {submitting ? "Saving..." : "Save Changes"}
        </button>

        <button
          type="button"
          className="secondary-button"
          disabled={submitting}
          onClick={() => navigate("/my-sightings")}
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

/* =========================================================
   LOAD OWNED SIGHTING
   ========================================================= */

function OwnedSightingEditor({ sightingId, token }: EditSightingProps) {
  const { clearSession } = useAuth();

  const [state, setState] = useState<LoadState>({
    status: "loading",
  });

  useEffect(() => {
    const controller = new AbortController();

    async function loadSighting() {
      try {
        const sighting = await getSightingDetail(
          sightingId,
          token,
          controller.signal,
        );

        if (!controller.signal.aborted) {
          setState({
            status: "success",
            sighting,
          });
        }
      } catch (err) {
        if (controller.signal.aborted) {
          return;
        }

        if (err instanceof ApiError && err.status === 401) {
          clearSession();
          return;
        }

        setState({
          status: "error",
          message:
            err instanceof ApiError && err.status === 404
              ? "Sighting not found or unavailable."
              : err instanceof Error
                ? err.message
                : "Unable to load the sighting.",
        });
      }
    }

    void loadSighting();

    return () => controller.abort();
  }, [sightingId, token, clearSession]);

  if (state.status === "loading") {
    return (
      <div className="card" role="status">
        <p>Loading sighting...</p>
      </div>
    );
  }

  if (state.status === "error") {
    return (
      <div className="card login-required">
        <h2>Unable to edit sighting</h2>

        <p role="alert">{state.message}</p>

        <div className="hero-actions">
          <Link to="/my-sightings" className="button secondary-button">
            Back to My Sightings
          </Link>
        </div>
      </div>
    );
  }

  if (state.sighting.sighting_type !== "ANIMAL") {
    return (
      <div className="card login-required">
        <h2>Editing unavailable</h2>

        <p>Currently, only animal sightings can be edited.</p>

        <div className="hero-actions">
          <Link to="/my-sightings" className="button secondary-button">
            Back to My Sightings
          </Link>
        </div>
      </div>
    );
  }

  return <EditSightingForm sighting={state.sighting} token={token} />;
}

/* =========================================================
   EDIT PAGE — AUTHENTICATION GATE
   ========================================================= */

export default function EditSightingPage() {
  const { id } = useParams();
  const { user, token, loading } = useAuth();

  const sightingId = Number(id);

  const validId =
    typeof id === "string" &&
    /^\d+$/.test(id) &&
    Number.isSafeInteger(sightingId) &&
    sightingId > 0;

  return (
    <div className="report-page">
      <div className="report-container">
        <div className="report-heading">
          <p className="eyebrow">Personal Dashboard</p>

          <h1>Edit Sighting</h1>

          <p>Update your wildlife observation.</p>
        </div>

        {loading ? (
          <div className="card" role="status">
            <p>Checking your session...</p>
          </div>
        ) : !user || !token ? (
          <div className="card login-required">
            <h2>Log in to edit your sighting</h2>

            <p>
              You must be logged in to manage your personal wildlife
              observations.
            </p>

            <div className="hero-actions">
              <Link
                to="/login"
                state={{
                  from: `/my-sightings/${id}/edit`,
                }}
                className="button primary-button"
              >
                Log In
              </Link>

              <Link to="/my-sightings" className="button secondary-button">
                Back to My Sightings
              </Link>
            </div>
          </div>
        ) : !validId ? (
          <div className="card login-required">
            <h2>Invalid sighting ID</h2>

            <div className="hero-actions">
              <Link to="/my-sightings" className="button secondary-button">
                Back to My Sightings
              </Link>
            </div>
          </div>
        ) : (
          <OwnedSightingEditor
            key={`${user.id}:${token}:${sightingId}`}
            sightingId={sightingId}
            token={token}
          />
        )}
      </div>
    </div>
  );
}
