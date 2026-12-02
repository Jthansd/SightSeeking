
"""Download and optimize approved SightSeeking species photographs."""

import json
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image, ImageOps

from collect_species_images import (
    ROOT_DIR,
    IMAGE_DIR,
    IMAGE_WIDTH,
    IMAGE_QUALITY,
    HEADERS,
    REQUEST_TIMEOUT,
    ALLOWED_LICENSES,
    species_slug,
    load_species,
)


TOOLS_DIR = ROOT_DIR / "tools"

APPROVED_FILE = TOOLS_DIR / "approved_species_images.json"
ATTRIBUTION_FILE = IMAGE_DIR / "ATTRIBUTIONS.md"

TARGET_BYTES = 100 * 1024
MAX_DOWNLOAD_BYTES = 30 * 1024 * 1024

ALLOWED_HOSTS = {
    "upload.wikimedia.org",
    "thumb.wikimedia.org",
}


def validate_candidate(candidate):
    """Validate approval, license, filename and download URL."""

    if candidate.get("approved") is not True:
        raise ValueError("Photograph has not been approved.")

    if candidate["license"] not in ALLOWED_LICENSES:
        raise ValueError("Unsupported photograph license.")

    if candidate.get("restrictions"):
        raise ValueError("Additional restrictions require review.")

    if not candidate.get("photographer"):
        raise ValueError("Missing photographer information.")

    if not candidate.get("source_url"):
        raise ValueError("Missing source URL.")

    if (
        candidate["license"].startswith("CC")
        and not candidate.get("license_url")
    ):
        raise ValueError("Missing Creative Commons license URL.")

    expected_filename = (
        f"{species_slug(candidate['common_name'])}.webp"
    )

    if candidate["filename"] != expected_filename:
        raise ValueError("Unexpected image filename.")

    url = (
        candidate.get("thumbnail_url")
        or candidate["image_url"]
    )

    parsed = urlparse(url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in ALLOWED_HOSTS
    ):
        raise ValueError("Unexpected image download URL.")

    return url


def download_image(url):
    """Download an image with a maximum allowed file size."""

    with requests.get(
        url,
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT,
        stream=True,
        allow_redirects=False,
    ) as response:

        response.raise_for_status()

        if response.status_code != 200:
            raise ValueError("Unexpected download response.")

        content_type = response.headers.get(
            "Content-Type", ""
        )

        if not content_type.startswith("image/"):
            raise ValueError("Response is not an image.")

        buffer = BytesIO()

        for chunk in response.iter_content(
            chunk_size=65536
        ):
            buffer.write(chunk)

            if buffer.tell() > MAX_DOWNLOAD_BYTES:
                raise ValueError("Download exceeds size limit.")

        buffer.seek(0)

    return buffer


def optimize_image(buffer, output_path):
    """Resize an image and convert it to optimized WebP."""

    with Image.open(buffer) as original:

        image = ImageOps.exif_transpose(original)
        image = image.convert("RGB")

        original_size = image.size

        image.thumbnail(
            (IMAGE_WIDTH, IMAGE_WIDTH),
            Image.Resampling.LANCZOS,
        )

        quality = IMAGE_QUALITY

        while True:
            encoded = BytesIO()

            image.save(
                encoded,
                format="WEBP",
                quality=quality,
                method=6,
            )

            image_bytes = encoded.getvalue()

            if (
                len(image_bytes) <= TARGET_BYTES
                or quality <= 52
            ):
                break

            quality -= 5

        temporary_path = output_path.with_suffix(
            ".webp.tmp"
        )

        temporary_path.write_bytes(image_bytes)
        temporary_path.replace(output_path)

        return {
            "input_size": original_size,
            "output_size": image.size,
            "quality": quality,
            "bytes": len(image_bytes),
        }


def write_attributions(records):
    """Generate photograph attribution documentation."""

    lines = [
        "# SightSeeking Species Photograph Credits",
        "",
        "These photographs are representative species images.",
        "They do not depict individual reported sightings.",
        "",
        "Images were resized and converted to WebP.",
        "",
    ]

    for candidate in records:

        license_name = candidate["license"]
        license_url = candidate.get("license_url")

        license_text = (
            f"[{license_name}]({license_url})"
            if license_url
            else license_name
        )

        lines.extend([
            f"## {candidate['common_name']}",
            "",
            f"- Scientific name: {candidate['scientific_name']}",
            f"- Local file: `{candidate['filename']}`",
            f"- Original title: {candidate['title']}",
            f"- Photographer: {candidate['photographer']}",
            f"- License: {license_text}",
            f"- Source: {candidate['source_url']}",
            "- Modifications: Resized and converted to WebP.",
        ])

        if candidate.get("credit"):
            lines.append(
                f"- Original credit: {candidate['credit']}"
            )

        if candidate.get("attribution"):
            lines.append(
                f"- Required attribution: {candidate['attribution']}"
            )

        if license_name.startswith("CC BY-SA"):
            lines.append(
                "- Modified photograph retains the same license."
            )

        lines.append("")

    ATTRIBUTION_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


