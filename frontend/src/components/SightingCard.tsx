
import { useState } from "react";
import { Link } from "react-router-dom";

import {
  SIGHTING_TYPE_LABELS,
  type Sighting,
  type SightingApiResponse,
} from "../types";

import {
  getSpeciesImage,
  type SpeciesImage,
} from "../data/speciesImages";

import "./SightingCard.css";

type Props = {
  sighting: Sighting | SightingApiResponse;
};

export function SpeciesPhotograph({
  photo,
}: {
  photo: SpeciesImage | undefined;
}) {
  const [failed, setFailed] = useState(false);

  if (!photo || failed) {
    return (
      <div className="species-photo-fallback">
        <span aria-hidden="true">📷</span>
        <span>Species photo unavailable</span>
      </div>
    );
  }

  const imageSrc =
    import.meta.env.BASE_URL +
    photo.src.replace(/^\/+/, "");

  return (
    <figure className="species-photo">
      <img
        className="species-photo-image"
        src={imageSrc}
        alt={`Representative photograph of ${photo.commonName}`}
        loading="lazy"
        decoding="async"
        onError={() => setFailed(true)}
      />

      <figcaption className="species-photo-caption">
        <span>Species photo</span>

        <details className="species-photo-credits">
          <summary>Photo credits</summary>

          <div className="species-photo-credit-content">
            <strong>{photo.commonName}</strong>

            <span>{photo.title.replace(/^File:/, "")}</span>

            <span>Photographer: {photo.photographer}</span>

            <span>
              License:{" "}
              {photo.licenseUrl ? (
                <a
                  href={photo.licenseUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {photo.license}
                </a>
              ) : (
                photo.license
              )}
            </span>

            <a
              href={photo.sourceUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              Original photograph
            </a>

            {photo.credit && (
              <span>Credit: {photo.credit}</span>
            )}

            {photo.attribution && (
              <span>{photo.attribution}</span>
            )}

            <span>
              Resized and converted to WebP for SightSeeking.
            </span>

            <span>
              Representative species photograph, not an
              image of this individual sighting.
            </span>
          </div>
        </details>
      </figcaption>
    </figure>
  );
}

export default function SightingCard({ sighting }: Props) {
  const observedAt =
    "observed_at" in sighting && sighting.observed_at
      ? sighting.observed_at
      : sighting.timestamp;

  const when = observedAt
    ? new Date(observedAt).toLocaleString()
    : "Unknown date";

  const commonName =
    "common_name" in sighting &&
    typeof sighting.common_name === "string" &&
    sighting.common_name
      ? sighting.common_name
      : SIGHTING_TYPE_LABELS[sighting.sighting_type];

  const isAnimal = sighting.sighting_type === "ANIMAL";

  const speciesPhoto = isAnimal
    ? getSpeciesImage(commonName)
    : undefined;

  const animalCount =
    "animal_count" in sighting ? sighting.animal_count : null;

  const behavior =
    "behavior" in sighting &&
    typeof sighting.behavior === "string" &&
    sighting.behavior
      ? sighting.behavior
      : null;

  const notes =
    "notes" in sighting &&
    typeof sighting.notes === "string" &&
    sighting.notes
      ? sighting.notes
      : sighting.description;

  const speciesId =
    "species_id" in sighting && typeof sighting.species_id === "number"
      ? sighting.species_id
      : null;

  const regionName =
    "region_name" in sighting && typeof sighting.region_name === "string"
      ? sighting.region_name
      : null;

  const latitude =
    "locationLatitude" in sighting
      ? sighting.locationLatitude
      : null;

  const longitude =
    "locationLongitude" in sighting
      ? sighting.locationLongitude
      : null;

  function formatBehavior(value: string) {
    return value
      .toLowerCase()
      .replace("_", " ")
      .replace(/\b\w/g, (letter) => letter.toUpperCase());
  }

  return (
    <article className="card sighting-card">
      {isAnimal && (
        <SpeciesPhotograph
          key={speciesPhoto?.src ?? commonName}
          photo={speciesPhoto}
        />
      )}

      <div className="sighting-card-header">
        <div>
          <span className="tag">
            {SIGHTING_TYPE_LABELS[sighting.sighting_type]}
          </span>

          <h3 className="sighting-name">
            {speciesId ? (
              <Link to={`/species/${speciesId}`}>{commonName}</Link>
            ) : (
              commonName
            )}
          </h3>

          {speciesPhoto && (
            <span className="sighting-scientific-name">
              {speciesPhoto.scientificName}
            </span>
          )}
        </div>

        {animalCount != null && (
          <div className="sighting-count">
            <strong>{animalCount}</strong>
            <span>spotted</span>
          </div>
        )}
      </div>

      {notes && (
        <p className="sighting-description">
          {notes}
        </p>
      )}

      <div className="sighting-details">
        {behavior && (
          <div className="sighting-detail">
            <span className="detail-label">Behavior</span>
            <strong>{formatBehavior(behavior)}</strong>
          </div>
        )}

        <div className="sighting-detail">
          <span className="detail-label">Observed</span>
          <strong>{when}</strong>
        </div>

        {regionName && (
          <div className="sighting-detail">
            <span className="detail-label">Region</span>
            <strong>{regionName}</strong>
          </div>
        )}

        {latitude != null && longitude != null && (
          <div className="sighting-detail">
            <span className="detail-label">Location</span>
            <strong>
              {Number(latitude).toFixed(4)},{" "}
              {Number(longitude).toFixed(4)}
            </strong>
          </div>
        )}
      </div>
    </article>
  );
}
