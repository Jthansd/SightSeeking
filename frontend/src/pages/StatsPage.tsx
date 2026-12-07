import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getStats } from "../api";
import { BarList, MonthlyColumns, StatTile } from "../components/charts/Charts";
import { formatNumber } from "../components/charts/format";
import { BEHAVIOR_LABELS, type StatsResponse } from "../types";
import "./StatsPage.css";

export default function StatsPage() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showAllRegions, setShowAllRegions] = useState(false);

  useEffect(() => {
    const controller = new AbortController();

    getStats(controller.signal)
      .then(setStats)
      .catch((err) => {
        if (controller.signal.aborted) return;
        setError(err instanceof Error ? err.message : "Something went wrong");
      });

    return () => controller.abort();
  }, []);

  if (error) {
    return (
      <div className="stats-page">
        <div className="status-card card" role="alert">
          <h3>Unable to load statistics</h3>
          <p>{error}</p>
        </div>
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="stats-page">
        <div className="status-card card" role="status">
          <p>Loading statistics…</p>
        </div>
      </div>
    );
  }

  const { totals } = stats;
  const activeRegions = stats.regions.filter((r) => r.sightings > 0);
  const regionRows = showAllRegions ? stats.regions : activeRegions;
  const thisMonth = stats.monthly[stats.monthly.length - 1];

  return (
    <div className="stats-page">
      <header className="stats-heading">
        <p className="eyebrow">Community Data</p>
        <h1>Wildlife Statistics</h1>
        <p className="explore-subtitle">
          What the Sight Seeking community has been spotting across San Diego
          County. Counts include public sightings only.
        </p>
      </header>

      <section className="stat-tiles" aria-label="Totals">
        <StatTile label="Sightings reported" value={totals.sightings} hero />
        <StatTile label="Animals counted" value={totals.animals} />
        <StatTile label="Species observed" value={totals.species} />
        <StatTile label="Active regions" value={totals.regions} />
        <StatTile label="Contributors" value={totals.contributors} />
      </section>

      <section className="card stats-panel stats-panel-wide">
        <div className="stats-panel-heading">
          <div>
            <h2>Monthly sightings</h2>
            <p className="stats-panel-subtitle">
              Sightings per month, last 12 months
              {thisMonth
                ? ` · ${formatNumber(thisMonth.sightings)} so far this month`
                : ""}
            </p>
          </div>
        </div>
        <MonthlyColumns title="Monthly sightings" data={stats.monthly} />
      </section>

      <div className="stats-grid">
        <section className="card stats-panel">
          <div className="stats-panel-heading">
            <div>
              <h2>Most spotted species</h2>
              <p className="stats-panel-subtitle">
                Top {stats.top_species.length} by number of sightings
              </p>
            </div>
            <Link to="/species" className="text-link">
              All species
            </Link>
          </div>

          <BarList
            title="Most spotted species"
            data={stats.top_species.map((s) => ({
              key: s.id ?? s.name,
              label: s.name,
              value: s.sightings,
              href: s.id ? `/species/${s.id}` : undefined,
              detail: `${formatNumber(s.animals)} animals counted`,
            }))}
            emptyMessage="No species have been reported yet."
          />
        </section>

        <section className="card stats-panel">
          <div className="stats-panel-heading">
            <div>
              <h2>Regional activity</h2>
              <p className="stats-panel-subtitle">
                Sightings by region · {activeRegions.length} of{" "}
                {stats.regions.length} regions active
              </p>
            </div>
            <button
              type="button"
              className="text-link"
              onClick={() => setShowAllRegions((v) => !v)}
            >
              {showAllRegions ? "Active only" : "Show all"}
            </button>
          </div>

          <BarList
            title="Sightings by region"
            data={regionRows.map((r) => ({
              key: r.id,
              label: r.name,
              value: r.sightings,
              href: `/sightings?region=${r.id}`,
              detail: `${r.species} species · ${r.region_type}`,
            }))}
            emptyMessage="No regional activity yet."
          />
        </section>

        <section className="card stats-panel">
          <div className="stats-panel-heading">
            <div>
              <h2>Observed behavior</h2>
              <p className="stats-panel-subtitle">
                Sightings by recorded behavior
              </p>
            </div>
          </div>

          <BarList
            title="Sightings by behavior"
            data={stats.behaviors.map((b) => ({
              key: b.behavior,
              label: BEHAVIOR_LABELS[b.behavior] ?? b.behavior,
              value: b.sightings,
              href: `/sightings?behavior=${b.behavior}`,
            }))}
            emptyMessage="No behaviors recorded yet."
          />
        </section>
      </div>
    </div>
  );
}
