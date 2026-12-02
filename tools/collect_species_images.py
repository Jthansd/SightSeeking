
"""Development utility for collecting SightSeeking species photographs."""

import argparse
import json
import html
import time
import importlib.util
import re
from collections import Counter
from pathlib import Path

import requests


# Project paths
ROOT_DIR = Path(__file__).resolve().parents[1]

REFERENCE_DATA = ROOT_DIR / "backend" / "api" / "reference_data.py"

IMAGE_DIR = ROOT_DIR / "frontend" / "public" / "images" / "animals"

TOOLS_DIR = ROOT_DIR / "tools"

PILOT_FILE = TOOLS_DIR / "pilot_candidates.json"

ALL_CANDIDATES_FILE = TOOLS_DIR / "all_candidates.json"

COMMONS_API = "https://commons.wikimedia.org/w/api.php"

IMAGE_WIDTH = 800
IMAGE_QUALITY = 82

REQUEST_TIMEOUT = 30

HEADERS = {
    "User-Agent": (
        "SightSeekingSpeciesImages/1.0 "
        "(https://github.com/Jthansd/SightSeeking)"
    )
}

PILOT_SPECIES = {
    "Coyote",
    "Anna's Hummingbird",
    "Arroyo Toad",
}

EXCLUDED_TITLE_PATTERN = re.compile(
    r"\b(map|diagram|illustration|drawing|"
    r"skeleton|skull|logo|distribution)\b",
    re.IGNORECASE,
)

ALLOWED_LICENSES = {
    "Public domain",
    "CC0",
    "CC0 1.0",
    "CC BY 2.0",
    "CC BY 2.5",
    "CC BY 3.0",
    "CC BY 4.0",
    "CC BY-SA 2.0",
    "CC BY-SA 2.5",
    "CC BY-SA 3.0",
    "CC BY-SA 4.0",
}


def load_species():
    """Load reference species without accessing the database."""

    spec = importlib.util.spec_from_file_location(
        "reference_data", REFERENCE_DATA
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            "Unable to load reference species data."
        )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module.SPECIES


def species_slug(common_name):
    """Convert a common name into a consistent image filename."""

    name = common_name.lower().replace("'", "")

    return re.sub(
        r"[^a-z0-9]+", "-", name
    ).strip("-")


def clean_metadata(value):
    """Remove HTML formatting from Commons metadata."""

    text = re.sub(r"<[^>]+>", "", value or "")

    return html.unescape(text).strip()


def save_json(path, data):
    """Save collection progress atomically."""

    temporary_file = path.with_suffix(".json.tmp")

    temporary_file.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    temporary_file.replace(path)


