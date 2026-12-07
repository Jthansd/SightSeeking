import { useEffect, useMemo } from "react";
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from "react-leaflet";
import type { LeafletEventHandlerFnMap, Marker as LeafletMarker } from "leaflet";
import "leaflet/dist/leaflet.css";
import {
  OSM_ATTRIBUTION,
  OSM_TILE_URL,
  SAN_DIEGO_CENTER,
  markerIcon,
} from "./mapConfig";

type Props = {
  latitude: number | null;
  longitude: number | null;
  onChange: (latitude: number, longitude: number) => void;
};

// Six decimal places is roughly 10 cm, more than enough for a sighting.
function round(value: number) {
  return Math.round(value * 1e6) / 1e6;
}

function ClickToPlace({ onChange }: Pick<Props, "onChange">) {
  useMapEvents({
    click(e) {
      onChange(round(e.latlng.lat), round(e.latlng.lng));
    },
  });
  return null;
}

// Pan to the point when it changes from outside (GPS or typed coordinates).
function FollowPoint({ position }: { position: [number, number] | null }) {
  const map = useMap();

  useEffect(() => {
    if (!position) return;
    map.setView(position, Math.max(map.getZoom(), 13));
  }, [map, position]);

  return null;
}

export default function LocationPicker({ latitude, longitude, onChange }: Props) {
  const position = useMemo<[number, number] | null>(
    () =>
      latitude != null && longitude != null ? [latitude, longitude] : null,
    [latitude, longitude]
  );

  const markerEvents = useMemo<LeafletEventHandlerFnMap>(
    () => ({
      dragend(e) {
        const { lat, lng } = (e.target as LeafletMarker).getLatLng();
        onChange(round(lat), round(lng));
      },
    }),
    [onChange]
  );

  return (
    <MapContainer
      center={position ?? SAN_DIEGO_CENTER}
      zoom={position ? 13 : 9}
      scrollWheelZoom={false}
      className="sightings-map location-picker"
    >
      <TileLayer url={OSM_TILE_URL} attribution={OSM_ATTRIBUTION} />
      <ClickToPlace onChange={onChange} />
      <FollowPoint position={position} />
      {position && (
        <Marker
          position={position}
          icon={markerIcon}
          draggable
          eventHandlers={markerEvents}
        />
      )}
    </MapContainer>
  );
}
