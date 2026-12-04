import json
import logging
import math

from datetime import date, datetime, time, timedelta, timezone as datetime_timezone
from django.utils import timezone
from django.db import connection, transaction
from django.http import HttpResponse, JsonResponse
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt

from .auth_views import get_token_user
from .models import Animal_Sighting, Sighting, Species

logger = logging.getLogger(__name__)

# ============================================================
# SIGHTING VALIDATION HELPERS
# ============================================================
def serialize_sighting_timestamps(sighting):
    """Ensure sighting timestamps include UTC timezone information."""

    for field in ("timestamp", "observed_at"):
        value = sighting.get(field)

        if value is None:
            continue

        if isinstance(value, str):
            value = parse_datetime(value)

        if isinstance(value, datetime):
            if timezone.is_naive(value):
                value = timezone.make_aware(
                    value,
                    connection.timezone
                )

            sighting[field] = value.astimezone(
                datetime_timezone.utc
            ).isoformat()

    return sighting



def validate_coordinates(latitude, longitude):
    """Validate and normalize sighting GPS coordinates."""

    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError("Coordinates must be valid numbers.")

    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (ValueError, TypeError, OverflowError):
        raise ValueError("Coordinates must be valid numbers.")

    if not math.isfinite(latitude) or not -90 <= latitude <= 90:
        raise ValueError(
            "Latitude must be between -90 and 90."
        )

    if not math.isfinite(longitude) or not -180 <= longitude <= 180:
        raise ValueError(
            "Longitude must be between -180 and 180."
        )

    return latitude, longitude

def validate_animal_count(animal_count):
    """Validate the number of animals in a sighting."""

    if isinstance(animal_count, bool):
        raise ValueError("Animal count must be a positive integer.")

    if not isinstance(animal_count, int):
        raise ValueError("Animal count must be a positive integer.")

    if animal_count < 1:
        raise ValueError("Animal count must be at least 1.")

    if animal_count > 2147483647:
        raise ValueError("Animal count exceeds the supported limit.")

    return animal_count


def validate_species(species_name):
    """Validate a species name and resolve its reference record."""

    if not isinstance(species_name, str):
        raise ValueError("Species must be a string.")

    species_name = species_name.strip()

    if not species_name:
        raise ValueError("Species is required.")

    max_name_length = Animal_Sighting._meta.get_field(
        "common_name"
    ).max_length

    if len(species_name) > max_name_length:
        raise ValueError(
            f"Species name must not exceed "
            f"{max_name_length} characters."
        )

    species_record = Species.objects.filter(
        common_name__iexact=species_name
    ).first()

    scientific_name = (
        species_record.scientific_name
        if species_record
        else ""
    )

    max_scientific_length = Animal_Sighting._meta.get_field(
        "species"
    ).max_length

    if len(scientific_name) > max_scientific_length:
        raise ValueError(
            "Scientific name exceeds the "
            "supported field length."
        )

    return species_name, species_record, scientific_name


