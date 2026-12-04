
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { API_URL, lookupRegion } from "../api";
import { useAuth } from "../auth/authContext";
import LocationPicker from "../components/LocationPicker";

type GpsStatus =
  | { state: "idle" }
  | { state: "locating" }
  | { state: "found"; accuracy: number }
  | { state: "error"; message: string };

// Current local time in the format a datetime-local input expects.
function nowForInput() {
  const now = new Date();
  now.setSeconds(0, 0);
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}

function geolocationErrorMessage(error: GeolocationPositionError) {
  switch (error.code) {
    case error.PERMISSION_DENIED:
      return "Location permission was denied. Allow location access in your browser, or pick the spot on the map.";
    case error.POSITION_UNAVAILABLE:
      return "Your location is unavailable right now. Pick the spot on the map instead.";
    case error.TIMEOUT:
      return "Finding your location took too long. Try again or pick the spot on the map.";
    default:
      return "Couldn't detect your location. Pick the spot on the map instead.";
  }
}

type SpeciesOption = {
  id: number;
  common_name: string;
  scientific_name: string;
  category: string;
};

export default function ReportSightingPage() {
  const navigate = useNavigate();
  // A species page links here with ?species=<common name> to pre-fill it.
  const [searchParams] = useSearchParams();
  const { user, token, loading: authLoading, clearSession } = useAuth();

  const [speciesOptions, setSpeciesOptions] = useState<SpeciesOption[]>([]);
  const [speciesLoading, setSpeciesLoading] = useState(true);

  const [formData, setFormData] = useState({
    species: searchParams.get("species") ?? "",
    latitude: "",
    longitude: "",
    observedAt: nowForInput(),
    animalCount: 1,
    behavior: "",
    notes: "",
  });

  const [gpsStatus, setGpsStatus] = useState<GpsStatus>({ state: "idle" });
  // Region for the chosen point, tagged with the coordinates it belongs to.
  const [regionLookup, setRegionLookup] = useState<{
    key: string;
    name: string | null;
  } | null>(null);
  const autoDetected = useRef(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    async function loadSpecies() {
      try {
        const response = await fetch(`${API_URL}/api/species/`);

        if (!response.ok) {
          throw new Error("Failed to load species.");
        }

        const data: SpeciesOption[] = await response.json();
        setSpeciesOptions(data);
      } catch (err) {
        console.error(err);
      } finally {
        setSpeciesLoading(false);
      }
    }

    loadSpecies();
  }, []);

  const setCoordinates = useCallback((latitude: number, longitude: number) => {
    setFormData((prev) => ({
      ...prev,
      latitude: String(latitude),
      longitude: String(longitude),
    }));
  }, []);

  // Fill latitude/longitude from the device's GPS (or network location).
  const detectLocation = useCallback(() => {
    if (!("geolocation" in navigator)) {
      setGpsStatus({
        state: "error",
        message: "This browser can't share its location. Pick the spot on the map instead.",
      });
      return;
    }

    setGpsStatus({ state: "locating" });

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const { latitude, longitude, accuracy } = position.coords;
        setCoordinates(
          Math.round(latitude * 1e6) / 1e6,
          Math.round(longitude * 1e6) / 1e6
        );
        setGpsStatus({ state: "found", accuracy: Math.round(accuracy) });
      },
      (error) => {
        setGpsStatus({ state: "error", message: geolocationErrorMessage(error) });
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 }
    );
  }, [setCoordinates]);

  // Detect the location automatically once the reporting form is shown.
  useEffect(() => {
    if (!user || autoDetected.current) return;
    autoDetected.current = true;
    detectLocation();
  }, [user, detectLocation]);

  const latitudeValue = Number(formData.latitude);
  const longitudeValue = Number(formData.longitude);
  const hasValidCoordinates =
    formData.latitude.trim() !== "" &&
    formData.longitude.trim() !== "" &&
    Number.isFinite(latitudeValue) &&
    Number.isFinite(longitudeValue) &&
    Math.abs(latitudeValue) <= 90 &&
    Math.abs(longitudeValue) <= 180;

  const coordinateKey = hasValidCoordinates
    ? `${latitudeValue},${longitudeValue}`
    : "";
  const regionName =
    coordinateKey && regionLookup?.key === coordinateKey
      ? regionLookup.name
      : undefined;

  // Show which region the chosen point falls in.
  useEffect(() => {
    if (!hasValidCoordinates) return;

    const controller = new AbortController();
    const key = `${latitudeValue},${longitudeValue}`;
    const timer = setTimeout(() => {
      lookupRegion(latitudeValue, longitudeValue, controller.signal)
        .then((region) => setRegionLookup({ key, name: region ? region.name : null }))
        .catch(() => {
          // The hint is optional; failures just hide it.
        });
    }, 300);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [hasValidCoordinates, latitudeValue, longitudeValue]);

  function handleChange(
    e: React.ChangeEvent<
      HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement
    >
  ) {
    const { name, value } = e.target;

    setFormData((prev) => ({
      ...prev,
      [name]: name === "animalCount" ? Number(value) : value,
    }));

    // Typed coordinates replace the detected ones.
    if (name === "latitude" || name === "longitude") {
      setGpsStatus({ state: "idle" });
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();

    setError(null);
    setSuccess(null);

    // Validate species
    if (!formData.species) {
      setError("Please select a species.");
      return;
    }



    // Validate date and time
    if (!formData.observedAt) {
      setError("Please enter the date and time of the sighting.");
      return;
    }

    const observedAt = new Date(formData.observedAt);

    if (!Number.isFinite(observedAt.getTime())) {
      setError("Please enter a valid date and time.");
      return;
    }

    // Validate latitude
    const latitude = Number(formData.latitude);


    if (
      formData.latitude.trim() === "" ||
      !Number.isFinite(latitude) ||
      latitude < -90 ||
      latitude > 90
    ) {
      setError("Latitude must be a number between -90 and 90.");
      return;
    }

    // Validate longitude
    const longitude = Number(formData.longitude);

    if (
      formData.longitude.trim() === "" ||
      !Number.isFinite(longitude) ||
      longitude < -180 ||
      longitude > 180
    ) {
      setError("Longitude must be a number between -180 and 180.");
      return;
    }

    // Validate animal count
    if (
      !Number.isInteger(Number(formData.animalCount)) ||
      Number(formData.animalCount) < 1
    ) {
      setError("Number spotted must be a whole number greater than zero.");
      return;
    }

    setSubmitting(true);

    try {
      const response = await fetch(`${API_URL}/api/sightings/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          // Tells the backend which logged-in user is reporting.
          Authorization: `Token ${token}`,
        },

        body: JSON.stringify({
          ...formData,
          observedAt: observedAt.toISOString(),
        }),
      });

      if (response.status === 401) {
        // Token no longer valid (e.g. logged out on another device).
        clearSession();
        throw new Error("Your login has expired. Please log in again.");
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Failed to create sighting.");
      }

      setSuccess("Sighting submitted successfully!");

      setFormData({
        species: "",
        latitude: "",
        longitude: "",
        observedAt: nowForInput(),
        animalCount: 1,
        behavior: "",
        notes: "",
      });

      setTimeout(() => {
        navigate("/");
      }, 1200);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong while submitting the sighting."
      );
    } finally {
      setSubmitting(false);
    }
  }

  // Viewing sightings is open to everyone, but reporting requires an account.
  if (authLoading || !user) {
    return (
      <main className="report-page">
        <div className="report-container">
          <div className="report-heading">
            <p className="eyebrow">Community Field Guide</p>
            <h1>Report a Sighting</h1>
          </div>

          <div className="report-form card login-required">
            {authLoading ? (
              <p role="status">Checking your login...</p>
            ) : (
              <>
                <h2>Log in to report a sighting</h2>
                <p>
                  You need a Sight Seeking account to share sightings. Anyone
                  can browse sightings without one.
                </p>
                <div className="hero-actions">
                  <Link
                    to="/login"
                    state={{ from: `/report${searchParams.size ? `?${searchParams}` : ""}` }}
                    className="button primary-button"
                  >
                    Log In
                  </Link>
                  <Link
                    to="/signup"
                    state={{ from: `/report${searchParams.size ? `?${searchParams}` : ""}` }}
                    className="button secondary-button"
                  >
                    Sign Up
                  </Link>
                  <Link
                    to="/sightings"
                    state={{ from: `/report${searchParams.size ? `?${searchParams}` : ""}` }}
                    className="button tertiary-button"
                  >
                    View Sightings
                  </Link>
                </div>
              </>
            )}
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="report-page">
      <div className="report-container">
        <div className="report-heading">
          <p className="eyebrow">Community Field Guide</p>
          <h1>Report a Sighting</h1>
          <p>
            Share what you saw so other wildlife enthusiasts can discover it too.
          </p>
        </div>

        <form
          className="report-form card"
          onSubmit={handleSubmit}
          noValidate
        >
          <div className="form-grid">
            <div className="form-group">
              <label htmlFor="species">Species</label>

              <select
                id="species"
                name="species"
                value={formData.species}
                onChange={handleChange}
                required
              >
                <option value="">
                  {speciesLoading
                    ? "Loading species..."
                    : "Select a species"}
                </option>

                {speciesOptions.map((species) => (
                  <option
                    key={species.id}
                    value={species.common_name}
                  >
                    {species.common_name}
                    {species.scientific_name
                      ? ` — ${species.scientific_name}`
                      : ""}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="observedAt">Date & Time</label>

              <input
                id="observedAt"
                name="observedAt"
                type="datetime-local"
                value={formData.observedAt}
                onChange={handleChange}
                required
              />
            </div>

            <fieldset className="form-group full-width location-fieldset">
              <legend>Location</legend>

              <div className="gps-row">
                <button
                  type="button"
                  className="secondary-button gps-button"
                  onClick={detectLocation}
                  disabled={gpsStatus.state === "locating"}
                >
                  {gpsStatus.state === "locating"
                    ? "Detecting location…"
                    : "Use my current location"}
                </button>

                <p
                  className={`gps-status ${gpsStatus.state === "error" ? "gps-status-error" : ""}`}
                  role="status"
                  aria-live="polite"
                >
                  {gpsStatus.state === "locating" &&
                    "Finding your location. Your browser may ask for permission."}
                  {gpsStatus.state === "found" &&
                    `Location detected (accurate to about ${gpsStatus.accuracy.toLocaleString()} m). Drag the pin to adjust.`}
                  {gpsStatus.state === "error" && gpsStatus.message}
                  {gpsStatus.state === "idle" &&
                    "Click the map, drag the pin, or type coordinates."}
                </p>
              </div>

              <div className="coordinate-inputs">
                <div className="form-group">
                  <label htmlFor="latitude">Latitude</label>

                  <input
                    id="latitude"
                    name="latitude"
                    type="number"
                    step="any"
                    min="-90"
                    max="90"
                    placeholder="Example: 32.9595"
                    value={formData.latitude}
                    onChange={handleChange}
                    required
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
                    placeholder="Example: -116.5797"
                    value={formData.longitude}
                    onChange={handleChange}
                    required
                  />
                </div>
              </div>

              <LocationPicker
                latitude={hasValidCoordinates ? latitudeValue : null}
                longitude={hasValidCoordinates ? longitudeValue : null}
                onChange={(lat, lon) => {
                  setCoordinates(lat, lon);
                  setGpsStatus({ state: "idle" });
                }}
              />

              {hasValidCoordinates && regionName !== undefined && (
                <p className="region-hint">
                  {regionName
                    ? <>Region: <strong>{regionName}</strong></>
                    : "This spot is outside the San Diego County regions we track."}
                </p>
              )}
            </fieldset>

            <div className="form-group">
              <label htmlFor="animalCount">Number Spotted</label>

              <input
                id="animalCount"
                name="animalCount"
                type="number"
                min="1"
                step="1"
                value={formData.animalCount}
                onChange={handleChange}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="behavior">Behavior</label>

              <select
                id="behavior"
                name="behavior"
                value={formData.behavior}
                onChange={handleChange}
              >
                <option value="">Select behavior</option>
                <option value="FEEDING">Feeding</option>
                <option value="RESTING">Resting</option>
                <option value="MOVING">Moving</option>
                <option value="DRINKING">Drinking</option>
                <option value="HUNTING">Hunting</option>
                <option value="CALLING">Calling</option>
                <option value="NESTING">Nesting</option>
                <option value="MATING">Rutting/Mating</option>
                <option value="FLEEING">Fleeing</option>
                <option value="OTHER">Other</option>
              </select>
            </div>

            <div className="form-group full-width">
              <label htmlFor="notes">Notes</label>

              <textarea
                id="notes"
                name="notes"
                rows={5}
                placeholder="Describe what you saw..."
                value={formData.notes}
                onChange={handleChange}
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

          {success && (
            <p
              role="status"
              style={{
                color: "#245a3b",
                marginBottom: "16px",
                fontWeight: 700,
              }}
            >
              {success}
            </p>
          )}

          <button
            type="submit"
            className="primary-button"
            disabled={submitting}
          >
            {submitting ? "Submitting..." : "Submit Sighting"}
          </button>
        </form>
      </div>
    </main>
  );
}
