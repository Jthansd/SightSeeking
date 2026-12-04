import { useEffect } from "react";
import { Link } from "react-router-dom";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import { latLngBounds } from "leaflet";
import "leaflet/dist/leaflet.css";
import MarkerClusterGroup from "./MarkerClusterGroup";
import {
  OSM_ATTRIBUTION,
  OSM_TILE_URL,
  SAN_DIEGO_CENTER,
  markerIcon,
} from "./mapConfig";
import {
  BEHAVIOR_LABELS,
  SIGHTING_TYPE_LABELS,
  type Behavior,
  type SightingApiResponse,
} from "../types";

// Extra fields are present when the sightings come from the public list
// endpoint; the map works with the basic shape too.
type MapSighting = SightingApiResponse & {
  species_id?: number | null;
  region_name?: string | null;
};

type Props = {
  sightings: MapSighting[];
  // Zoom the map to the sightings whenever the list changes.
  fitToSightings?: boolean;
  className?: string;
};

function isMappable(s: MapSighting) {
  return (
    Number.isFinite(s.locationLatitude) &&
    Number.isFinite(s.locationLongitude) &&
    Math.abs(s.locationLatitude) <= 90 &&
    Math.abs(s.locationLongitude) <= 180
  );
}

function FitBounds({ sightings }: { sightings: MapSighting[] }) {
  const map = useMap();

  useEffect(() => {
    if (sightings.length === 0) return;

    const bounds = latLngBounds(
      sightings.map((s) => [s.locationLatitude, s.locationLongitude])
    );

    map.fitBounds(bounds, { padding: [40, 40], maxZoom: 12 });
  }, [map, sightings]);

  return null;
}

export default function SightingsMap({
  sightings,
  fitToSightings = false,
  className = "",
}: Props) {
  const mappable = sightings.filter(isMappable);

  return (
    <MapContainer
      center={SAN_DIEGO_CENTER}
      zoom={9}
      scrollWheelZoom={false}
      className={`sightings-map ${className}`}
    >
      <TileLayer url={OSM_TILE_URL} attribution={OSM_ATTRIBUTION} />

      {fitToSightings && <FitBounds sightings={mappable} />}

      <MarkerClusterGroup>
        {mappable.map((s) => (
          <Marker
            key={s.id}
            position={[s.locationLatitude, s.locationLongitude]}
            icon={markerIcon}
          >
            <Popup>
              <div className="map-popup">
                <strong>
                  {s.species_id ? (
                    <Link to={`/species/${s.species_id}`}>{s.common_name}</Link>
                  ) : (
                    s.common_name || SIGHTING_TYPE_LABELS[s.sighting_type]
                  )}
                </strong>
                <span>
                  {new Date(s.observed_at || s.timestamp).toLocaleString()}
                </span>
                {s.region_name && <span>{s.region_name}</span>}
                {s.sighting_type === "ANIMAL" && s.animal_count != null && (
                  <span>
                    {s.animal_count} spotted
                    {s.behavior
                      ? ` · ${BEHAVIOR_LABELS[s.behavior as Exclude<Behavior, "">] ?? s.behavior}`
                      : ""}
                  </span>
                )}
                {(s.notes || s.description) && <p>{s.notes || s.description}</p>}
              </div>
            </Popup>
          </Marker>
        ))}
      </MarkerClusterGroup>
    </MapContainer>
  );
}