def validate_sighting_update(data, sighting):
    """Validate and normalize fields submitted for a partial update."""

    if not isinstance(data, dict):
        raise ValueError(
            "Request body must be a JSON object."
        )

    if not data:
        raise ValueError(
            "At least one editable field is required."
        )

    allowed_fields = {
        "species",
        "latitude",
        "longitude",
        "observedAt",
        "animalCount",
        "behavior",
        "notes"
    }

    unsupported_fields = set(data) - allowed_fields

    if unsupported_fields:
        raise ValueError(
            "Unsupported fields: "
            + ", ".join(sorted(unsupported_fields))
        )

    updates = {}

    # --------------------------------------------------------
    # Validate species
    # --------------------------------------------------------

    if "species" in data:
        updates["species"] = validate_species(
            data["species"]
        )

    # --------------------------------------------------------
    # Validate GPS coordinates
    # --------------------------------------------------------

    if "latitude" in data or "longitude" in data:

        latitude = data.get(
            "latitude",
            sighting.locationLatitude
        )

        longitude = data.get(
            "longitude",
            sighting.locationLongitude
        )

        latitude, longitude = validate_coordinates(
            latitude,
            longitude
        )

        if "latitude" in data:
            updates["locationLatitude"] = latitude

        if "longitude" in data:
            updates["locationLongitude"] = longitude

        updates["region_id"] = find_region_id(latitude, longitude)

    # --------------------------------------------------------
    # Validate observation date
    # --------------------------------------------------------

    if "observedAt" in data:

        if not isinstance(data["observedAt"], str):
            raise ValueError(
                "observedAt must be a string."
            )

        observed_at = parse_datetime(
            data["observedAt"]
        )

        if observed_at is None:
            raise ValueError(
                "A valid observation date and time is required."
            )

        updates["observed_at"] = observed_at

    # --------------------------------------------------------
    # Validate animal count
    # --------------------------------------------------------

    if "animalCount" in data:
        updates["animal_count"] = validate_animal_count(
            data["animalCount"]
        )

    # --------------------------------------------------------
    # Validate behavior
    # --------------------------------------------------------

    if "behavior" in data:

        behavior = data["behavior"]

        if not isinstance(behavior, str):
            raise ValueError(
                "Behavior must be a string."
            )

        valid_behaviors = {
            choice[0]
            for choice in Sighting.Behavior.choices
        }

        if behavior and behavior not in valid_behaviors:
            raise ValueError("Invalid behavior.")

        updates["behavior"] = behavior

    # --------------------------------------------------------
    # Validate notes
    # --------------------------------------------------------

    if "notes" in data:

        if not isinstance(data["notes"], str):
            raise ValueError(
                "Notes must be a string."
            )

        updates["notes"] = data["notes"].strip()

    return updates

@transaction.atomic
def update_owned_sighting(sighting_id, user, data):
    """Update an authenticated user's animal sighting atomically."""

    # --------------------------------------------------------
    # Retrieve and lock the owned sighting
    # --------------------------------------------------------

    sighting = Sighting.objects.select_for_update().filter(
        id=sighting_id,
        user_id=user.id
    ).first()

    if sighting is None:
        return None

    # Only animal sightings are supported for editing
    if sighting.sighting_type != Sighting.SightingType.ANIMAL:
        raise ValueError(
            "Only animal sightings can currently be edited."
        )

    # --------------------------------------------------------
    # Retrieve the linked animal record
    # --------------------------------------------------------

    animal = Animal_Sighting.objects.select_for_update().filter(
        sighting_id=sighting.id
    ).first()

    if animal is None:
        raise ValueError(
            "The linked animal sighting record is missing."
        )

    # --------------------------------------------------------
    # Validate all requested changes before saving
    # --------------------------------------------------------

    updates = validate_sighting_update(data, sighting)

    species_update = updates.pop("species", None)

    # --------------------------------------------------------
    # Update the main sighting record
    # --------------------------------------------------------

    for field, value in updates.items():
        setattr(sighting, field, value)

    # --------------------------------------------------------
    # Update the linked species information
    # --------------------------------------------------------

    if species_update is not None:

        species_name, species_record, scientific_name = (
            species_update
        )

        animal.common_name = species_name
        animal.species = scientific_name
        animal.species_record = species_record

        animal.save(
            update_fields=[
                "common_name",
                "species",
                "species_record"
            ]
        )

    # Keep the description consistent with the report form
    if "notes" in updates or species_update is not None:

        sighting.description = (
            sighting.notes
            or f"{animal.common_name} sighting"
        )

        updates["description"] = sighting.description

    # --------------------------------------------------------
    # Save the main sighting and refresh its update timestamp
    # --------------------------------------------------------

    sighting.save(
        update_fields=[
            *updates.keys(),
            "updated_at"
        ]
    )

    return sighting


@transaction.atomic
def delete_owned_sighting(sighting_id, user):
    """Delete an authenticated user's sighting atomically."""

    sighting = (
        Sighting.objects
        .select_for_update()
        .filter(
            id=sighting_id,
            user_id=user.id
        )
        .first()
    )

    if sighting is None:
        return False

    sighting.delete()

    return True



# ============================================================
# REGION RESOLUTION
# ============================================================

