
"""Record manually reviewed pilot photograph selections."""

import json
from pathlib import Path


TOOLS_DIR = Path(__file__).resolve().parent

CANDIDATES_FILE = TOOLS_DIR / "pilot_candidates.json"
APPROVED_FILE = TOOLS_DIR / "approved_species_images.json"

# Exact titles of the manually reviewed photographs.
SELECTIONS = {
    "Coyote": "File:Coyote Tule Lake CA.jpg",
    "Anna's Hummingbird": (
        "File:Anna's Hummingbird - 0L8A9194.jpg"
    ),
    "Arroyo Toad": "File:Arroyo toad.jpg",
}


def main():
    candidates = json.loads(
        CANDIDATES_FILE.read_text(encoding="utf-8")
    )

    approved = []

    for species, title in SELECTIONS.items():
        matches = [
            candidate
            for candidate in candidates.get(species, [])
            if candidate["title"] == title
        ]

        if len(matches) != 1:
            raise RuntimeError(
                f"Expected one matching photograph for {species}."
            )

        candidate = matches[0].copy()

        print(f"\nSpecies: {species}")
        print(f"Title: {candidate['title']}")
        print(f"Photographer: {candidate['photographer']}")
        print(f"License: {candidate['license']}")
        print(f"Source: {candidate['source_url']}")

        confirmation = input(
            "Have you reviewed the photograph and license? (yes/no): "
        ).strip().lower()

        if confirmation != "yes":
            print("Skipped: manual approval required.")
            continue

        candidate["approved"] = True
        approved.append(candidate)

        print("Approved successfully.")

    APPROVED_FILE.write_text(
        json.dumps(approved, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print(f"Approved photographs: {len(approved)}/3")
    print(f"Saved to: {APPROVED_FILE}")


if __name__ == "__main__":
    main()
