import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { getSpeciesList } from "../api";
import { getSpeciesImage } from "../data/speciesImages";
import type { SpeciesSummary } from "../types";
import "./SpeciesPages.css";

type Sort = "name" | "sightings";

export default function SpeciesListPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const query = searchParams.get("q") ?? "";
  const category = searchParams.get("category") ?? "";
  const sort: Sort = searchParams.get("sort") === "sightings" ? "sightings" : "name";

  const [species, setSpecies] = useState<SpeciesSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    getSpeciesList(controller.signal)
      .then(setSpecies)
      .catch((err) => {
        if (controller.signal.aborted) return;
        setError(err instanceof Error ? err.message : "Something went wrong");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, []);

  function setParam(key: string, value: string) {
    const params = new URLSearchParams(searchParams);
    if (value) params.set(key, value);
    else params.delete(key);
    setSearchParams(params, { replace: true });
  }

  const categories = useMemo(
    () => [...new Set(species.map((s) => s.category))].sort(),
    [species]
  );

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();

    return species
      .filter((s) => !category || s.category === category)
      .filter(
        (s) =>
          !q ||
          s.common_name.toLowerCase().includes(q) ||
          s.scientific_name.toLowerCase().includes(q)
      )
      .sort((a, b) =>
        sort === "sightings"
          ? b.sighting_count - a.sighting_count ||
            a.common_name.localeCompare(b.common_name)
          : a.common_name.localeCompare(b.common_name)
      );
  }, [species, query, category, sort]);

  return (
    <div className="species-page">
      <header className="explore-heading">
        <div>
          <p className="eyebrow">Field Guide</p>
          <h1>Species of San Diego County</h1>
          <p className="explore-subtitle">
            Learn about the wildlife the community reports, and see where and
            when each species has been spotted.
          </p>
        </div>
      </header>

      <form
        className="filters-bar card species-filters"
        role="search"
        onSubmit={(e) => e.preventDefault()}
      >
        <div className="filter-field filter-search">
          <label htmlFor="species-q">Search</label>
          <input
            id="species-q"
            type="search"
            placeholder="Common or scientific name…"
            value={query}
            onChange={(e) => setParam("q", e.target.value)}
          />
        </div>

        <div className="filter-field">
          <label htmlFor="species-category">Category</label>
          <select
            id="species-category"
            value={category}
            onChange={(e) => setParam("category", e.target.value)}
          >
            <option value="">All categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-field">
          <label htmlFor="species-sort">Sort by</label>
          <select
            id="species-sort"
            value={sort}
            onChange={(e) =>
              setParam("sort", e.target.value === "name" ? "" : e.target.value)
            }
          >
            <option value="name">Name (A–Z)</option>
            <option value="sightings">Most sightings</option>
          </select>
        </div>
      </form>

      {loading && (
        <div className="status-card card" role="status">
          <p>Loading species…</p>
        </div>
      )}

      {error && (
        <div className="status-card card" role="alert">
          <h3>Unable to load species</h3>
          <p>{error}</p>
        </div>
      )}

      {!loading && !error && (
        <>
          <p className="results-count" role="status">
            {visible.length} of {species.length} species
          </p>

          {visible.length === 0 ? (
            <div className="status-card card">
              <h3>No species match</h3>
              <p>Try a different name or category.</p>
            </div>
          ) : (
            <ul className="species-grid">
              {visible.map((s) => {
                const photo = getSpeciesImage(s.common_name);

                return (
                  <li key={s.id}>
                    <Link to={`/species/${s.id}`} className="species-tile card">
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
                        <span className="tag">{s.category}</span>
                        <h3>{s.common_name}</h3>
                        <p className="species-sci">{s.scientific_name}</p>
                        <p className="species-tile-meta">
                          {s.sighting_count === 0
                            ? "No sightings yet"
                            : `${s.sighting_count} ${s.sighting_count === 1 ? "sighting" : "sightings"}`}
                          {s.is_game_species && " · Game species"}
                        </p>
                      </div>
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