# Region bounding boxes overlap (e.g. offshore waters cover the coast), so a
# point is assigned to the *smallest* box that contains it.
REGION_LOOKUP_SQL = '''
    SELECT r.id, r.name, r.region_type
    FROM api_region r
    WHERE %s BETWEEN r.min_lat AND r.max_lat
      AND %s BETWEEN r.min_lon AND r.max_lon
    ORDER BY (r.max_lat - r.min_lat) * (r.max_lon - r.min_lon)
    LIMIT 1
'''


def find_region(latitude, longitude):
    """Return {id, name, region_type} for the region containing a point."""

    with connection.cursor() as cursor:
        cursor.execute(REGION_LOOKUP_SQL, [latitude, longitude])
        row = cursor.fetchone()

    if row is None:
        return None

    return {"id": row[0], "name": row[1], "region_type": row[2]}


def find_region_id(latitude, longitude):
    region = find_region(latitude, longitude)
    return region["id"] if region else None


# ============================================================
# PUBLIC SIGHTING VIEW (shared by search, species and stats)
# ============================================================

# One row per public sighting with its species, category and region.
# Sightings saved before region tracking have no region_id, so their region
# is resolved from the coordinates with the same smallest-box rule as above.
PUBLIC_SIGHTINGS_CTE = '''
    WITH sv AS (
        SELECT
            s.id,
            s.user_id,
            s.sighting_type,
            s.timestamp,
            s.description,
            s."locationLongitude",
            s."locationLatitude",
            s.observed_at,
            COALESCE(s.observed_at, s.timestamp) AS seen_at,
            s.animal_count,
            s.behavior,
            s.notes,
            a.common_name,
            sp.id AS species_id,
            sp.scientific_name,
            c.name AS category,
            reg.id AS region_id,
            reg.name AS region_name
        FROM api_sighting s
        LEFT JOIN api_animal_sighting a
            ON a.sighting_id = s.id
        LEFT JOIN api_species sp
            ON sp.id = a.species_record_id
        LEFT JOIN api_speciescategory c
            ON c.id = sp.category_id
        LEFT JOIN LATERAL (
            SELECT r.id, r.name
            FROM api_region r
            WHERE r.id = s.region_id
               OR (
                    s.region_id IS NULL
                    AND s."locationLatitude" BETWEEN r.min_lat AND r.max_lat
                    AND s."locationLongitude" BETWEEN r.min_lon AND r.max_lon
               )
            ORDER BY
                (r.id = s.region_id) DESC,
                (r.max_lat - r.min_lat) * (r.max_lon - r.min_lon)
            LIMIT 1
        ) reg ON TRUE
        WHERE s.is_public = TRUE
    )
'''

SIGHTING_COLUMNS = '''
    sv.id,
    sv.user_id,
    sv.sighting_type,
    sv.timestamp,
    sv.description,
    sv."locationLongitude",
    sv."locationLatitude",
    sv.observed_at,
    sv.animal_count,
    sv.behavior,
    sv.notes,
    sv.common_name,
    sv.species_id,
    sv.scientific_name,
    sv.category,
    sv.region_id,
    sv.region_name
'''


def fetch_rows(sql, params=None):
    """Run a query and return the rows as a list of dicts."""

    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def parse_positive_int(value, name):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a whole number.")

    if number < 1:
        raise ValueError(f"{name} must be a whole number.")

    return number


def parse_date_param(value, name):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a date in YYYY-MM-DD format.")