def find_photo_candidates(animal, limit=10):
    """Search Wikimedia Commons for candidate photographs."""

    params = {
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "generator": "search",
        "gsrsearch": f'"{animal["sci"]}" filetype:bitmap',
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": IMAGE_WIDTH,
        "iiextmetadatafilter": (
            "Artist|Credit|LicenseShortName|LicenseUrl|"
            "ImageDescription|Attribution|Restrictions"
        ),
    }

    response = requests.get(
        COMMONS_API,
        params=params,
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    data = response.json()

    if "error" in data:
        raise RuntimeError(data["error"])

    candidates = []

    pages = data.get("query", {}).get("pages", [])

    for page in sorted(
        pages,
        key=lambda p: p.get("index", 0),
    ):

        title = page["title"]

        if EXCLUDED_TITLE_PATTERN.search(
            title.replace("_", " ")
        ):
            continue

        image_info = page.get("imageinfo", [])

        if not image_info:
            continue

        info = image_info[0]

        metadata = info.get("extmetadata", {})

        def get_metadata(key):
            return clean_metadata(
                metadata.get(key, {}).get("value", "")
            )

        license_name = get_metadata("LicenseShortName")

        if license_name not in ALLOWED_LICENSES:
            continue

        if info.get("mime") not in {
            "image/jpeg",
            "image/png",
            "image/webp",
        }:
            continue

        if info.get("width", 0) < 600:
            continue

        if get_metadata("Restrictions"):
            continue

        if not get_metadata("Artist"):
            continue

        if not info.get("descriptionurl"):
            continue

        if not info.get("url"):
            continue

        if (
            license_name.startswith("CC")
            and not get_metadata("LicenseUrl")
        ):
            continue

        candidates.append({
            "common_name": animal["common"],
            "scientific_name": animal["sci"],
            "filename": (
                f"{species_slug(animal['common'])}.webp"
            ),
            "title": title,
            "source_url": info.get("descriptionurl", ""),
            "image_url": info.get("url", ""),
            "thumbnail_url": info.get("thumburl", ""),
            "photographer": get_metadata("Artist"),
            "credit": get_metadata("Credit"),
            "attribution": get_metadata("Attribution"),
            "license": license_name,
            "license_url": get_metadata("LicenseUrl"),
            "description": get_metadata("ImageDescription"),
            "restrictions": get_metadata("Restrictions"),
            "width": info.get("width"),
            "height": info.get("height"),
            "approved": False,
        })

    return candidates


def run_pilot_collection(species):
    """Discover candidates for the three pilot species."""

    results = {}

    print("\nStarting pilot photograph discovery...")
    print("=" * 65)

    for animal in species:

        if animal["common"] not in PILOT_SPECIES:
            continue

        name = animal["common"]

        print(f"\nSearching: {name}")
        print(f"Scientific name: {animal['sci']}")

        try:
            candidates = find_photo_candidates(animal)

            results[name] = candidates

            print(
                f"Eligible candidates: {len(candidates)}"
            )

            for index, candidate in enumerate(
                candidates, start=1
            ):
                print(f"\n  Candidate {index}")
                print(f"  Title: {candidate['title']}")
                print(f"  License: {candidate['license']}")
                print(
                    f"  Photographer: "
                    f"{candidate['photographer']}"
                )
                print(f"  Source: {candidate['source_url']}")

        except (
            requests.RequestException,
            RuntimeError,
        ) as error:

            print(f"Search failed: {error}")

            results[name] = []

        time.sleep(2)

    save_json(PILOT_FILE, results)

    print("\n" + "=" * 65)
    print("Pilot discovery completed.")
    print(f"Candidate metadata saved to: {PILOT_FILE}")

    print("\nPilot summary:")

    for name, candidates in results.items():
        print(f"  {name}: {len(candidates)} candidates")

    print("\nNo new photographs have been downloaded.")


def run_full_collection(species):
    """Discover candidates for all reference species."""

    if ALL_CANDIDATES_FILE.exists():

        results = json.loads(
            ALL_CANDIDATES_FILE.read_text(
                encoding="utf-8"
            )
        )

        print("\nResuming existing collection progress.")

    elif PILOT_FILE.exists():

        results = json.loads(
            PILOT_FILE.read_text(encoding="utf-8")
        )

        print("\nReusing existing pilot candidates.")

    else:
        results = {}

    # Remove unsuitable titles from cached results.
    for name, candidates in results.items():

        results[name] = [
            candidate
            for candidate in candidates
            if not EXCLUDED_TITLE_PATTERN.search(
                candidate["title"].replace("_", " ")
            )
        ]

    save_json(ALL_CANDIDATES_FILE, results)

    total = len(species)

    print("\nStarting full-scale photograph discovery...")
    print("=" * 65)

    for index, animal in enumerate(species, start=1):

        name = animal["common"]

        if results.get(name):

            print(
                f"[{index}/{total}] {name}: "
                f"Already collected "
                f"({len(results[name])} candidates)"
            )

            continue

        print(f"\n[{index}/{total}] Searching: {name}")

        print(f"  Scientific name: {animal['sci']}")

        try:

            candidates = find_photo_candidates(
                animal,
                limit=15,
            )

            results[name] = candidates

            print(
                f"  Eligible candidates: {len(candidates)}"
            )

        except requests.HTTPError as error:

            results[name] = []

            print(f"  HTTP error: {error}")

            save_json(ALL_CANDIDATES_FILE, results)

            status = (
                error.response.status_code
                if error.response is not None
                else None
            )

            if status in {429, 503}:

                print(
                    "\nCollection paused due to "
                    "rate limiting or service availability."
                )

                print("Progress has been saved.")
                print("Retry later using --all.")

                break

        except (
            requests.RequestException,
            RuntimeError,
        ) as error:

            print(f"  Search failed: {error}")

            results[name] = []

        # Preserve progress after each species.
        save_json(ALL_CANDIDATES_FILE, results)

        time.sleep(3)

    missing = [
        animal["common"]
        for animal in species
        if not results.get(animal["common"])
    ]

    total_candidates = sum(
        len(results.get(animal["common"], []))
        for animal in species
    )

    print("\n" + "=" * 65)
    print("Full-scale discovery summary")
    print("=" * 65)

    print(f"Reference species: {total}")

    print(
        f"Species with candidates: "
        f"{total - len(missing)}"
    )

    print(
        f"Species without candidates: {len(missing)}"
    )

    print(f"Total candidates: {total_candidates}")

    if missing:

        print("\nSpecies requiring additional searches:")

        for name in missing:
            print(f"  - {name}")

    print(f"\nMetadata saved to: {ALL_CANDIDATES_FILE}")

    print("No additional photographs have been approved.")
    print("No additional photographs have been downloaded.")


def print_species_inventory(species):
    """Display and validate the reference species inventory."""

    print(f"\nReference species: {len(species)}")
    print(f"Image directory: {IMAGE_DIR}\n")

    filenames = set()

    for index, animal in enumerate(species, start=1):

        filename = (
            f"{species_slug(animal['common'])}.webp"
        )

        if filename in filenames:

            raise RuntimeError(
                f"Duplicate filename: {filename}"
            )

        filenames.add(filename)

        print(f"{index:02d}. {animal['common']}")
        print(f"    Scientific name: {animal['sci']}")
        print(f"    Category: {animal['cat']}")
        print(f"    Image file: {filename}")

    print("\nSpecies category summary:")

    counts = Counter(
        animal["cat"] for animal in species
    )

    for category, count in sorted(counts.items()):
        print(f"  {category}: {count}")

    print(
        f"\nTotal unique image filenames: {len(filenames)}"
    )

    print("Species inventory completed successfully.")


def main():

    parser = argparse.ArgumentParser(
        description=(
            "SightSeeking species photograph "
            "collection utility"
        )
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Discover candidates for all reference species",
    )

    args = parser.parse_args()

    species = load_species()

    print("=" * 65)
    print("SightSeeking - Species Photograph Collection")
    print("=" * 65)

    print_species_inventory(species)

    if args.all:

        print("\nExecution mode: FULL COLLECTION")

        run_full_collection(species)

    else:

        print("\nExecution mode: PILOT COLLECTION")

        run_pilot_collection(species)


if __name__ == "__main__":
    main()
