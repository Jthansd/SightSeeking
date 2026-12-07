import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { getRegions, getSightings, lookupRegion } from "../api";
import { getSpeciesImage } from "../data/speciesImages";
import type { PublicSighting, Region } from "../types";
import "./SpeciesPages.css";

const MONTHS = Array.from({ length: 12 }, (_, i) =>
  new Date(2000, i, 1).toLocaleDateString(undefined, { month: "long" })
);

type FinderResult = {
  key: string;
  name: string;
  speciesId: number | null;
  scientificName: string | null;
  category: string | null;
  sightings: number;
  animals: number;
  lastSeen: string;
};

type LocateState =
  | { state: "idle" }
  | { state: "locating" }
  | { state: "error"; message: string };

function seenAt(s: PublicSighting) {
  return s.observed_at || s.timestamp;
}

export default function FinderPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const regionId = searchParams.get("region") ?? "";
  const month = searchParams.get("month") ?? ""; // "1".."12" or ""

  const [regions, setRegions] = useState<Region[]>([]);
  const [locate, setLocate] = useState<LocateState>({ state: "idle" });
  const [result, setResult] = useState<{
    regionId: string;
    sightings: PublicSighting[];
    error: string | null;
  } | null>(null);

  function setParam(key: string, value: string) {
    const params = new URLSearchParams(searchParams);
    if (value) params.set(key, value);
    else params.delete(key);
    setSearchParams(params, { replace: true });
  }

  useEffect(() => {
    const controller = new AbortController();
    getRegions(controller.signal)
      .then(setRegions)
      .catch((err) => {
        if (!controller.signal.aborted) console.error(err);
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!regionId) return;

    const controller = new AbortController();

    getSightings({ region: regionId }, controller.signal)
      .then((data) => setResult({ regionId, sightings: data, error: null }))
      .catch((err) => {
        if (controller.signal.aborted) return;
        setResult({
          regionId,
          sightings: [],
          error: err instanceof Error ? err.message : "Something went wrong",
        });
      });

    return () => controller.abort();
  }, [regionId]);

  const current = regionId && result?.regionId === regionId ? result : null;
  const loading = Boolean(regionId) && !current;
  const region = regions.find((r) => String(r.id) === regionId);

  // Group the region's sightings by species, optionally for one month of
  // the year (any year), most-reported first.
  const species = useMemo<FinderResult[]>(() => {
    if (!current) return [];

    const groups = new Map<string, FinderResult>();

    for (const s of current.sightings) {
      if (month && new Date(seenAt(s)).getMonth() + 1 !== Number(month)) continue;

      const name = s.common_name || "Unidentified";
      const key = s.species_id ? `id-${s.species_id}` : name.toLowerCase();
      const group = groups.get(key) ?? {
        key,
        name,
        speciesId: s.species_id,
        scientificName: s.scientific_name,
        category: s.category,
        sightings: 0,
        animals: 0,
        lastSeen: seenAt(s),
      };

      group.sightings += 1;
      group.animals += s.animal_count ?? 0;
      if (seenAt(s) > group.lastSeen) group.lastSeen = seenAt(s);
      groups.set(key, group);
    }

    return [...groups.values()].sort(
      (a, b) => b.sightings - a.sightings || a.name.localeCompare(b.name)
    );
  }, [current, month]);

  function detectMyRegion() {
    if (!("geolocation" in navigator)) {
      setLocate({ state: "error", message: "This browser can't share its location." });
      return;
    }

    setLocate({ state: "locating" });

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        try {
          const found = await lookupRegion(
            position.coords.latitude,
            position.coords.longitude
          );

          if (!found) {
            setLocate({
              state: "error",
              message:
                "You're outside the San Diego County regions we track. Choose a region instead.",
            });
            return;
          }

          setLocate({ state: "idle" });
          setParam("region", String(found.id));
        } catch {
          setLocate({ state: "error", message: "Couldn't look up your region." });
        }
      },
      (error) => {
        setLocate({
          state: "error",
          message:
            error.code === error.PERMISSION_DENIED
              ? "Location permission was denied. Choose a region instead."
              : "Couldn't detect your location. Choose a region instead.",
        });
      },
      { enableHighAccuracy: false, timeout: 15000, maximumAge: 300000 }
    );
  }

  const exploreLink = (speciesId: number | null) => {
    const params = new URLSearchParams({ region: regionId, view: "list" });
    if (speciesId) params.set("species", String(speciesId));
    return `/sightings?${params}`;
  };

  return (
    <div className="species-page">
      <header className="explore-heading">
        <div>
          <p className="eyebrow">Finder</p>
          <h1>What could I see here?</h1>
          <p className="explore-subtitle">
            Pick a region (or use your location) to see which species the
            community has spotted there. Narrow it to a month to plan a trip.
          </p>
        </div>
      </header>

      <form
        className="filters-bar card finder-controls"
        onSubmit={(e) => e.preventDefault()}
      >
        <div className="filter-field">
          <label htmlFor="finder-region">Region</label>
          <select
            id="finder-region"
            value={regionId}
            onChange={(e) => setParam("region", e.target.value)}
          >
            <option value="">Choose a region…</option>
            {regions.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-field">
          <label htmlFor="finder-month">Month</label>
          <select
            id="finder-month"
            value={month}
            onChange={(e) => setParam("month", e.target.value)}
          >
            <option value="">Any month</option>
            {MONTHS.map((name, i) => (
              <option key={name} value={i + 1}>
                {name}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-actions">
          <button
            type="button"
            className="secondary-button"
            onClick={detectMyRegion}
            disabled={locate.state === "locating"}
          >
            {locate.state === "locating" ? "Locating…" : "Use my location"}
          </button>
        </div>
      </form>

      {locate.state === "error" && (
        <p className="gps-status gps-status-error finder-message" role="alert">
          {locate.message}
        </p>
      )}

      {!regionId && (
        <div className="status-card card">
          <h3>Choose a region to start</h3>
          <p>
            San Diego County is split into {regions.length || 18} regions, from
            the coast to the mountains and desert.
          </p>
        </div>
      )}

      {loading && (
        <div className="status-card card" role="status">
          <p>Finding species…</p>
        </div>
      )}

      {current?.error && (
        <div className="status-card card" role="alert">
          <h3>Unable to load sightings</h3>
          <p>{current.error}</p>
        </div>
      )}

      {current && !current.error && region && (
        <section className="section-block">
          <div className="section-heading">
            <div>
              <p className="eyebrow">
                {region.region_type}
                {region.elevation_ft != null &&
                  ` · about ${region.elevation_ft.toLocaleString()} ft`}
              </p>
              <h2>
                {region.name}
                {month ? ` in ${MONTHS[Number(month) - 1]}` : ""}
              </h2>
              <p className="results-count">
                {species.length === 0
                  ? "No species reported yet"
                  : `${species.length} ${species.length === 1 ? "species" : "species"} reported`}
              </p>
            </div>
            {current.sightings.length > 0 && (
              <Link to={exploreLink(null)} className="text-link">
                See all sightings here
              </Link>
            )}
          </div>

          {species.length === 0 ? (
            <div className="status-card card">
              <h3>Nothing reported{month ? " for this month" : ""} yet</h3>
              <p>
                {month
                  ? "Try another month, or any month."
                  : "Be the first to report a sighting in this region."}
              </p>
              <Link to="/report" className="button primary-button">
                Report a sighting
              </Link>
            </div>
          ) : (
            <ul className="species-grid">
              {species.map((s) => {
                const photo = getSpeciesImage(s.name);

                return (
                  <li key={s.key}>
                    <article className="species-tile card">
                      {photo ? (
                        <img
                          src={import.meta.env.BASE_URL + photo.src.replace(/^\/+/, "")}
                          alt=""
                          loading="lazy"
                          decoding="async"
                          className="species-tile-photo"
                        />
                      ) : (
                        <div className="species-tile-photo species-tile-photo-empty" />
                      )}

                      <div className="species-tile-body">
                        {s.category && <span className="tag">{s.category}</span>}
                        <h3>
                          {s.speciesId ? (
                            <Link to={`/species/${s.speciesId}`}>{s.name}</Link>
                          ) : (
                            s.name
                          )}
                        </h3>
                        {s.scientificName && (
                          <p className="species-sci">{s.scientificName}</p>
                        )}
                        <p className="species-tile-meta">
                          {s.sightings} {s.sightings === 1 ? "sighting" : "sightings"} ·{" "}
                          {s.animals} {s.animals === 1 ? "animal" : "animals"}
                          <br />
                          Last seen {new Date(s.lastSeen).toLocaleDateString()}
                        </p>
                        <Link to={exploreLink(s.speciesId)} className="text-link">
                          View sightings
                        </Link>
                      </div>
                    </article>
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}