def build_sighting_filters(params):
    """Translate query-string filters into a parameterized WHERE clause.

    Supported: q, species (id), category, region (id), behavior,
    date_from, date_to (inclusive, YYYY-MM-DD).
    """

    clauses = []
    values = []

    q = params.get("q", "").strip()
    if q:
        pattern = f"%{q}%"
        clauses.append(
            "(sv.common_name ILIKE %s OR sv.scientific_name ILIKE %s"
            " OR sv.notes ILIKE %s OR sv.description ILIKE %s"
            " OR sv.region_name ILIKE %s)"
        )
        values.extend([pattern] * 5)

    if params.get("species"):
        clauses.append("sv.species_id = %s")
        values.append(parse_positive_int(params["species"], "species"))

    if params.get("category"):
        clauses.append("sv.category = %s")
        values.append(params["category"])

    if params.get("region"):
        clauses.append("sv.region_id = %s")
        values.append(parse_positive_int(params["region"], "region"))

    if params.get("behavior"):
        behavior = params["behavior"]
        valid_behaviors = {choice[0] for choice in Sighting.Behavior.choices}

        if behavior not in valid_behaviors:
            raise ValueError("Invalid behavior.")

        clauses.append("sv.behavior = %s")
        values.append(behavior)

    date_from = None
    if params.get("date_from"):
        date_from = parse_date_param(params["date_from"], "date_from")
        clauses.append("sv.seen_at >= %s")
        values.append(
            datetime.combine(date_from, time.min, tzinfo=datetime_timezone.utc)
        )

    if params.get("date_to"):
        date_to = parse_date_param(params["date_to"], "date_to")

        if date_from and date_to < date_from:
            raise ValueError("date_to must be on or after date_from.")

        clauses.append("sv.seen_at < %s")
        values.append(
            datetime.combine(
                date_to + timedelta(days=1),
                time.min,
                tzinfo=datetime_timezone.utc,
            )
        )

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, values


def health(request):
    return JsonResponse({"status": "ok"})


