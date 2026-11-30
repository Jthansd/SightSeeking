import json
import logging
import math

from datetime import datetime, timezone as datetime_timezone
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
    # GET - Return all sightings
    # ========================================================

    if request.method == "GET":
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
                    a.common_name
                FROM api_sighting s
                LEFT JOIN api_animal_sighting a
                    ON a.sighting_id = s.id
                WHERE s.is_public = TRUE
                ORDER BY s.id DESC
                '''
            )

            columns = [col[0] for col in cursor.description]

            rows = [
                serialize_sighting_timestamps(
                    dict(zip(columns, row))
                )
                for row in cursor.fetchall()
            ]

        return JsonResponse(rows, safe=False)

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
    with connection.cursor() as cursor:
        cursor.execute(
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
            ORDER BY s.common_name
            '''
        )

        columns = [col[0] for col in cursor.description]

        rows = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    return JsonResponse(rows, safe=False)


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
