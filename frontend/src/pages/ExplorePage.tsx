import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { getRegions, getSightings, getSpeciesList } from "../api";
import SightingCard from "../components/SightingCard";
import SightingFiltersBar from "../components/SightingFiltersBar";
import SightingsMap from "../components/SightingsMap";
import {
  EMPTY_FILTERS,
  type PublicSighting,
  type Region,
  type SightingFilters,
  type SpeciesSummary,
} from "../types";
import "./ExplorePage.css";

type View = "map" | "list";

const PAGE_SIZE = 12;

export default function ExplorePage() {
  const [searchParams, setSearchParams] = useSearchParams();

  // The URL is the source of truth for filters, so filtered views can be
  // bookmarked, shared, and restored with the back button.
  // Keyed on the filter values only, so switching map/list doesn't refetch.
  const filterKey = JSON.stringify(
    Object.keys(EMPTY_FILTERS).map((key) => searchParams.get(key) ?? "")
  );
  const filters = useMemo<SightingFilters>(() => {
    const values: string[] = JSON.parse(filterKey);
    const result = { ...EMPTY_FILTERS };
    (Object.keys(result) as (keyof SightingFilters)[]).forEach((key, i) => {
      result[key] = values[i];
    });
    return result;
  }, [filterKey]);

  const setFilters = useCallback(
    (next: SightingFilters) => {
      const params = new URLSearchParams();
      for (const [key, value] of Object.entries(next)) {
        if (value) params.set(key, value);
      }
      const view = searchParams.get("view");
      if (view) params.set("view", view);
      setSearchParams(params, { replace: true });
    },
    [searchParams, setSearchParams]
  );

  const view: View = searchParams.get("view") === "list" ? "list" : "map";

  function setView(next: View) {
    const params = new URLSearchParams(searchParams);
    if (next === "map") params.delete("view");
    else params.set("view", next);
    setSearchParams(params, { replace: true });
  }

  const [species, setSpecies] = useState<SpeciesSummary[]>([]);
  const [regions, setRegions] = useState<Region[]>([]);
  // Each result remembers which filters produced it, so "loading" is simply
  // "the latest result is for different filters".
  const [result, setResult] = useState<{
    key: string;
    sightings: PublicSighting[];
    error: string | null;
  } | null>(null);
  const [paging, setPaging] = useState({ key: "", count: PAGE_SIZE });

  const loading = result?.key !== filterKey;
  // While new results load, keep showing the previous ones.
  const sightings = result?.sightings ?? [];
  const error = loading ? null : result.error;
  const visibleCount = paging.key === filterKey ? paging.count : PAGE_SIZE;

  // Dropdown options load once.
  useEffect(() => {
    const controller = new AbortController();

    Promise.all([
      getSpeciesList(controller.signal),
      getRegions(controller.signal),
    ])
      .then(([speciesData, regionData]) => {
        setSpecies(speciesData);
        setRegions(regionData);
      })
      .catch((err) => {
        if (!controller.signal.aborted) console.error(err);
      });

    return () => controller.abort();
  }, []);

  // Results reload whenever the filters change.
  useEffect(() => {
    const controller = new AbortController();
    const key = filterKey;

    getSightings(filters, controller.signal)
      .then((data) => setResult({ key, sightings: data, error: null }))
      .catch((err) => {
        if (controller.signal.aborted) return;
        setResult({
          key,
          sightings: [],
          error: err instanceof Error ? err.message : "Something went wrong",
        });
      });

    return () => controller.abort();
  }, [filters, filterKey]);

  const hasFilters = Object.values(filters).some(Boolean);

  return (
    <div className="explore-page">
      <header className="explore-heading">
        <div>
          <p className="eyebrow">Explore</p>
          <h1>Wildlife Sightings</h1>
          <p className="explore-subtitle">
            Search community sightings by species, region, date and behavior.
          </p>
        </div>

        <div className="view-toggle" role="group" aria-label="Result view">
          <button
            type="button"
            className={view === "map" ? "active" : ""}
            aria-pressed={view === "map"}
            onClick={() => setView("map")}
          >
            Map
          </button>
          <button
            type="button"
            className={view === "list" ? "active" : ""}
            aria-pressed={view === "list"}
            onClick={() => setView("list")}
          >
            List
          </button>
        </div>
      </header>

      <SightingFiltersBar
        filters={filters}
        onChange={setFilters}
        species={species}
        regions={regions}
      />

      <p className="results-count" role="status" aria-live="polite">
        {loading
          ? "Searching…"
          : error
            ? ""
            : `${sightings.length} ${sightings.length === 1 ? "sighting" : "sightings"}${hasFilters ? " match your filters" : ""}`}
      </p>

      {error && (
        <div className="status-card card" role="alert">
          <h3>Unable to load sightings</h3>
          <p>{error}</p>
        </div>
      )}

      {!error && view === "map" && (
        <div className="map-card card explore-map-card">
          <SightingsMap
            sightings={sightings}
            fitToSightings
            className="explore-map"
          />
        </div>
      )}

      {!error && !loading && sightings.length === 0 && (
        <div className="status-card card">
          <h3>No sightings found</h3>
          <p>
            {hasFilters
              ? "Try widening the date range or clearing a filter."
              : "No sightings have been reported yet."}
          </p>
        </div>
      )}

      {!error && sightings.length > 0 && (
        <section className="section-block">
          {view === "map" && <h2 className="explore-list-title">Results</h2>}

          <div className="sightings-grid">
            {sightings.slice(0, visibleCount).map((s) => (
              <SightingCard key={s.id} sighting={s} />
            ))}
          </div>

          {visibleCount < sightings.length && (
            <div className="load-more">
              <button
                type="button"
                className="secondary-button"
                onClick={() =>
                  setPaging({ key: filterKey, count: visibleCount + PAGE_SIZE })
                }
              >
                Show more ({sightings.length - visibleCount} remaining)
              </button>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
