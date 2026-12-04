import { useEffect, useState } from "react";
import {
  BEHAVIOR_LABELS,
  EMPTY_FILTERS,
  type Region,
  type SightingFilters,
  type SpeciesSummary,
} from "../types";

type Props = {
  filters: SightingFilters;
  onChange: (filters: SightingFilters) => void;
  species: SpeciesSummary[];
  regions: Region[];
};

export default function SightingFiltersBar({
  filters,
  onChange,
  species,
  regions,
}: Props) {
  // The search box updates the filters after the user pauses typing,
  // so every keystroke doesn't trigger a request.
  const [search, setSearch] = useState(filters.q);
  const [syncedQ, setSyncedQ] = useState(filters.q);

  // Keep the box in step when the search changes elsewhere (back button,
  // "Clear filters"). Adjusting state during render avoids an extra effect.
  if (filters.q !== syncedQ) {
    setSyncedQ(filters.q);
    setSearch(filters.q);
  }

  useEffect(() => {
    if (search === filters.q) return;

    const timer = setTimeout(() => onChange({ ...filters, q: search }), 350);
    return () => clearTimeout(timer);
  }, [search, filters, onChange]);

  const categories = [...new Set(species.map((s) => s.category))].sort();

  // Narrow the species list to the chosen category.
  const speciesOptions = filters.category
    ? species.filter((s) => s.category === filters.category)
    : species;

  function update(field: keyof SightingFilters, value: string) {
    const next = { ...filters, [field]: value };

    // A species outside the newly chosen category would match nothing.
    if (field === "category" && value && filters.species) {
      const chosen = species.find((s) => String(s.id) === filters.species);
      if (chosen && chosen.category !== value) next.species = "";
    }

    onChange(next);
  }

  const activeCount = Object.values(filters).filter(Boolean).length;

  return (
    <form
      className="filters-bar card"
      role="search"
      onSubmit={(e) => {
        e.preventDefault();
        onChange({ ...filters, q: search });
      }}
    >
      <div className="filter-field filter-search">
        <label htmlFor="filter-q">Search</label>
        <input
          id="filter-q"
          type="search"
          placeholder="Species, notes or place…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="filter-field">
        <label htmlFor="filter-category">Category</label>
        <select
          id="filter-category"
          value={filters.category}
          onChange={(e) => update("category", e.target.value)}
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
        <label htmlFor="filter-species">Species</label>
        <select
          id="filter-species"
          value={filters.species}
          onChange={(e) => update("species", e.target.value)}
        >
          <option value="">All species</option>
          {speciesOptions.map((s) => (
            <option key={s.id} value={s.id}>
              {s.common_name}
            </option>
          ))}
        </select>
      </div>

      <div className="filter-field">
        <label htmlFor="filter-region">Region</label>
        <select
          id="filter-region"
          value={filters.region}
          onChange={(e) => update("region", e.target.value)}
        >
          <option value="">All regions</option>
          {regions.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </select>
      </div>

      <div className="filter-field">
        <label htmlFor="filter-behavior">Behavior</label>
        <select
          id="filter-behavior"
          value={filters.behavior}
          onChange={(e) => update("behavior", e.target.value)}
        >
          <option value="">Any behavior</option>
          {Object.entries(BEHAVIOR_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>

      <div className="filter-field">
        <label htmlFor="filter-from">From</label>
        <input
          id="filter-from"
          type="date"
          value={filters.date_from}
          max={filters.date_to || undefined}
          onChange={(e) => update("date_from", e.target.value)}
        />
      </div>

      <div className="filter-field">
        <label htmlFor="filter-to">To</label>
        <input
          id="filter-to"
          type="date"
          value={filters.date_to}
          min={filters.date_from || undefined}
          onChange={(e) => update("date_to", e.target.value)}
        />
      </div>

      <div className="filter-actions">
        <button
          type="button"
          className="text-button"
          disabled={activeCount === 0}
          onClick={() => {
            setSearch("");
            onChange(EMPTY_FILTERS);
          }}
        >
          Clear filters{activeCount ? ` (${activeCount})` : ""}
        </button>
      </div>
    </form>
  );
}
