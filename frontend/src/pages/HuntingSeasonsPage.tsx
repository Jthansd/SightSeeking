import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { getHuntingSeasons, getSpeciesList, type HuntingSeasonRow } from "../api";
import type { SpeciesSummary } from "../types";
import { describeStatus, formatMonthDay, seasonStatus } from "../utils/seasons";
import "./SpeciesPages.css";

export default function HuntingSeasonsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const speciesFilter = searchParams.get("species") ?? "";
  const openOnly = searchParams.get("open") === "1";

  const [seasons, setSeasons] = useState<HuntingSeasonRow[]>([]);
  const [species, setSpecies] = useState<SpeciesSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    Promise.all([
      getHuntingSeasons(controller.signal),
      getSpeciesList(controller.signal),
    ])
      .then(([seasonData, speciesData]) => {
        setSeasons(seasonData);
        setSpecies(speciesData);
      })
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

  // The seasons endpoint returns species names; look up ids for links.
  const speciesIdByName = useMemo(
    () => new Map(species.map((s) => [s.common_name.toLowerCase(), s.id])),
    [species]
  );

  const speciesNames = useMemo(
    () => [...new Set(seasons.map((s) => s.species))].sort(),
    [seasons]
  );

  const rows = useMemo(
    () =>
      seasons
        .map((season) => ({
          season,
          status: seasonStatus(season.open_month_day, season.close_month_day),
        }))
        .filter(({ season }) => !speciesFilter || season.species === speciesFilter)
        .filter(({ status }) => !openOnly || status.state === "open"),
    [seasons, speciesFilter, openOnly]
  );

  const openCount = seasons.filter(
    (s) => seasonStatus(s.open_month_day, s.close_month_day).state === "open"
  ).length;

  return (
    <div className="species-page">
      <header className="explore-heading">
        <div>
          <p className="eyebrow">Wildlife Management</p>
          <h1>Hunting Seasons</h1>
          <p className="explore-subtitle">
            Approximate San Diego County seasons for game species. Dates change
            every year, so always confirm with the{" "}
            <a
              href="https://wildlife.ca.gov/Hunting"
              target="_blank"
              rel="noopener noreferrer"
            >
              California Department of Fish and Wildlife
            </a>{" "}
            before you go.
          </p>
        </div>
      </header>

      <form
        className="filters-bar card species-filters"
        onSubmit={(e) => e.preventDefault()}
      >
        <div className="filter-field">
          <label htmlFor="season-species">Species</label>
          <select
            id="season-species"
            value={speciesFilter}
            onChange={(e) => setParam("species", e.target.value)}
          >
            <option value="">All game species</option>
            {speciesNames.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </div>

        <label className="checkbox-field">
          <input
            type="checkbox"
            checked={openOnly}
            onChange={(e) => setParam("open", e.target.checked ? "1" : "")}
          />
          Open today only
        </label>
      </form>

      {loading && (
        <div className="status-card card" role="status">
          <p>Loading hunting seasons…</p>
        </div>
      )}

      {error && (
        <div className="status-card card" role="alert">
          <h3>Unable to load hunting seasons</h3>
          <p>{error}</p>
        </div>
      )}

      {!loading && !error && (
        <>
          <p className="results-count" role="status">
            {openCount} of {seasons.length} seasons are open today
          </p>

          {rows.length === 0 ? (
            <div className="status-card card">
              <h3>No seasons match</h3>
              <p>
                {openOnly
                  ? "None of these seasons are open today."
                  : "No seasons found for this species."}
              </p>
            </div>
          ) : (
            <section className="card stats-panel">
              <div className="table-scroll">
                <table className="seasons-table">
                  <thead>
                    <tr>
                      <th scope="col">Species</th>
                      <th scope="col">Zone</th>
                      <th scope="col">Method</th>
                      <th scope="col">Season</th>
                      <th scope="col">Status today</th>
                      <th scope="col">Notes</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map(({ season, status }) => {
                      const id = speciesIdByName.get(season.species.toLowerCase());

                      return (
                        <tr key={season.id}>
                          <th scope="row">
                            {id ? (
                              <Link to={`/species/${id}`}>{season.species}</Link>
                            ) : (
                              season.species
                            )}
                          </th>
                          <td>{season.zone}</td>
                          <td>{season.weapon || "—"}</td>
                          <td className="nowrap">
                            {formatMonthDay(season.open_month_day)} –{" "}
                            {formatMonthDay(season.close_month_day)}
                          </td>
                          <td>
                            <span className={`season-badge season-${status.state}`}>
                              <span aria-hidden="true">
                                {status.state === "open" ? "●" : "○"}
                              </span>{" "}
                              {describeStatus(status)}
                            </span>
                          </td>
                          <td>{season.notes || "—"}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
