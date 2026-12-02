
"""Generate the frontend species photograph mapping."""

import json
from pathlib import Path

from collect_species_images import (
    ROOT_DIR,
    IMAGE_DIR,
    load_species,
    species_slug,
)


TOOLS_DIR = ROOT_DIR / "tools"

APPROVED_FILE = TOOLS_DIR / "approved_species_images.json"

OUTPUT_FILE = (
    ROOT_DIR
    / "frontend"
    / "src"
    / "data"
    / "speciesImages.ts"
)


def main():

    approved = json.loads(
        APPROVED_FILE.read_text(encoding="utf-8")
    )

    expected = {
        animal["common"]: animal["sci"]
        for animal in load_species()
    }

    names = [
        candidate["common_name"]
        for candidate in approved
    ]

    if (
        len(approved) != len(expected)
        or len(names) != len(set(names))
        or set(names) != set(expected)
    ):
        raise ValueError(
            "Approved records do not match reference species."
        )

    mapping = {}

    for candidate in sorted(
        approved,
        key=lambda item: item["common_name"].lower(),
    ):

        name = candidate["common_name"]

        filename = candidate["filename"]

        if candidate.get("approved") is not True:
            raise ValueError(
                f"Unapproved photograph: {name}"
            )

        if candidate["scientific_name"] != expected[name]:
            raise ValueError(
                f"Scientific name mismatch: {name}"
            )

        if filename != f"{species_slug(name)}.webp":
            raise ValueError(
                f"Unexpected filename: {filename}"
            )

        if not (IMAGE_DIR / filename).is_file():
            raise FileNotFoundError(
                f"Missing photograph: {filename}"
            )

        key = name.strip().lower()

        if key in mapping:
            raise ValueError(
                f"Duplicate mapping key: {key}"
            )

        mapping[key] = {
            "commonName": name,
            "scientificName": candidate["scientific_name"],
            "src": f"/images/animals/{filename}",
            "title": candidate["title"],
            "photographer": candidate["photographer"],
            "license": candidate["license"],
            "licenseUrl": candidate.get("license_url", ""),
            "sourceUrl": candidate["source_url"],
            "credit": candidate.get("credit", ""),
            "attribution": candidate.get("attribution", ""),
        }

    header = """/**
 * Representative species photographs for SightSeeking.
 *
 * Generated from the approved photograph manifest.
 * These images do not depict individual reported sightings.
 *
 * Do not edit individual mappings manually.
 */

export interface SpeciesImage {
    commonName: string;
    scientificName: string;
    src: string;
    title: string;
    photographer: string;
    license: string;
    licenseUrl: string;
    sourceUrl: string;
    credit: string;
    attribution: string;
}

const speciesImages: Readonly<Record<string, SpeciesImage>> = """

    footer = """;

/**
 * Return the representative photograph for a species.
 * Unknown or missing species return undefined.
 */
export function getSpeciesImage(
    commonName: string | null | undefined,
): SpeciesImage | undefined {
    if (!commonName) {
        return undefined;
    }

    const key = commonName
        .trim()
        .replace(/\\\\s+/g, " ")
        .replace(/’/g, "'")
        .toLowerCase();

    return Object.prototype.hasOwnProperty.call(
        speciesImages,
        key,
    )
        ? speciesImages[key]
        : undefined;
}
"""

    # Produce a JavaScript regular expression with one backslash.
    footer = footer.replace(
        r"\\s+",
        r"\s+",
    )

    content = (
        header
        + json.dumps(
            mapping,
            indent=4,
            ensure_ascii=False,
        )
        + footer
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_FILE.write_text(
        content,
        encoding="utf-8",
    )

    print("=" * 65)
    print("SightSeeking - Species Image Mapping")
    print("=" * 65)

    print(f"Reference species: {len(expected)}")
    print(f"Generated mappings: {len(mapping)}")
    print(f"Missing photographs: 0")
    print(f"Output file: {OUTPUT_FILE}")
    print("Species image mapping generated successfully.")


if __name__ == "__main__":
    main()