def members(request):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT id, first_name, last_name, grade_in_years "
            "FROM members ORDER BY id"
        )

        columns = [col[0] for col in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return JsonResponse(rows, safe=False)


@csrf_exempt
def sightings(request):

    # ========================================================
    # GET - Return public sightings, optionally filtered
    # ========================================================

    if request.method == "GET":
        try:
            where, values = build_sighting_filters(request.GET)
        except ValueError as error:
            return JsonResponse({"error": str(error)}, status=400)

        rows = fetch_rows(
            PUBLIC_SIGHTINGS_CTE
            + f'''
            SELECT {SIGHTING_COLUMNS}
            FROM sv
            {where}
            ORDER BY sv.id DESC
            ''',
            values,
        )

        return JsonResponse(
            [serialize_sighting_timestamps(row) for row in rows],
            safe=False,
        )

    # ========================================================
    # POST - Create a new sighting
    # ========================================================

    if request.method == "POST":

        # Only logged-in users can report; the token identifies who.
        user = get_token_user(request)

        if user is None:
            return JsonResponse(
                {
                    "error":
                    "You must be logged in to report a sighting."
                },
                status=401
            )

        try:
            data = json.loads(request.body)

            # Ensure the request contains a JSON object
            if not isinstance(data, dict):
                return JsonResponse(
                    {"error": "Request body must be a JSON object."},
                    status=400
                )

            # Validate text field types
            for field in ("species", "observedAt", "behavior", "notes"):
                if not isinstance(data.get(field, ""), str):
                    return JsonResponse(
                        {"error": f"{field} must be a string."},
                        status=400
                    )

            species_name, species_record, scientific_name = (
                validate_species(data.get("species", ""))
            )
            latitude = data.get("latitude")
            longitude = data.get("longitude")
            observed_at = parse_datetime(
                data.get("observedAt", "")
            )

            animal_count = data.get("animalCount", 1)

            behavior = data.get(
                "behavior",
                ""
            )

            notes = data.get(
                "notes",
                ""
            ).strip()

            # ------------------------------------------------
            # Validation
            # ------------------------------------------------


            if latitude in (None, ""):
                return JsonResponse(
                    {
                        "error":
                        "Latitude is required."
                    },
                    status=400
                )

            if longitude in (None, ""):
                return JsonResponse(
                    {
                        "error":
                        "Longitude is required."
                    },
                    status=400
                )

            if observed_at is None:
                return JsonResponse(
                    {
                        "error":
                        "A valid observation date and time is required."
                    },
                    status=400
                )

            # Validate and normalize GPS coordinates
            latitude, longitude = validate_coordinates(
                latitude, longitude
            )

            # Validate animal count
            animal_count = validate_animal_count(
                animal_count
            )

            valid_behaviors = {
                choice[0]
                for choice in Sighting.Behavior.choices
            }

            if behavior and behavior not in valid_behaviors:
                return JsonResponse(
                    {
                        "error":
                        "Invalid behavior."
                    },
                    status=400
                )

            # ------------------------------------------------
            # Save sighting + animal sighting together
            # ------------------------------------------------

            with transaction.atomic():

                sighting = Sighting.objects.create(
                    user=user,

                    sighting_type=(
                        Sighting.SightingType.ANIMAL
                    ),

                    description=(
                        notes
                        or f"{species_name} sighting"
                    ),

                    locationLongitude=longitude,
                    locationLatitude=latitude,

                    observed_at=observed_at,

                    region_id=find_region_id(latitude, longitude),

                    animal_count=animal_count,

                    behavior=behavior,

                    notes=notes,

                    is_public=True
                )

                Animal_Sighting.objects.create(
                    sighting=sighting,

                    common_name=species_name,

                    species=scientific_name,

                    species_record=species_record
                )

            return JsonResponse(
                {
                    "message":
                    "Sighting created successfully.",

                    "id":
                    sighting.id
                },
                status=201
            )

        except json.JSONDecodeError:
            return JsonResponse(
                {
                    "error":
                    "Invalid JSON."
                },
                status=400
            )

        except (ValueError, TypeError) as error:
            return JsonResponse(
                {
                    "error":
                    str(error)
                },
                status=400
            )

        except Exception:
            logger.exception("Failed to create sighting.")

            return JsonResponse(
                {"error": "An internal server error occurred."},
                status=500
            )

    return JsonResponse(
        {
            "error":
            "Method not allowed."
        },
        status=405
    )


# ============================================================
# GET - RETURN AUTHENTICATED USER'S SIGHTINGS
# ============================================================

def my_sightings(request):

    if request.method != "GET":
        return JsonResponse(
            {"error": "Method not allowed."},
            status=405,
            headers={"Allow": "GET"}
        )

    user = get_token_user(request)

    if user is None:
        return JsonResponse(
            {"error": "You must be logged in to view your sightings."},
            status=401
        )

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                '''
                SELECT
                    s.id,
                    s.user_id,
                    s.sighting_type,
                    s.timestamp,
                    s.description,
                    s."locationLongitude",
                    s."locationLatitude",
                    s.observed_at,
                    s.animal_count,
                    s.behavior,
                    s.notes,
                    s.is_public,
                    a.common_name
                FROM api_sighting s
                LEFT JOIN api_animal_sighting a
                    ON a.sighting_id = s.id
                WHERE s.user_id = %s
                ORDER BY s.id DESC
                ''',
                [user.id]
            )

            columns = [
                col[0] for col in cursor.description
            ]

            rows = [
                serialize_sighting_timestamps(
                    dict(zip(columns, row))
                )
                for row in cursor.fetchall()
            ]


        return JsonResponse(rows, safe=False)

    except Exception:
        logger.exception("Failed to retrieve personal sightings.")

        return JsonResponse(
            {"error": "An internal server error occurred."},
            status=500
        )


# ============================================================
# GET - RETURN AN INDIVIDUAL OWNED SIGHTING
# ============================================================