def verify_existing_image(path):
    """Check whether an existing WebP image is valid."""

    if not path.is_file():
        return False

    try:
        with Image.open(path) as image:

            if image.format != "WEBP":
                return False

            if max(image.size) > IMAGE_WIDTH:
                return False

            image.verify()

        with Image.open(path) as image:
            image.load()

        return True

    except (OSError, ValueError):
        return False




def main():

    approved = json.loads(
        APPROVED_FILE.read_text(encoding="utf-8")
    )

    reference_species = load_species()

    expected = {
        animal["common"]: animal["sci"]
        for animal in reference_species
    }

    if len(approved) != len(expected):
        raise ValueError(
            f"Expected {len(expected)} approved records."
        )

    names = [
        candidate["common_name"]
        for candidate in approved
    ]

    filenames = [
        candidate["filename"]
        for candidate in approved
    ]

    if len(names) != len(set(names)):
        raise ValueError("Duplicate species detected.")

    if len(filenames) != len(set(filenames)):
        raise ValueError("Duplicate filenames detected.")

    if set(names) != set(expected):
        raise ValueError(
            "Approved species do not match reference data."
        )

    # Validate every record before downloading anything.
    for candidate in approved:

        name = candidate["common_name"]

        if candidate["scientific_name"] != expected[name]:
            raise ValueError(
                f"Scientific name mismatch: {name}"
            )

        validate_candidate(candidate)

    # Preserve the original pilot selections.
    pilot_file = TOOLS_DIR / "approved_pilot_images.json"

    pilot_records = json.loads(
        pilot_file.read_text(encoding="utf-8")
    )

    approved_by_name = {
        candidate["common_name"]: candidate
        for candidate in approved
    }

    for pilot in pilot_records:

        current = approved_by_name[pilot["common_name"]]

        if current != pilot:
            raise ValueError(
                f"Pilot record changed: {pilot['common_name']}"
            )

    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    successful = []
    failed = []

    downloaded = 0
    skipped = 0

    total = len(approved)

    print("=" * 65)
    print("SightSeeking - Full Photograph Download")
    print("=" * 65)

    print(f"\nValidated approved photographs: {total}")

    for index, candidate in enumerate(approved, start=1):

        name = candidate["common_name"]

        print(f"\n[{index}/{total}] Processing: {name}")

        output_path = IMAGE_DIR / candidate["filename"]

        try:

            url = validate_candidate(candidate)

            if verify_existing_image(output_path):

                successful.append(candidate)
                skipped += 1

                print("  Existing valid image preserved.")
                print(
                    f"  File size: "
                    f"{output_path.stat().st_size / 1024:.2f} KB"
                )

                continue

            buffer = download_image(url)

            result = optimize_image(
                buffer,
                output_path,
            )

            if not verify_existing_image(output_path):
                raise ValueError(
                    "Generated WebP failed validation."
                )

            successful.append(candidate)
            downloaded += 1

            print(f"  Saved: {output_path.name}")
            print(
                f"  Output dimensions: "
                f"{result['output_size']}"
            )
            print(f"  WebP quality: {result['quality']}")
            print(
                f"  File size: "
                f"{result['bytes'] / 1024:.2f} KB"
            )

            if result["bytes"] > TARGET_BYTES:
                print("  Warning: Above preferred size target.")

        except requests.HTTPError as error:

            failed.append(name)

            print(f"  HTTP error: {error}")

            status = (
                error.response.status_code
                if error.response is not None
                else None
            )

            if status in {429, 503}:

                print("\nCollection temporarily paused.")
                print("Existing downloads have been preserved.")
                print("Retry later using the same command.")

                break

        except (
            requests.RequestException,
            OSError,
            ValueError,
        ) as error:

            failed.append(name)

            print(f"  Failed: {error}")

        time.sleep(3)

    completed_names = {
        candidate["common_name"]
        for candidate in successful
    }

    remaining = [
        candidate["common_name"]
        for candidate in approved
        if candidate["common_name"] not in completed_names
    ]

    total_bytes = sum(
        (IMAGE_DIR / candidate["filename"]).stat().st_size
        for candidate in successful
    )

    print("\n" + "=" * 65)
    print("Full photograph download summary")
    print("=" * 65)

    print(f"Approved photographs: {total}")
    print(f"New downloads: {downloaded}")
    print(f"Existing images preserved: {skipped}")
    print(f"Successful images: {len(successful)}")
    print(f"Failed attempts: {len(failed)}")
    print(f"Remaining images: {len(remaining)}")

    print(
        f"Total verified image size: "
        f"{total_bytes / (1024 * 1024):.2f} MB"
    )

    if remaining:

        print("\nSpecies requiring another attempt:")

        for name in remaining:
            print(f"  - {name}")

        print("\nExisting attribution document preserved.")
        print("Run the utility again to resume.")

        raise SystemExit(1)

    write_attributions(successful)

    print(f"\nAttributions: {ATTRIBUTION_FILE}")
    print("All 40 photographs are available.")
    print("Photograph collection completed successfully.")



if __name__ == "__main__":
    main()
