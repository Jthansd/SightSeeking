# SightSeeking — Species Photograph Utilities

## Overview

These development utilities collect, review, download, optimize, and map representative wildlife photographs for SightSeeking.

The current photograph library covers all 40 species defined in the backend reference data.

## Features

- Wikimedia Commons photograph discovery
- License-based candidate filtering
- Manual photograph approval
- Resumable photograph downloads
- WebP image optimization
- Automated attribution documentation
- TypeScript species-to-image mapping generation

## Dependencies

Install the development dependencies from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r tools/requirements.txt
```

These dependencies are only required for photograph maintenance. They are not required to run the deployed application.

## Development Utilities

| File | Purpose |
|---|---|
| collect_species_images.py | Discover photograph candidates |
| approve_pilot_images.py | Approve initial pilot photographs |
| generate_review_dashboard.py | Generate the manual review dashboard |
| download_species_images.py | Download, optimize, and validate approved photographs |
| generate_species_mapping.py | Generate the frontend TypeScript mapping |
| approved_pilot_images.json | Preserve the original pilot approvals |
| approved_species_images.json | Store the complete approved photograph manifest |

## Photograph Collection Workflow

Discover photograph candidates:

```powershell
.\backend\.venv\Scripts\python.exe tools/collect_species_images.py --all
```

Generate and open the review dashboard:

```powershell
.\backend\.venv\Scripts\python.exe tools/generate_review_dashboard.py

Start-Process (Resolve-Path tools/species_review.html)
```

Review the photographs and their original licensing information before approving one photograph per species.

Export the approved records and save the consolidated manifest as:

`tools/approved_species_images.json`

## Regenerate Photograph Assets

```powershell
.\backend\.venv\Scripts\python.exe tools/download_species_images.py

.\backend\.venv\Scripts\python.exe tools/generate_species_mapping.py
```

The download utility preserves existing valid WebP photographs. If an approved photograph is replaced with a different source, remove its previous local image before regenerating the assets.

## Generated Application Assets

- `frontend/public/images/animals/`
- `frontend/public/images/animals/ATTRIBUTIONS.md`
- `frontend/src/data/speciesImages.ts`

The TypeScript mapping is automatically generated and should not be edited manually.

## Frontend Integration

The reusable SightingCard component automatically selects representative photographs using species common names.

Photographs appear on the homepage, public sightings, and personal sighting management dashboard.

The implementation includes lazy loading, responsive styling, scientific names, expandable photograph credits, and missing-image fallback handling.

## Licensing and Attribution

Photographs are sourced from Wikimedia Commons under public-domain or supported Creative Commons licenses.

Individual photographer information, original sources, licenses, and image modifications are documented in ATTRIBUTIONS.md and displayed through the application's Photo credits controls.

Photographs retain their applicable individual licenses.

All photographs are representative species images and do not constitute photographic evidence of individual reported sightings.

## Current Library

- Species coverage: 40/40
- Image format: WebP
- Maximum image dimension: 800 pixels
- Preferred image size: 100 KiB or less
- Total library size: approximately 2.98 MiB

No database schema changes, migrations, or backend API modifications are required for this feature.