@csrf_exempt
def sighting_detail(request, sighting_id):

    if request.method not in ("GET", "PATCH", "DELETE"):
        return JsonResponse(
            {"error": "Method not allowed."},
            status=405,
            headers={"Allow": "GET, PATCH, DELETE"}
        )

    # Authenticate the requesting user
    user = get_token_user(request)

    if user is None:
        return JsonResponse(
            {"error": "You must be logged in."},
            status=401
        )


    # ========================================================
    # DELETE - Delete an owned sighting
    # ========================================================

    if request.method == "DELETE":

        try:
            deleted = delete_owned_sighting(
                sighting_id,
                user
            )

            if not deleted:
                return JsonResponse(
                    {"error": "Sighting not found."},
                    status=404
                )

            return HttpResponse(status=204)

        except Exception:
            logger.exception("Failed to delete sighting.")

            return JsonResponse(
                {"error": "An internal server error occurred."},
                status=500
            )


    # ========================================================
    # PATCH - Update an owned sighting
    # ========================================================

    if request.method == "PATCH":

        try:
            data = json.loads(request.body)

            sighting = update_owned_sighting(
                sighting_id,
                user,
                data
            )

            if sighting is None:
                return JsonResponse(
                    {"error": "Sighting not found."},
                    status=404
                )

            return JsonResponse(
                {
                    "message": "Sighting updated successfully.",
                    "id": sighting.id
                },
                status=200
            )

        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse(
                {"error": "Invalid JSON."},
                status=400
            )

        except (ValueError, TypeError) as error:
            return JsonResponse(
                {"error": str(error)},
                status=400
            )

        except Exception:
            logger.exception("Failed to update sighting.")

            return JsonResponse(
                {"error": "An internal server error occurred."},
                status=500
            )

    # ========================================================
    # GET - Retrieve an owned sighting
    # ========================================================



    try:
        with connection.cursor() as cursor:
            cursor.execute(
                '''
                SELECT
                    s.id,
                    s.user_id,
                    s.sighting_type,
                    s.timestamp,
                    s.description,
                    s."locationLongitude",
                    s."locationLatitude",
                    s.observed_at,
                    s.animal_count,
                    s.behavior,
                    s.notes,
                    s.is_public,
                    a.common_name
                FROM api_sighting s
                LEFT JOIN api_animal_sighting a
                    ON a.sighting_id = s.id
                WHERE s.id = %s
                    AND s.user_id = %s
                ''',
                [sighting_id, user.id]
            )

            row = cursor.fetchone()

            if row is None:
                return JsonResponse(
                    {"error": "Sighting not found."},
                    status=404
                )

            columns = [
                col[0] for col in cursor.description
            ]

            result = serialize_sighting_timestamps(
                dict(zip(columns, row))
            )

        return JsonResponse(result)

    except Exception:
        logger.exception("Failed to retrieve sighting.")

        return JsonResponse(
            {"error": "An internal server error occurred."},
            status=500
        )


def animal_sightings(request):
    with connection.cursor() as cursor:
        cursor.execute(
            '''
            SELECT
                a.sighting_id,
                a.common_name,
                a.species
            FROM api_animal_sighting a
            INNER JOIN api_sighting s
                ON a.sighting_id = s.id
            WHERE s.is_public = TRUE
            ORDER BY a.sighting_id
            '''
        )

        columns = [col[0] for col in cursor.description]

        rows = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return JsonResponse(rows, safe=False)


def vegetation_sightings(request):
    with connection.cursor() as cursor:
        cursor.execute(
            '''

        SELECT
            v.sighting_id,
            v.common_name,
            v.species
        FROM api_vegetation_sighting v
        INNER JOIN api_sighting s
            ON v.sighting_id = s.id
        WHERE s.is_public = TRUE
        ORDER BY v.sighting_id
            '''
        )

        columns = [col[0] for col in cursor.description]

        rows = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return JsonResponse(rows, safe=False)


def image(request):
    with connection.cursor() as cursor:
        cursor.execute(
            '''
            SELECT
                i.sighting_id,
                i.image_url
            FROM api_sighting_image i
            INNER JOIN api_sighting s
                ON i.sighting_id = s.id
            WHERE s.is_public = TRUE
            ORDER BY i.sighting_id
            '''
        )

        columns = [col[0] for col in cursor.description]

        rows = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return JsonResponse(rows, safe=False)


def species(request):
    rows = fetch_rows(
        '''
        SELECT
            s.id,
            s.common_name,
            s.scientific_name,
            s.is_game_species,
            s.conservation_status,
            s.description,
            c.name AS category,
            COUNT(st.id) AS sighting_count
        FROM api_species s
        JOIN api_speciescategory c
            ON s.category_id = c.id
        LEFT JOIN api_animal_sighting a
            ON a.species_record_id = s.id
        LEFT JOIN api_sighting st
            ON st.id = a.sighting_id
            AND st.is_public = TRUE
        GROUP BY s.id, c.name
        ORDER BY s.common_name
        '''
    )

    return JsonResponse(rows, safe=False)


