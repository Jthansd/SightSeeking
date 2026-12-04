import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, getSpeciesDetail } from "../api";
import { BarList, MonthlyColumns, StatTile } from "../components/charts/Charts";
import SightingCard, { SpeciesPhotograph } from "../components/SightingCard";
import SightingsMap from "../components/SightingsMap";
import { getSpeciesImage } from "../data/speciesImages";
import { BEHAVIOR_LABELS, type SpeciesDetail } from "../types";
import "./SpeciesPages.css";

// "10-11" -> "Oct 11"
function formatMonthDay(value: string) {
  const [month, day] = value.split("-").map(Number);
  if (!month || !day) return value;

  return new Date(Date.UTC(2000, month - 1, day)).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

function formatDate(value: string | null) {
  return value
    ? new Date(value).toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
      })
    : "—";
}

export default function SpeciesDetailPage() {
  const { id } = useParams();
  const speciesId = Number(id);

  const validId = Number.isInteger(speciesId) && speciesId > 0;

  type LoadError = { message: string; notFound: boolean };

  // Results are tagged with the id they belong to, so navigating between
  // species never shows the previous species' data.
  const [result, setResult] = useState<{
    id: number;
    species: SpeciesDetail | null;
    error: LoadError | null;
  } | null>(null);

  useEffect(() => {
    if (!validId) return;

    const controller = new AbortController();

    getSpeciesDetail(speciesId, controller.signal)
      .then((data) => setResult({ id: speciesId, species: data, error: null }))
      .catch((err) => {
        if (controller.signal.aborted) return;
        setResult({
          id: speciesId,
          species: null,
          error: {
            message: err instanceof Error ? err.message : "Something went wrong",
            notFound: err instanceof ApiError && err.status === 404,
          },
        });
      });

    return () => controller.abort();
  }, [speciesId, validId]);

  const current = result?.id === speciesId ? result : null;
  const species = current?.species ?? null;
  const error: LoadError | null = !validId
    ? { message: "Species not found.", notFound: true }
    : (current?.error ?? null);

  if (error) {
    return (
      <div className="species-page">
        <div className="status-card card" role="alert">
          <h3>{error.notFound ? "Species not found" : "Unable to load species"}</h3>
          <p>{error.notFound ? "We couldn't find that species." : error.message}</p>
          <Link to="/species" className="text-link">
            Back to all species
          </Link>
        </div>
      </div>
    );
  }

  if (!species) {
    return (
      <div className="species-page">
        <div className="status-card card" role="status">
          <p>Loading species…</p>
        </div>
      </div>
    );
  }

  const photo = getSpeciesImage(species.common_name);
  const { stats } = species;

  return (
    <div className="species-page species-detail">
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link to="/species">Species</Link>
        <span aria-hidden="true"> / </span>
        <span aria-current="page">{species.common_name}</span>
      </nav>

      <section className="species-hero card">
        <div className="species-hero-photo">
          <SpeciesPhotograph photo={photo} />
        </div>

        <div className="species-hero-body">
          <div className="species-tags">
            <span className="tag">{species.category}</span>
            {species.is_game_species && <span className="tag">Game species</span>}
            <span className="tag tag-status">{species.conservation_status}</span>
          </div>

          <h1>{species.common_name}</h1>
          <p className="species-sci species-sci-large">{species.scientific_name}</p>

          {species.description && (
            <p className="species-description">{species.description}</p>
          )}

          <div className="hero-actions">
            <Link to={`/sightings?species=${species.id}`} className="button primary-button">
              Explore these sightings
            </Link>
            <Link to="/report" className="button secondary-button">
              Report a sighting
            </Link>
          </div>
        </div>
      </section>

      <section className="stat-tiles" aria-label={`${species.common_name} totals`}>
        <StatTile label="Sightings" value={stats.sighting_count} />
        <StatTile label="Animals counted" value={stats.animal_count} />
        <StatTile label="Regions" value={stats.region_count} />
        <div className="stat-tile card">
          <span className="stat-tile-label">Last seen</span>
          <span className="stat-tile-value stat-tile-date">
            {formatDate(stats.last_seen)}
          </span>
        </div>
      </section>

      {stats.sighting_count === 0 ? (
        <div className="status-card card">
          <h3>No sightings yet</h3>
          <p>
            Nobody has reported a {species.common_name} yet. Be the first!
          </p>
        </div>
      ) : (
        <>
          <section className="card stats-panel stats-panel-wide">
            <h2>Where it has been seen</h2>
            <SightingsMap
              sightings={species.recent_sightings}
              fitToSightings
              className="species-map"
            />
          </section>

          <div className="stats-grid">
            <section className="card stats-panel">
              <h2>Sightings by month</h2>
              <p className="stats-panel-subtitle">Last 12 months</p>
              <MonthlyColumns
                title={`${species.common_name} sightings by month`}
                data={species.monthly}
              />
            </section>

            <section className="card stats-panel">
              <h2>Top regions</h2>
              <BarList
                title={`${species.common_name} sightings by region`}
                data={species.top_regions.map((r) => ({
                  key: r.id,
                  label: r.name,
                  value: r.sightings,
                  href: `/sightings?species=${species.id}&region=${r.id}`,
                }))}
                emptyMessage="No region information yet."
              />

              <h2 className="stats-subheading">Observed behavior</h2>
              <BarList
                title={`${species.common_name} sightings by behavior`}
                data={species.behaviors.map((b) => ({
                  key: b.behavior,
                  label: BEHAVIOR_LABELS[b.behavior] ?? b.behavior,
                  value: b.sightings,
                }))}
                emptyMessage="No behaviors recorded yet."
              />
            </section>
          </div>
        </>
      )}

      {species.hunting_seasons.length > 0 && (
        <section className="card stats-panel">
          <h2>Hunting seasons</h2>
          <p className="stats-panel-subtitle">
            Simplified for reference. Always check current California
            regulations before hunting.
          </p>
          <div className="table-scroll">
            <table className="seasons-table">
              <thead>
                <tr>
                  <th scope="col">Zone</th>
                  <th scope="col">Method</th>
                  <th scope="col">Opens</th>
                  <th scope="col">Closes</th>
                  <th scope="col">Notes</th>
                </tr>
              </thead>
              <tbody>
                {species.hunting_seasons.map((h) => (
                  <tr key={h.id}>
                    <td>{h.zone}</td>
                    <td>{h.weapon || "—"}</td>
                    <td>{formatMonthDay(h.open_month_day)}</td>
                    <td>{formatMonthDay(h.close_month_day)}</td>
                    <td>{h.notes || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {species.recent_sightings.length > 0 && (
        <section className="section-block">
          <div className="section-heading">
            <div>
              <p className="eyebrow">Latest Activity</p>
              <h2>Recent sightings</h2>
            </div>
            <Link to={`/sightings?species=${species.id}&view=list`} className="text-link">
              View all
            </Link>
          </div>

          <div className="sightings-grid">
            {species.recent_sightings.slice(0, 6).map((s) => (
              <SightingCard key={s.id} sighting={s} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
