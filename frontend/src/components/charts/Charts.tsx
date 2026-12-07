import { Link } from "react-router-dom";
import type { ReactNode } from "react";
import type { MonthlyCount } from "../../types";
import { formatNumber } from "./format";
import "./Charts.css";

/* ---------------------------------------------------------
   Shared helpers
   --------------------------------------------------------- */

function plural(count: number, word: string) {
  return `${formatNumber(count)} ${word}${count === 1 ? "" : "s"}`;
}

// Round an axis maximum up to a clean value (1, 2, 5 × 10^n).
function niceMax(value: number) {
  if (value <= 4) return Math.max(value, 1);
  const magnitude = 10 ** Math.floor(Math.log10(value));
  for (const step of [1, 2, 5, 10]) {
    if (value <= step * magnitude) return step * magnitude;
  }
  return 10 * magnitude;
}

function TableView({
  caption,
  headers,
  rows,
}: {
  caption: string;
  headers: string[];
  rows: (string | number)[][];
}) {
  return (
    <details className="chart-table">
      <summary>Show as table</summary>
      <table>
        <caption className="visually-hidden">{caption}</caption>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) =>
                j === 0 ? (
                  <th key={j} scope="row">
                    {cell}
                  </th>
                ) : (
                  <td key={j}>
                    {typeof cell === "number" ? formatNumber(cell) : cell}
                  </td>
                )
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}

/* ---------------------------------------------------------
   Stat tile: a single headline number
   --------------------------------------------------------- */

export function StatTile({
  label,
  value,
  hero = false,
}: {
  label: string;
  value: number;
  hero?: boolean;
}) {
  return (
    <div className={`stat-tile card ${hero ? "stat-tile-hero" : ""}`}>
      <span className="stat-tile-label">{label}</span>
      <span className="stat-tile-value">{formatNumber(value)}</span>
    </div>
  );
}

/* ---------------------------------------------------------
   Ranked horizontal bars (one series)
   --------------------------------------------------------- */

export type BarDatum = {
  key: string | number;
  label: string;
  value: number;
  href?: string;
  // Shown in the hover tooltip, e.g. "12 animals".
  detail?: string;
};

export function BarList({
  title,
  data,
  unit = "sighting",
  emptyMessage = "No data yet.",
}: {
  title: string;
  data: BarDatum[];
  unit?: string;
  emptyMessage?: string;
}) {
  const max = Math.max(...data.map((d) => d.value), 0);

  if (data.length === 0 || max === 0) {
    return <p className="chart-empty">{emptyMessage}</p>;
  }

  return (
    <div className="bar-list-wrap">
      <ul className="bar-list" aria-label={title}>
        {data.map((d) => {
          const label: ReactNode = d.href ? (
            <Link to={d.href}>{d.label}</Link>
          ) : (
            d.label
          );
          const tip = [plural(d.value, unit), d.detail].filter(Boolean).join(" · ");

          return (
            <li key={d.key} className="bar-row">
              <span className="bar-label">{label}</span>
              <span
                className="bar-track"
                tabIndex={0}
                aria-label={`${d.label}: ${tip}`}
              >
                {d.value > 0 && (
                  <span
                    className="bar-fill"
                    style={{ width: `${(d.value / max) * 100}%` }}
                  />
                )}
                <span className="bar-value">{formatNumber(d.value)}</span>
                <span className="chart-tooltip" role="tooltip">
                  <strong>{d.label}</strong>
                  {tip}
                </span>
              </span>
            </li>
          );
        })}
      </ul>

      <TableView
        caption={title}
        headers={["Name", unit[0].toUpperCase() + unit.slice(1) + "s"]}
        rows={data.map((d) => [d.label, d.value])}
      />
    </div>
  );
}

/* ---------------------------------------------------------
   Monthly columns (one series, last 12 months)
   --------------------------------------------------------- */

function monthLabel(month: string, style: "short" | "long") {
  const [year, m] = month.split("-").map(Number);
  const date = new Date(Date.UTC(year, m - 1, 1));
  return date.toLocaleDateString(undefined, {
    month: style === "short" ? "short" : "long",
    year: style === "long" ? "numeric" : undefined,
    timeZone: "UTC",
  });
}

export function MonthlyColumns({
  title,
  data,
}: {
  title: string;
  data: MonthlyCount[];
}) {
  const rawMax = Math.max(...data.map((d) => d.sightings), 0);
  const axisMax = niceMax(rawMax);
  const ticks = [0, axisMax / 2, axisMax].filter(
    (t, i, all) => Number.isInteger(t) && all.indexOf(t) === i
  );
  // Label only the busiest month directly; the axis and tooltips carry the rest.
  const peakIndex = data.findIndex((d) => d.sightings === rawMax);

  return (
    <div className="column-chart-wrap">
      <div className="column-chart" role="list" aria-label={title}>
        <div className="column-axis" aria-hidden="true">
          {[...ticks].reverse().map((t) => (
            <span
              key={t}
              className="column-tick"
              style={{ bottom: `${(t / axisMax) * 100}%` }}
            >
              {formatNumber(t)}
            </span>
          ))}
        </div>

        <div className="column-plot">
          <div className="column-grid" aria-hidden="true">
            {ticks.map((t) => (
              <span
                key={t}
                className="column-gridline"
                style={{ bottom: `${(t / axisMax) * 100}%` }}
              />
            ))}
          </div>

          {data.map((d, i) => (
            <div
              key={d.month}
              className="column-slot"
              role="listitem"
              tabIndex={0}
              aria-label={`${monthLabel(d.month, "long")}: ${plural(d.sightings, "sighting")}`}
            >
              <div className="column-bar-area">
                {d.sightings > 0 && (
                  <span
                    className="column-bar"
                    style={{ height: `${(d.sightings / axisMax) * 100}%` }}
                  >
                    {i === peakIndex && rawMax > 0 && (
                      <span className="column-cap-label">
                        {formatNumber(d.sightings)}
                      </span>
                    )}
                  </span>
                )}
                <span className="chart-tooltip" role="tooltip">
                  <strong>{monthLabel(d.month, "long")}</strong>
                  {plural(d.sightings, "sighting")} ·{" "}
                  {plural(d.animals, "animal")}
                </span>
              </div>
              <span className="column-month" aria-hidden="true">
                {monthLabel(d.month, "short")}
              </span>
            </div>
          ))}
        </div>
      </div>

      <TableView
        caption={title}
        headers={["Month", "Sightings", "Animals"]}
        rows={data.map((d) => [monthLabel(d.month, "long"), d.sightings, d.animals])}
      />
    </div>
  );
}