def monthly_series_sql(where):
    """Sighting counts for each of the last 12 months, zero-filled."""

    return (
        PUBLIC_SIGHTINGS_CTE
        + f'''
        , months AS (
            SELECT generate_series(
                date_trunc('month', NOW() AT TIME ZONE 'UTC') - INTERVAL '11 months',
                date_trunc('month', NOW() AT TIME ZONE 'UTC'),
                INTERVAL '1 month'
            ) AS month_start
        )
        SELECT
            to_char(m.month_start, 'YYYY-MM') AS month,
            COUNT(sv.id) AS sightings,
            COALESCE(SUM(sv.animal_count), 0) AS animals
        FROM months m
        LEFT JOIN sv
            ON date_trunc('month', sv.seen_at AT TIME ZONE 'UTC') = m.month_start
            {where}
        GROUP BY m.month_start
        ORDER BY m.month_start
        '''
    )


def species_detail(request, species_id):
    if request.method != "GET":
        return JsonResponse(
            {"error": "Method not allowed."},
            status=405,
            headers={"Allow": "GET"}
        )

    info = fetch_rows(
        '''
        SELECT
            s.id,
            s.common_name,
            s.scientific_name,
            s.is_game_species,
            s.conservation_status,
            s.description,
            c.name AS category
        FROM api_species s
        JOIN api_speciescategory c
            ON s.category_id = c.id
        WHERE s.id = %s
        ''',
        [species_id],
    )

    if not info:
        return JsonResponse({"error": "Species not found."}, status=404)

    result = info[0]

    summary = fetch_rows(
        PUBLIC_SIGHTINGS_CTE
        + '''
        SELECT
            COUNT(*) AS sighting_count,
            COALESCE(SUM(sv.animal_count), 0) AS animal_count,
            MIN(sv.seen_at) AS first_seen,
            MAX(sv.seen_at) AS last_seen,
            COUNT(DISTINCT sv.region_id) AS region_count
        FROM sv
        WHERE sv.species_id = %s
        ''',
        [species_id],
    )[0]

    for field in ("first_seen", "last_seen"):
        if summary[field] is not None:
            summary[field] = summary[field].astimezone(
                datetime_timezone.utc
            ).isoformat()

    result["stats"] = summary

    result["top_regions"] = fetch_rows(
        PUBLIC_SIGHTINGS_CTE
        + '''
        SELECT sv.region_id AS id, sv.region_name AS name, COUNT(*) AS sightings
        FROM sv
        WHERE sv.species_id = %s AND sv.region_id IS NOT NULL
        GROUP BY sv.region_id, sv.region_name
        ORDER BY sightings DESC, name
        LIMIT 5
        ''',
        [species_id],
    )

    result["behaviors"] = fetch_rows(
        PUBLIC_SIGHTINGS_CTE
        + '''
        SELECT sv.behavior, COUNT(*) AS sightings
        FROM sv
        WHERE sv.species_id = %s AND sv.behavior <> ''
        GROUP BY sv.behavior
        ORDER BY sightings DESC, sv.behavior
        ''',
        [species_id],
    )

    result["monthly"] = fetch_rows(
        monthly_series_sql("AND sv.species_id = %s"),
        [species_id],
    )

    result["hunting_seasons"] = fetch_rows(
        '''
        SELECT id, zone, weapon, open_month_day, close_month_day, notes
        FROM api_huntingseason
        WHERE species_id = %s
        ORDER BY open_month_day, zone
        ''',
        [species_id],
    )

    result["recent_sightings"] = [
        serialize_sighting_timestamps(row)
        for row in fetch_rows(
            PUBLIC_SIGHTINGS_CTE
            + f'''
            SELECT {SIGHTING_COLUMNS}
            FROM sv
            WHERE sv.species_id = %s
            ORDER BY sv.seen_at DESC
            LIMIT 50
            ''',
            [species_id],
        )
    ]

    return JsonResponse(result)


def stats(request):
    if request.method != "GET":
        return JsonResponse(
            {"error": "Method not allowed."},
            status=405,
            headers={"Allow": "GET"}
        )

    totals = fetch_rows(
        PUBLIC_SIGHTINGS_CTE
        + '''
        SELECT
            COUNT(*) AS sightings,
            COALESCE(SUM(sv.animal_count), 0) AS animals,
            COUNT(DISTINCT sv.species_id) AS species,
            COUNT(DISTINCT sv.region_id) AS regions,
            COUNT(DISTINCT sv.user_id) AS contributors
        FROM sv
        '''
    )[0]

    top_species = fetch_rows(
        PUBLIC_SIGHTINGS_CTE
        + '''
        SELECT
            sv.species_id AS id,
            COALESCE(MAX(sv.common_name), 'Unknown') AS name,
            sv.category,
            COUNT(*) AS sightings,
            SUM(sv.animal_count) AS animals
        FROM sv
        WHERE sv.common_name IS NOT NULL
        GROUP BY sv.species_id, LOWER(sv.common_name), sv.category
        ORDER BY sightings DESC, animals DESC, name
        LIMIT 10
        '''
    )

    # Every region is listed, including ones with no sightings yet.
    regions = fetch_rows(
        PUBLIC_SIGHTINGS_CTE
        + '''
        SELECT
            r.id,
            r.name,
            r.region_type,
            COUNT(sv.id) AS sightings,
            COUNT(DISTINCT sv.species_id) AS species
        FROM api_region r
        LEFT JOIN sv
            ON sv.region_id = r.id
        GROUP BY r.id, r.name, r.region_type
        ORDER BY sightings DESC, r.name
        '''
    )

    behaviors = fetch_rows(
        PUBLIC_SIGHTINGS_CTE
        + '''
        SELECT sv.behavior, COUNT(*) AS sightings
        FROM sv
        WHERE sv.behavior <> ''
        GROUP BY sv.behavior
        ORDER BY sightings DESC, sv.behavior
        '''
    )

    monthly = fetch_rows(monthly_series_sql(""))

    return JsonResponse({
        "totals": totals,
        "top_species": top_species,
        "regions": regions,
        "behaviors": behaviors,
        "monthly": monthly,
    })


def region_lookup(request):
    """GET /api/regions/lookup/?lat=..&lon=.. -> the region for a point."""

    try:
        latitude, longitude = validate_coordinates(
            request.GET.get("lat"),
            request.GET.get("lon"),
        )
    except ValueError as error:
        return JsonResponse({"error": str(error)}, status=400)

    return JsonResponse({"region": find_region(latitude, longitude)})


def regions(request):
    with connection.cursor() as cursor:
        cursor.execute(
            '''
            SELECT
                id,
                name,
                region_type,
                min_lat,
                max_lat,
                min_lon,
                max_lon,
                elevation_ft
            FROM api_region
            ORDER BY name
            '''
        )

        columns = [col[0] for col in cursor.description]

        rows = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return JsonResponse(rows, safe=False)


def habitats(request):
    with connection.cursor() as cursor:
        cursor.execute(
            '''
            SELECT
                id,
                name
            FROM api_habitat
            ORDER BY name
            '''
        )

        columns = [col[0] for col in cursor.description]

        rows = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return JsonResponse(rows, safe=False)


def weather_conditions(request):
    with connection.cursor() as cursor:
        cursor.execute(
            '''
            SELECT
                id,
                name
            FROM api_weathercondition
            ORDER BY name
            '''
        )

        columns = [col[0] for col in cursor.description]

        rows = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return JsonResponse(rows, safe=False)


def hunting_seasons(request):
    with connection.cursor() as cursor:
        cursor.execute(
            '''
            SELECT
                hs.id,
                s.common_name AS species,
                hs.zone,
                hs.weapon,
                hs.open_month_day,
                hs.close_month_day,
                hs.notes
            FROM api_huntingseason hs
            JOIN api_species s
                ON hs.species_id = s.id
            ORDER BY
                s.common_name,
                hs.open_month_day
            '''
        )

        columns = [col[0] for col in cursor.description]

        rows = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return JsonResponse(rows, safe=False)
