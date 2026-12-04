
import json
from datetime import datetime, timedelta, timezone
from django.utils.dateparse import parse_datetime
from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase
from rest_framework.authtoken.models import Token


from .models import (
    Animal_Sighting,
    Sighting,
    Vegetation_Sighting,
    Sighting_Image,
    SightingPhoto,
    Verification,
    Comment,
    Species,
    SpeciesCategory
)

from .views import validate_coordinates, validate_animal_count
from unittest.mock import patch
# ============================================================
# SIGHTING VALIDATION UNIT TESTS
# ============================================================

class SightingValidationTests(SimpleTestCase):

    def test_valid_coordinates(self):
        self.assertEqual(
            validate_coordinates(32.95, -117.16),
            (32.95, -117.16)
        )

    def test_coordinate_string_conversion(self):
        self.assertEqual(
            validate_coordinates("32.95", "-117.16"),
            (32.95, -117.16)
        )

    def test_coordinate_boundaries(self):
        for latitude, longitude in [
            (-90, -180),
            (90, 180),
            (0, 0),
        ]:
            with self.subTest(
                latitude=latitude,
                longitude=longitude
            ):
                self.assertEqual(
                    validate_coordinates(latitude, longitude),
                    (float(latitude), float(longitude))
                )

    def test_invalid_latitude(self):
        for latitude in [-91, 91]:
            with self.subTest(latitude=latitude):
                with self.assertRaises(ValueError):
                    validate_coordinates(latitude, -117.16)

    def test_invalid_longitude(self):
        for longitude in [-181, 181]:
            with self.subTest(longitude=longitude):
                with self.assertRaises(ValueError):
                    validate_coordinates(32.95, longitude)

    def test_invalid_coordinate_values(self):
        for value in [
            None, "", "abc", True, False,
            float("nan"), float("inf"), float("-inf")
        ]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_coordinates(value, 0)

                with self.assertRaises(ValueError):
                    validate_coordinates(0, value)

    def test_valid_animal_count(self):
        for count in [1, 5, 100, 2147483647]:
            with self.subTest(count=count):
                self.assertEqual(
                    validate_animal_count(count),
                    count
                )

    def test_invalid_animal_count(self):
        for count in [
            0, -1, -100, 2.5, "5", "abc",
            True, False, None, 2147483648
        ]:
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    validate_animal_count(count)


# ============================================================
# SIGHTING API INTEGRATION TESTS
# ============================================================

class SightingAPITests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="testuser",
            email="test@example.com",
            password="TestPassword123!"
        )

        self.token = Token.objects.create(
            user=self.user
        )

        self.url = "/api/sightings/"

        self.valid_payload = {
            "species": "Coyote",
            "latitude": 32.95,
            "longitude": -117.16,
            "observedAt": "2026-11-28T12:00:00Z",
            "animalCount": 2,
            "behavior": "MOVING",
            "notes": "Automated test sighting."
        }

    def submit_sighting(self, payload):
        return self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {self.token.key}"
        )

    def test_create_valid_sighting(self):
        response = self.submit_sighting(
            self.valid_payload
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Sighting.objects.count(), 1)
        self.assertEqual(Animal_Sighting.objects.count(), 1)

        sighting = Sighting.objects.get()

        self.assertEqual(sighting.user, self.user)
        self.assertEqual(sighting.animal_count, 2)
        self.assertAlmostEqual(
            sighting.locationLatitude, 32.95
        )
        self.assertAlmostEqual(
            sighting.locationLongitude, -117.16
        )

        self.assertEqual(
            sighting.animal_sighting.common_name,
            "Coyote"
        )

    def test_unauthenticated_submission(self):
        response = self.client.post(
            self.url,
            data=json.dumps(self.valid_payload),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(Sighting.objects.count(), 0)

    def test_invalid_latitude(self):
        payload = self.valid_payload.copy()
        payload["latitude"] = 95

        response = self.submit_sighting(payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sighting.objects.count(), 0)

    def test_invalid_longitude(self):
        payload = self.valid_payload.copy()
        payload["longitude"] = -200

        response = self.submit_sighting(payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sighting.objects.count(), 0)

    def test_invalid_animal_count(self):
        for count in [0, -1, 2.5, True, "5"]:
            with self.subTest(count=count):
                payload = self.valid_payload.copy()
                payload["animalCount"] = count

                response = self.submit_sighting(payload)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(Sighting.objects.count(), 0)

    def test_missing_species(self):
        payload = self.valid_payload.copy()
        del payload["species"]

        response = self.submit_sighting(payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sighting.objects.count(), 0)

    def test_species_name_too_long(self):
        payload = self.valid_payload.copy()
        payload["species"] = "A" * 101

        response = self.submit_sighting(payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sighting.objects.count(), 0)

    def test_invalid_text_fields(self):
        for field in [
            "species", "observedAt", "behavior", "notes"
        ]:
            with self.subTest(field=field):
                payload = self.valid_payload.copy()
                payload[field] = 123

                response = self.submit_sighting(payload)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(Sighting.objects.count(), 0)

    def test_invalid_json_structure(self):
        for payload in [[], None, "invalid"]:
            with self.subTest(payload=payload):
                response = self.submit_sighting(payload)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(Sighting.objects.count(), 0)

    def test_malformed_json(self):
        response = self.client.post(
            self.url,
            data='{"species":',
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {self.token.key}"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sighting.objects.count(), 0)


# ============================================================
# PERSONAL SIGHTINGS API TESTS
# ============================================================

class MySightingsAPITests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.user_a = User.objects.create_user(
            username="user_a",
            password="TestPassword123!"
        )

        cls.user_b = User.objects.create_user(
            username="user_b",
            password="TestPassword123!"
        )

        cls.user_c = User.objects.create_user(
            username="user_c",
            password="TestPassword123!"
        )

        cls.token_a = Token.objects.create(user=cls.user_a)
        cls.token_b = Token.objects.create(user=cls.user_b)
        cls.token_c = Token.objects.create(user=cls.user_c)

        cls.sighting_a1 = Sighting.objects.create(
            user=cls.user_a,
            sighting_type=Sighting.SightingType.ANIMAL,
            description="Coyote sighting",
            locationLatitude=32.95,
            locationLongitude=-117.16,
            animal_count=2,
            is_public=True
        )

        Animal_Sighting.objects.create(
            sighting=cls.sighting_a1,
            common_name="Coyote"
        )

        cls.sighting_a2 = Sighting.objects.create(
            user=cls.user_a,
            sighting_type=Sighting.SightingType.ANIMAL,
            description="Bobcat sighting",
            locationLatitude=33.10,
            locationLongitude=-117.20,
            animal_count=1,
            is_public=False
        )

        Animal_Sighting.objects.create(
            sighting=cls.sighting_a2,
            common_name="Bobcat"
        )

        cls.sighting_b1 = Sighting.objects.create(
            user=cls.user_b,
            sighting_type=Sighting.SightingType.ANIMAL,
            description="Deer sighting",
            locationLatitude=33.15,
            locationLongitude=-117.25,
            animal_count=3,
            is_public=True
        )

        Animal_Sighting.objects.create(
            sighting=cls.sighting_b1,
            common_name="Deer"
        )

    def setUp(self):
        self.url = "/api/sightings/mine/"

    def get_my_sightings(self, token):
        return self.client.get(
            self.url,
            HTTP_AUTHORIZATION=f"Token {token.key}"
        )

    def test_user_a_retrieves_only_own_sightings(self):
        response = self.get_my_sightings(self.token_a)

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(len(data), 2)

        self.assertEqual(
            {row["id"] for row in data},
            {self.sighting_a1.id, self.sighting_a2.id}
        )

        for row in data:
            self.assertEqual(row["user_id"], self.user_a.id)

    def test_user_b_retrieves_only_own_sightings(self):
        response = self.get_my_sightings(self.token_b)

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], self.sighting_b1.id)
        self.assertEqual(data[0]["user_id"], self.user_b.id)

    def test_user_without_sightings(self):
        response = self.get_my_sightings(self.token_c)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_unauthenticated_request(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_invalid_token(self):
        response = self.client.get(
            self.url,
            HTTP_AUTHORIZATION="Token invalid-token"
        )

        self.assertEqual(response.status_code, 401)

    def test_private_sighting_visible_to_owner(self):
        response = self.get_my_sightings(self.token_a)

        self.assertEqual(response.status_code, 200)

        ids = [row["id"] for row in response.json()]

        self.assertIn(self.sighting_a2.id, ids)

    def test_sightings_ordered_by_descending_id(self):
        response = self.get_my_sightings(self.token_a)

        self.assertEqual(response.status_code, 200)

        ids = [row["id"] for row in response.json()]

        self.assertEqual(
            ids,
            [self.sighting_a2.id, self.sighting_a1.id]
        )

    def test_unsupported_http_method(self):
        response = self.client.post(
            self.url,
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.headers["Allow"], "GET")

    def test_cannot_override_user_id(self):
        response = self.client.get(
            self.url,
            {"user_id": self.user_b.id},
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            {row["id"] for row in response.json()},
            {self.sighting_a1.id, self.sighting_a2.id}
        )

    # ========================================================
    # INDIVIDUAL SIGHTING DETAIL TESTS
    # ========================================================

    def get_sighting_detail(self, sighting_id, token):
        return self.client.get(
            f"/api/sightings/{sighting_id}/",
            HTTP_AUTHORIZATION=f"Token {token.key}"
        )

    def test_detail_own_public_sighting(self):
        response = self.get_sighting_detail(
            self.sighting_a1.id,
            self.token_a
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["id"], self.sighting_a1.id)
        self.assertEqual(data["user_id"], self.user_a.id)
        self.assertEqual(data["common_name"], "Coyote")
        self.assertEqual(data["animal_count"], 2)

    def test_detail_own_private_sighting(self):
        response = self.get_sighting_detail(
            self.sighting_a2.id,
            self.token_a
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["id"],
            self.sighting_a2.id
        )

    def test_detail_another_users_public_sighting(self):
        response = self.get_sighting_detail(
            self.sighting_b1.id,
            self.token_a
        )

        self.assertEqual(response.status_code, 404)

    def test_detail_another_users_private_sighting(self):
        response = self.get_sighting_detail(
            self.sighting_a2.id,
            self.token_b
        )

        self.assertEqual(response.status_code, 404)

    def test_detail_nonexistent_sighting(self):
        nonexistent_id = max(
            self.sighting_a1.id,
            self.sighting_a2.id,
            self.sighting_b1.id
        ) + 1

        response = self.get_sighting_detail(
            nonexistent_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 404)

    def test_detail_unauthenticated_request(self):
        response = self.client.get(
            f"/api/sightings/{self.sighting_a1.id}/"
        )

        self.assertEqual(response.status_code, 401)

    def test_detail_invalid_token(self):
        response = self.client.get(
            f"/api/sightings/{self.sighting_a1.id}/",
            HTTP_AUTHORIZATION="Token invalid-token"
        )

        self.assertEqual(response.status_code, 401)

    def test_detail_unsupported_http_method(self):
        response = self.client.post(
            f"/api/sightings/{self.sighting_a1.id}/",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.headers["Allow"], "GET, PATCH, DELETE")

    def patch_sighting(self, sighting_id, token, payload):
        return self.client.patch(
            f"/api/sightings/{sighting_id}/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {token.key}"
        )
# Test #1

    def test_patch_own_sighting_animal_count(self):

        response = self.patch_sighting(
            self.sighting_a1.id,
            self.token_a,
            {"animalCount": 5}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["id"],
            self.sighting_a1.id
        )

        self.sighting_a1.refresh_from_db()

        self.assertEqual(
            self.sighting_a1.animal_count,
            5
        )
#Test #2

    def test_patch_preserves_omitted_fields(self):

        original_latitude = self.sighting_a1.locationLatitude
        original_longitude = self.sighting_a1.locationLongitude
        original_owner = self.sighting_a1.user_id
        original_timestamp = self.sighting_a1.timestamp
        original_behavior = self.sighting_a1.behavior
        original_description = self.sighting_a1.description

        response = self.patch_sighting(
            self.sighting_a1.id,
            self.token_a,
            {"animalCount": 7}
        )

        self.assertEqual(response.status_code, 200)

        self.sighting_a1.refresh_from_db()

        self.assertEqual(self.sighting_a1.animal_count, 7)

        self.assertEqual(
            self.sighting_a1.locationLatitude,
            original_latitude
        )

        self.assertEqual(
            self.sighting_a1.locationLongitude,
            original_longitude
        )

        self.assertEqual(
            self.sighting_a1.user_id,
            original_owner
        )

        self.assertEqual(
            self.sighting_a1.timestamp,
            original_timestamp
        )

        self.assertEqual(
            self.sighting_a1.behavior,
            original_behavior
        )

        self.assertEqual(
            self.sighting_a1.description,
            original_description
        )
#Test #3

    def test_patch_updates_linked_species(self):

        response = self.patch_sighting(
            self.sighting_a1.id,
            self.token_a,
            {"species": "Bobcat"}
        )

        self.assertEqual(response.status_code, 200)

        animal = Animal_Sighting.objects.get(
            sighting_id=self.sighting_a1.id
        )

        self.assertEqual(
            animal.common_name,
            "Bobcat"
        )

        self.sighting_a1.refresh_from_db()

        self.assertEqual(
            self.sighting_a1.description,
            "Bobcat sighting"
        )

        self.assertEqual(Sighting.objects.count(), 3)

        self.assertEqual(
            Animal_Sighting.objects.count(),
            3
        )
#Test #4

    def test_patch_multiple_fields(self):

        payload = {
            "latitude": 33.25,
            "longitude": -117.30,
            "animalCount": 4,
            "behavior": "RESTING",
            "notes": "  Observed near the lake.  "
        }

        response = self.patch_sighting(
            self.sighting_a1.id,
            self.token_a,
            payload
        )

        self.assertEqual(response.status_code, 200)

        self.sighting_a1.refresh_from_db()

        self.assertEqual(
            self.sighting_a1.locationLatitude,
            33.25
        )

        self.assertEqual(
            self.sighting_a1.locationLongitude,
            -117.30
        )

        self.assertEqual(
            self.sighting_a1.animal_count,
            4
        )

        self.assertEqual(
            self.sighting_a1.behavior,
            "RESTING"
        )

        self.assertEqual(
            self.sighting_a1.notes,
            "Observed near the lake."
        )

        self.assertEqual(
            self.sighting_a1.description,
            "Observed near the lake."
        )
#Test #5

    def test_patch_own_private_sighting(self):

        response = self.patch_sighting(
            self.sighting_a2.id,
            self.token_a,
            {"animalCount": 3}
        )

        self.assertEqual(response.status_code, 200)

        self.sighting_a2.refresh_from_db()

        self.assertEqual(
            self.sighting_a2.animal_count,
            3
        )

        self.assertFalse(
            self.sighting_a2.is_public
        )

        self.assertEqual(
            self.sighting_a2.user_id,
            self.user_a.id
        )

#Add the five security
# tests #1
    def test_patch_another_users_public_sighting(self):

        original_count = self.sighting_b1.animal_count

        response = self.patch_sighting(
            self.sighting_b1.id,
            self.token_a,
            {"animalCount": 99}
        )

        self.assertEqual(response.status_code, 404)

        self.sighting_b1.refresh_from_db()

        self.assertEqual(
            self.sighting_b1.animal_count,
            original_count
        )
#Test #2

    def test_patch_another_users_private_sighting(self):

        original_count = self.sighting_a2.animal_count

        response = self.patch_sighting(
            self.sighting_a2.id,
            self.token_b,
            {"animalCount": 99}
        )

        self.assertEqual(response.status_code, 404)

        self.sighting_a2.refresh_from_db()

        self.assertEqual(
            self.sighting_a2.animal_count,
            original_count
        )
        self.assertFalse(self.sighting_a2.is_public)
#Test #3

    def test_patch_unauthenticated_request(self):

        original_count = self.sighting_a1.animal_count

        response = self.client.patch(
            f"/api/sightings/{self.sighting_a1.id}/",
            data=json.dumps({"animalCount": 99}),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 401)

        self.sighting_a1.refresh_from_db()

        self.assertEqual(
            self.sighting_a1.animal_count,
            original_count
        )
#Test #4

    def test_patch_invalid_token(self):

        original_count = self.sighting_a1.animal_count

        response = self.client.patch(
            f"/api/sightings/{self.sighting_a1.id}/",
            data=json.dumps({"animalCount": 99}),
            content_type="application/json",
            HTTP_AUTHORIZATION="Token invalid-token"
        )

        self.assertEqual(response.status_code, 401)

        self.sighting_a1.refresh_from_db()

        self.assertEqual(
            self.sighting_a1.animal_count,
            original_count
        )
#Test #5

    def test_patch_cannot_change_ownership(self):

        original_owner = self.sighting_a1.user_id
        original_count = self.sighting_a1.animal_count

        response = self.patch_sighting(
            self.sighting_a1.id,
            self.token_a,
            {
                "user_id": self.user_b.id,
                "animalCount": 99
            }
        )

        self.assertEqual(response.status_code, 400)

        self.sighting_a1.refresh_from_db()

        self.assertEqual(
            self.sighting_a1.user_id,
            original_owner
        )

        self.assertEqual(
            self.sighting_a1.animal_count,
            original_count
        )
#Add validation and integrity tests
# Test #1

    def test_patch_invalid_field_values(self):

        invalid_payloads = [
            {"latitude": 95},
            {"longitude": -200},
            {"latitude": True},
            {"longitude": "NaN"},
            {"animalCount": 0},
            {"animalCount": -5},
            {"animalCount": 2.5},
            {"animalCount": True},
            {"animalCount": "5"},
            {"animalCount": 2147483648},
            {"species": ""},
            {"species": "A" * 101},
            {"species": 123},
            {"behavior": "INVALID"},
            {"behavior": 123},
            {"notes": 123},
            {"observedAt": "invalid-date"},
            {"observedAt": 123}
        ]

        original = Sighting.objects.values().get(
            id=self.sighting_a1.id
        )

        original_animal = Animal_Sighting.objects.values().get(
            sighting_id=self.sighting_a1.id
        )

        for payload in invalid_payloads:

            with self.subTest(payload=payload):

                response = self.patch_sighting(
                    self.sighting_a1.id,
                    self.token_a,
                    payload
                )

                self.assertEqual(response.status_code, 400)

                self.assertEqual(
                    Sighting.objects.values().get(
                        id=self.sighting_a1.id
                    ),
                    original
                )

                self.assertEqual(
                    Animal_Sighting.objects.values().get(
                        sighting_id=self.sighting_a1.id
                    ),
                    original_animal
                )
#Test #2

    def test_patch_invalid_json_structure(self):

        for payload in [[], None, "invalid", 123]:

            with self.subTest(payload=payload):

                response = self.patch_sighting(
                    self.sighting_a1.id,
                    self.token_a,
                    payload
                )

                self.assertEqual(response.status_code, 400)
#Test #3

    def test_patch_malformed_json(self):

        response = self.client.patch(
            f"/api/sightings/{self.sighting_a1.id}/",
            data='{"animalCount":',
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 400)
#Test #4

    def test_patch_empty_payload(self):

        response = self.patch_sighting(
            self.sighting_a1.id,
            self.token_a,
            {}
        )

        self.assertEqual(response.status_code, 400)
#Test #5

    def test_patch_nonexistent_sighting(self):

        nonexistent_id = max(
            self.sighting_a1.id,
            self.sighting_a2.id,
            self.sighting_b1.id
        ) + 1

        response = self.patch_sighting(
            nonexistent_id,
            self.token_a,
            {"animalCount": 5}
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(Sighting.objects.count(), 3)
#Test #6

    def test_patch_mixed_valid_and_invalid_fields(self):

        original = Sighting.objects.values().get(
            id=self.sighting_a1.id
        )

        original_animal = Animal_Sighting.objects.values().get(
            sighting_id=self.sighting_a1.id
        )

        payload = {
            "species": "Bobcat",
            "animalCount": 10,
            "latitude": 999,
            "notes": "Updated observation."
        }

        response = self.patch_sighting(
            self.sighting_a1.id,
            self.token_a,
            payload
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            Sighting.objects.values().get(
                id=self.sighting_a1.id
            ),
            original
        )

        self.assertEqual(
            Animal_Sighting.objects.values().get(
                sighting_id=self.sighting_a1.id
            ),
            original_animal
        )
#Test #7

    def test_patch_transaction_rollback(self):

        original = Sighting.objects.values().get(
            id=self.sighting_a1.id
        )

        original_animal = Animal_Sighting.objects.values().get(
            sighting_id=self.sighting_a1.id
        )

        payload = {
            "species": "Bobcat",
            "animalCount": 10
        }

        with patch(
            "api.views.Sighting.save",
            side_effect=RuntimeError(
                "Simulated database failure"
            )
        ):

            with self.assertLogs("api.views", level="ERROR"):

                response = self.patch_sighting(
                    self.sighting_a1.id,
                    self.token_a,
                    payload
                )

        self.assertEqual(response.status_code, 500)

        self.assertEqual(
            Sighting.objects.values().get(
                id=self.sighting_a1.id
            ),
            original
        )

        self.assertEqual(
            Animal_Sighting.objects.values().get(
                sighting_id=self.sighting_a1.id
            ),
            original_animal
        )
#Test #8

    def test_patch_with_csrf_enforcement(self):

        csrf_client = Client(
            enforce_csrf_checks=True
        )

        response = csrf_client.patch(
            f"/api/sightings/{self.sighting_a1.id}/",
            data=json.dumps({"animalCount": 6}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 200)

        self.sighting_a1.refresh_from_db()

        self.assertEqual(
            self.sighting_a1.animal_count,
            6
        )

        response = csrf_client.patch(
            f"/api/sightings/{self.sighting_a1.id}/",
            data=json.dumps({"animalCount": 99}),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 401)

        self.sighting_a1.refresh_from_db()

        self.assertEqual(
            self.sighting_a1.animal_count,
            6
        )

    #Add the DELETE request helper

    def delete_sighting(self, sighting_id, token):

        return self.client.delete(
            f"/api/sightings/{sighting_id}/",
            HTTP_AUTHORIZATION=f"Token {token.key}"
        )

#Test #1 - Delete an owned public sighting

    def test_delete_own_public_sighting(self):

        sighting_id = self.sighting_a1.id

        response = self.delete_sighting(
            sighting_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 204)

        self.assertEqual(response.content, b"")

        self.assertFalse(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

        self.assertFalse(
            Animal_Sighting.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertEqual(Sighting.objects.count(), 2)
#Test #2 - Delete an owned private sighting

    def test_delete_own_private_sighting(self):

        sighting_id = self.sighting_a2.id

        response = self.delete_sighting(
            sighting_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

        self.assertFalse(
            Animal_Sighting.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )
#Test #3 - Preserve unrelated sightings

    def test_delete_preserves_unrelated_sightings(self):

        original_a2 = Sighting.objects.values().get(
            id=self.sighting_a2.id
        )

        original_b1 = Sighting.objects.values().get(
            id=self.sighting_b1.id
        )

        response = self.delete_sighting(
            self.sighting_a1.id,
            self.token_a
        )

        self.assertEqual(response.status_code, 204)

        self.assertEqual(
            Sighting.objects.values().get(
                id=self.sighting_a2.id
            ),
            original_a2
        )

        self.assertEqual(
            Sighting.objects.values().get(
                id=self.sighting_b1.id
            ),
            original_b1
        )

        self.assertEqual(Sighting.objects.count(), 2)

        self.assertEqual(
            Animal_Sighting.objects.count(),
            2
        )
#Test #4 - Verify personal sightings after deletion

    def test_delete_removed_from_personal_sightings(self):

        deleted_id = self.sighting_a1.id

        response = self.delete_sighting(
            deleted_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 204)

        response = self.get_my_sightings(
            self.token_a
        )

        self.assertEqual(response.status_code, 200)

        sightings = response.json()

        self.assertEqual(len(sightings), 1)

        returned_ids = [
            sighting["id"]
            for sighting in sightings
        ]

        self.assertNotIn(
            deleted_id,
            returned_ids
        )

        self.assertIn(
            self.sighting_a2.id,
            returned_ids
        )
#Test #5 - Delete the same sighting twice

    def test_delete_same_sighting_twice(self):

        sighting_id = self.sighting_a1.id

        first_response = self.delete_sighting(
            sighting_id,
            self.token_a
        )

        self.assertEqual(
            first_response.status_code,
            204
        )

        second_response = self.delete_sighting(
            sighting_id,
            self.token_a
        )

        self.assertEqual(
            second_response.status_code,
            404
        )

        self.assertFalse(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

        self.assertEqual(Sighting.objects.count(), 2)

# Add the security tests
#Test #1 - Prevent deletion of another user's public sighting

    def test_delete_another_users_public_sighting(self):

        sighting_id = self.sighting_b1.id

        response = self.delete_sighting(
            sighting_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

        self.assertTrue(
            Animal_Sighting.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertEqual(Sighting.objects.count(), 3)
#Test #2 - Prevent deletion of another user's private sighting

    def test_delete_another_users_private_sighting(self):

        sighting_id = self.sighting_a2.id

        response = self.delete_sighting(
            sighting_id,
            self.token_b
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Sighting.objects.filter(
                id=sighting_id,
                is_public=False
            ).exists()
        )

        self.assertTrue(
            Animal_Sighting.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertEqual(Sighting.objects.count(), 3)
#Test #3 - Prevent deletion without authentication

    def test_delete_unauthenticated_request(self):

        sighting_id = self.sighting_a1.id

        response = self.client.delete(
            f"/api/sightings/{sighting_id}/"
        )

        self.assertEqual(response.status_code, 401)

        self.assertTrue(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

        self.assertTrue(
            Animal_Sighting.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertEqual(Sighting.objects.count(), 3)
#Test #4 - Prevent deletion with an invalid token

    def test_delete_invalid_token(self):

        sighting_id = self.sighting_a1.id

        response = self.client.delete(
            f"/api/sightings/{sighting_id}/",
            HTTP_AUTHORIZATION="Token invalid-token"
        )

        self.assertEqual(response.status_code, 401)

        self.assertTrue(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

        self.assertTrue(
            Animal_Sighting.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertEqual(Sighting.objects.count(), 3)
#Test #5 - Attempt to delete a non-existent sighting

    def test_delete_nonexistent_sighting(self):

        nonexistent_id = max(
            self.sighting_a1.id,
            self.sighting_a2.id,
            self.sighting_b1.id
        ) + 1

        response = self.delete_sighting(
            nonexistent_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(Sighting.objects.count(), 3)

        self.assertEqual(
            Animal_Sighting.objects.count(),
            3
        )
#Test #6 - Prevent ownership impersonation

    def test_delete_cannot_override_user_id(self):

        sighting_id = self.sighting_b1.id

        response = self.client.delete(
            f"/api/sightings/{sighting_id}/"
            f"?user_id={self.user_b.id}",
            data=json.dumps({
                "user_id": self.user_b.id
            }),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Sighting.objects.filter(
                id=sighting_id,
                user_id=self.user_b.id
            ).exists()
        )

        self.assertTrue(
            Animal_Sighting.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertEqual(Sighting.objects.count(), 3)


#Add the six integrity tests
#Test #1 - Cascade deletion of image records

    def test_delete_cascades_image_records(self):

        sighting_id = self.sighting_a1.id

        Sighting_Image.objects.create(
            sighting=self.sighting_a1,
            image_url="https://example.com/legacy.jpg"
        )

        SightingPhoto.objects.create(
            sighting=self.sighting_a1,
            image_url="https://example.com/photo1.jpg"
        )

        SightingPhoto.objects.create(
            sighting=self.sighting_a1,
            image_url="https://example.com/photo2.jpg"
        )

        unrelated_photo = SightingPhoto.objects.create(
            sighting=self.sighting_b1,
            image_url="https://example.com/unrelated.jpg"
        )

        response = self.delete_sighting(
            sighting_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Sighting_Image.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertFalse(
            SightingPhoto.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertTrue(
            SightingPhoto.objects.filter(
                id=unrelated_photo.id
            ).exists()
        )
#Test #2 - Cascade deletion of comments and verifications

    def test_delete_cascades_comments_and_verifications(self):

        sighting_id = self.sighting_a1.id

        Comment.objects.create(
            sighting=self.sighting_a1,
            user=self.user_b,
            body="Great observation!"
        )

        Verification.objects.create(
            sighting=self.sighting_a1,
            user=self.user_b,
            vote=Verification.Vote.CONFIRM
        )

        unrelated_comment = Comment.objects.create(
            sighting=self.sighting_b1,
            user=self.user_a,
            body="Unrelated comment."
        )

        unrelated_verification = Verification.objects.create(
            sighting=self.sighting_b1,
            user=self.user_a,
            vote=Verification.Vote.CONFIRM
        )

        response = self.delete_sighting(
            sighting_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Comment.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertFalse(
            Verification.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertTrue(
            Comment.objects.filter(
                id=unrelated_comment.id
            ).exists()
        )

        self.assertTrue(
            Verification.objects.filter(
                id=unrelated_verification.id
            ).exists()
        )

        self.assertTrue(
            get_user_model().objects.filter(
                id=self.user_b.id
            ).exists()
        )
#Test #3 - Cascade deletion of vegetation records

    def test_delete_cascades_vegetation_record(self):

        vegetation = Sighting.objects.create(
            user=self.user_a,
            sighting_type=Sighting.SightingType.VEGETATION,
            description="Oak tree sighting",
            locationLatitude=32.95,
            locationLongitude=-117.16,
            is_public=True
        )

        Vegetation_Sighting.objects.create(
            sighting=vegetation,
            common_name="Oak tree"
        )

        sighting_id = vegetation.id

        response = self.delete_sighting(
            sighting_id,
            self.token_a
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

        self.assertFalse(
            Vegetation_Sighting.objects.filter(
                sighting_id=sighting_id
            ).exists()
        )

        self.assertEqual(Sighting.objects.count(), 3)
#Test #4 - Preserve shared reference data

    def test_delete_preserves_reference_data(self):

        category = SpeciesCategory.objects.create(
            name="Test Mammals"
        )

        species = Species.objects.create(
            common_name="Test Coyote",
            scientific_name="Canis latrans",
            category=category
        )

        Animal_Sighting.objects.filter(
            sighting=self.sighting_a1
        ).update(species_record=species)

        Animal_Sighting.objects.filter(
            sighting=self.sighting_a2
        ).update(species_record=species)

        response = self.delete_sighting(
            self.sighting_a1.id,
            self.token_a
        )

        self.assertEqual(response.status_code, 204)

        self.assertTrue(
            Species.objects.filter(
                id=species.id
            ).exists()
        )

        self.assertTrue(
            SpeciesCategory.objects.filter(
                id=category.id
            ).exists()
        )

        self.assertTrue(
            get_user_model().objects.filter(
                id=self.user_a.id
            ).exists()
        )

        self.assertTrue(
            Animal_Sighting.objects.filter(
                sighting_id=self.sighting_a2.id,
                species_record=species
            ).exists()
        )
#Test #5 - Verify transactional rollback

    def test_delete_transaction_rollback(self):

        sighting_id = self.sighting_a1.id

        original = Sighting.objects.values().get(
            id=sighting_id
        )

        original_animal = Animal_Sighting.objects.values().get(
            sighting_id=sighting_id
        )

        original_delete = Sighting.delete

        def delete_then_fail(instance, *args, **kwargs):

            original_delete(instance, *args, **kwargs)

            raise RuntimeError(
                "Simulated failure after deletion"
            )

        with patch(
            "api.views.Sighting.delete",
            new=delete_then_fail
        ):

            with self.assertLogs("api.views", level="ERROR"):

                response = self.delete_sighting(
                    sighting_id,
                    self.token_a
                )

        self.assertEqual(response.status_code, 500)

        self.assertEqual(
            Sighting.objects.values().get(
                id=sighting_id
            ),
            original
        )

        self.assertEqual(
            Animal_Sighting.objects.values().get(
                sighting_id=sighting_id
            ),
            original_animal
        )

        self.assertEqual(Sighting.objects.count(), 3)

        self.assertEqual(
            Animal_Sighting.objects.count(),
            3
        )
#Test #6 - Verify DELETE with CSRF enforcement

    def test_delete_with_csrf_enforcement(self):

        csrf_client = Client(
            enforce_csrf_checks=True
        )

        sighting_id = self.sighting_a1.id

        response = csrf_client.delete(
            f"/api/sightings/{sighting_id}/"
        )

        self.assertEqual(response.status_code, 401)

        self.assertTrue(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

        response = csrf_client.delete(
            f"/api/sightings/{sighting_id}/",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Sighting.objects.filter(
                id=sighting_id
            ).exists()
        )

#Add the four privacy tests

    # ========================================================
    # Public Endpoint Privacy Tests - Group A
    # ========================================================

    def test_public_sightings_exclude_private_records(self):
        response = self.client.get("/api/sightings/")

        self.assertEqual(response.status_code, 200)

        sighting_ids = {
            item["id"] for item in response.json()
        }

        self.assertEqual(
            sighting_ids,
            {self.sighting_a1.id, self.sighting_b1.id}
        )

        self.assertNotIn(
            self.sighting_a2.id,
            sighting_ids
        )

    def test_public_sightings_exclude_private_records_for_owner(self):
        response = self.client.get(
            "/api/sightings/",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 200)

        sighting_ids = {
            item["id"] for item in response.json()
        }

        self.assertEqual(
            sighting_ids,
            {self.sighting_a1.id, self.sighting_b1.id}
        )

    def test_private_sighting_visible_only_in_personal_list(self):
        public_response = self.client.get("/api/sightings/")

        personal_response = self.client.get(
            "/api/sightings/mine/",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(personal_response.status_code, 200)

        public_ids = {
            item["id"] for item in public_response.json()
        }

        personal_ids = {
            item["id"] for item in personal_response.json()
        }

        self.assertNotIn(self.sighting_a2.id, public_ids)

        self.assertEqual(
            personal_ids,
            {self.sighting_a1.id, self.sighting_a2.id}
        )

    def test_public_sightings_empty_when_all_private(self):
        Sighting.objects.all().update(is_public=False)

        response = self.client.get("/api/sightings/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])


    # ========================================================
    # Public Endpoint Privacy Tests - Group B
    # ========================================================

    def test_public_animal_sightings_exclude_private_records(self):
        response = self.client.get("/api/animal_sightings/")

        self.assertEqual(response.status_code, 200)

        records = response.json()

        self.assertEqual(
            [item["sighting_id"] for item in records],
            sorted([self.sighting_a1.id, self.sighting_b1.id])
        )

        for item in records:
            self.assertEqual(
                set(item.keys()),
                {"sighting_id", "common_name", "species"}
            )

    def test_public_animal_sightings_exclude_private_records_for_owner(self):
        response = self.client.get(
            "/api/animal_sightings/",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 200)

        sighting_ids = {
            item["sighting_id"] for item in response.json()
        }

        self.assertEqual(
            sighting_ids,
            {self.sighting_a1.id, self.sighting_b1.id}
        )

    def create_vegetation_privacy_fixtures(self):
        public_sighting = Sighting.objects.create(
            user=self.user_a,
            sighting_type="VEGETATION",
            description="Public oak tree sighting",
            locationLatitude=32.95,
            locationLongitude=-117.16,
            is_public=True
        )

        private_sighting = Sighting.objects.create(
            user=self.user_a,
            sighting_type="VEGETATION",
            description="Private pine tree sighting",
            locationLatitude=33.10,
            locationLongitude=-117.20,
            is_public=False
        )

        Vegetation_Sighting.objects.create(
            sighting=public_sighting,
            common_name="Oak",
            species="Quercus"
        )

        Vegetation_Sighting.objects.create(
            sighting=private_sighting,
            common_name="Pine",
            species="Pinus"
        )

        return public_sighting, private_sighting

    def test_public_vegetation_sightings_exclude_private_records(self):
        public_sighting, private_sighting = (
            self.create_vegetation_privacy_fixtures()
        )

        response = self.client.get(
            "/api/vegetation_sightings/"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json(),
            [
                {
                    "sighting_id": public_sighting.id,
                    "common_name": "Oak",
                    "species": "Quercus"
                }
            ]
        )

    def test_public_vegetation_sightings_exclude_private_records_for_owner(self):
        public_sighting, private_sighting = (
            self.create_vegetation_privacy_fixtures()
        )

        response = self.client.get(
            "/api/vegetation_sightings/",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 200)

        sighting_ids = {
            item["sighting_id"] for item in response.json()
        }

        self.assertEqual(
            sighting_ids,
            {public_sighting.id}
        )

        self.assertNotIn(
            private_sighting.id,
            sighting_ids
        )

    # ========================================================
    # Public Endpoint Privacy Tests - Group C
    # ========================================================

    def create_image_privacy_fixtures(self):
        Sighting_Image.objects.create(
            sighting=self.sighting_a1,
            image_url="https://example.com/coyote.jpg"
        )

        Sighting_Image.objects.create(
            sighting=self.sighting_a2,
            image_url="https://example.com/bobcat.jpg"
        )

        Sighting_Image.objects.create(
            sighting=self.sighting_b1,
            image_url="https://example.com/deer.jpg"
        )

    def test_public_images_exclude_private_records(self):
        self.create_image_privacy_fixtures()

        response = self.client.get("/api/image/")

        self.assertEqual(response.status_code, 200)

        records = response.json()

        self.assertEqual(
            [item["sighting_id"] for item in records],
            sorted([self.sighting_a1.id, self.sighting_b1.id])
        )

        self.assertEqual(
            {item["image_url"] for item in records},
            {
                "https://example.com/coyote.jpg",
                "https://example.com/deer.jpg"
            }
        )

        for item in records:
            self.assertEqual(
                set(item.keys()),
                {"sighting_id", "image_url"}
            )

    def test_public_images_exclude_private_records_for_owner(self):
        self.create_image_privacy_fixtures()

        response = self.client.get(
            "/api/image/",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 200)

        records = response.json()

        sighting_ids = {
            item["sighting_id"] for item in records
        }

        image_urls = {
            item["image_url"] for item in records
        }

        self.assertEqual(
            sighting_ids,
            {self.sighting_a1.id, self.sighting_b1.id}
        )

        self.assertNotIn(
            self.sighting_a2.id,
            sighting_ids
        )

        self.assertNotIn(
            "https://example.com/bobcat.jpg",
            image_urls
        )

    # ========================================================
    # Sighting Visibility Response Tests
    # ========================================================

    def test_my_sightings_include_visibility_status(self):
        response = self.client.get(
            "/api/sightings/mine/",
            HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
        )

        self.assertEqual(response.status_code, 200)

        records = {
            item["id"]: item
            for item in response.json()
        }

        self.assertIs(
            records[self.sighting_a1.id]["is_public"],
            True
        )

        self.assertIs(
            records[self.sighting_a2.id]["is_public"],
            False
        )

    def test_sighting_detail_includes_visibility_status(self):
        for sighting, expected_visibility in (
            (self.sighting_a1, True),
            (self.sighting_a2, False)
        ):
            with self.subTest(sighting_id=sighting.id):

                response = self.client.get(
                    f"/api/sightings/{sighting.id}/",
                    HTTP_AUTHORIZATION=f"Token {self.token_a.key}"
                )

                self.assertEqual(response.status_code, 200)

                self.assertIs(
                    response.json()["is_public"],
                    expected_visibility
                )



# ============================================================
# SIGHTING TIMEZONE REGRESSION TESTS
# ============================================================

class SightingTimezoneTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="timezone_test_user",
            password="TestPassword123!"
        )

        cls.token = Token.objects.create(user=cls.user)

        cls.observed_at = datetime(
            2026, 11, 29, 2, 0, 0,
            tzinfo=timezone.utc
        )

        cls.sighting = Sighting.objects.create(
            user=cls.user,
            sighting_type=Sighting.SightingType.ANIMAL,
            description="Timezone regression test",
            locationLatitude=32.95,
            locationLongitude=-117.16,
            observed_at=cls.observed_at,
            animal_count=2,
            is_public=True
        )

        Animal_Sighting.objects.create(
            sighting=cls.sighting,
            common_name="Coyote"
        )

    def setUp(self):
        self.url = "/api/sightings/"
        self.mine_url = "/api/sightings/mine/"
        self.detail_url = (
            f"/api/sightings/{self.sighting.id}/"
        )

        self.auth_headers = {
            "HTTP_AUTHORIZATION": f"Token {self.token.key}"
        }

    def assert_utc_timestamp(self, value, expected):
        self.assertIsInstance(value, str)

        parsed = parse_datetime(value)

        self.assertIsNotNone(parsed)
        self.assertIsNotNone(parsed.tzinfo)
        self.assertEqual(parsed.utcoffset(), timedelta(0))
        self.assertEqual(parsed, expected)

    def assert_sighting_timestamps(self, record, sighting):
        self.assert_utc_timestamp(
            record["timestamp"],
            sighting.timestamp
        )

        self.assert_utc_timestamp(
            record["observed_at"],
            sighting.observed_at
        )

    def submit_sighting(self, observed_at):
        payload = {
            "species": "Coyote",
            "latitude": 32.95,
            "longitude": -117.16,
            "observedAt": observed_at,
            "animalCount": 2,
            "behavior": "MOVING",
            "notes": "Timezone POST regression test."
        }

        return self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
            **self.auth_headers
        )

    # Test 1: Public sightings include UTC timestamps.
    def test_public_sightings_timezone(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        records = {
            item["id"]: item
            for item in response.json()
        }

        self.assert_sighting_timestamps(
            records[self.sighting.id],
            self.sighting
        )

    # Test 2: Personal sightings include UTC timestamps.
    def test_my_sightings_timezone(self):
        response = self.client.get(
            self.mine_url,
            **self.auth_headers
        )

        self.assertEqual(response.status_code, 200)

        records = {
            item["id"]: item
            for item in response.json()
        }

        self.assert_sighting_timestamps(
            records[self.sighting.id],
            self.sighting
        )

    # Test 3: Sighting detail includes UTC timestamps.
    def test_sighting_detail_timezone(self):
        response = self.client.get(
            self.detail_url,
            **self.auth_headers
        )

        self.assertEqual(response.status_code, 200)

        self.assert_sighting_timestamps(
            response.json(),
            self.sighting
        )

    # Test 4: Null observation timestamps remain null.
    def test_null_observation_timestamp(self):
        self.sighting.observed_at = None
        self.sighting.save(update_fields=["observed_at"])

        for url in (
            self.url,
            self.mine_url,
            self.detail_url
        ):
            with self.subTest(url=url):
                response = self.client.get(
                    url,
                    **self.auth_headers
                )

                self.assertEqual(response.status_code, 200)

                data = response.json()

                if isinstance(data, list):
                    record = next(
                        item for item in data
                        if item["id"] == self.sighting.id
                    )
                else:
                    record = data

                self.assertIsNone(record["observed_at"])

                self.assert_utc_timestamp(
                    record["timestamp"],
                    self.sighting.timestamp
                )

    # Test 5: POST stores the correct UTC timestamp.
    def test_create_sighting_utc_timestamp(self):
        response = self.submit_sighting(
            "2026-11-29T02:00:00.000Z"
        )

        self.assertEqual(response.status_code, 201)

        sighting = Sighting.objects.get(
            id=response.json()["id"]
        )

        self.assertEqual(
            sighting.observed_at,
            self.observed_at
        )

        detail = self.client.get(
            f"/api/sightings/{sighting.id}/",
            **self.auth_headers
        )

        self.assertEqual(detail.status_code, 200)

        self.assert_sighting_timestamps(
            detail.json(),
            sighting
        )

    # Test 6: PATCH updates the correct UTC timestamp.
    def test_update_sighting_utc_timestamp(self):
        expected = datetime(
            2026, 11, 29, 3, 30, 0,
            tzinfo=timezone.utc
        )

        response = self.client.patch(
            self.detail_url,
            data=json.dumps({
                "observedAt": "2026-11-29T03:30:00.000Z"
            }),
            content_type="application/json",
            **self.auth_headers
        )

        self.assertEqual(response.status_code, 200)

        self.sighting.refresh_from_db()

        self.assertEqual(
            self.sighting.observed_at,
            expected
        )

        detail = self.client.get(
            self.detail_url,
            **self.auth_headers
        )

        self.assertEqual(detail.status_code, 200)

        self.assert_sighting_timestamps(
            detail.json(),
            self.sighting
        )

    # Test 7: Non-UTC offsets are normalized to UTC.
    def test_timezone_offset_normalization(self):
        response = self.submit_sighting(
            "2026-11-28T18:00:00-08:00"
        )

        self.assertEqual(response.status_code, 201)

        sighting = Sighting.objects.get(
            id=response.json()["id"]
        )

        self.assertEqual(
            sighting.observed_at,
            self.observed_at
        )

        detail = self.client.get(
            f"/api/sightings/{sighting.id}/",
            **self.auth_headers
        )

        self.assertEqual(detail.status_code, 200)

        self.assert_sighting_timestamps(
            detail.json(),
            sighting
        )


# ============================================================
# SEARCH, SPECIES DETAIL, STATS AND REGION TESTS
# ============================================================

class ExploreAndStatsAPITests(TestCase):

    def setUp(self):
        from .models import HuntingSeason, Region

        self.user = get_user_model().objects.create_user(
            username="explorer",
            password="TestPassword123!"
        )

        mammal = SpeciesCategory.objects.create(name="Mammal")
        bird = SpeciesCategory.objects.create(name="Bird")

        self.deer = Species.objects.create(
            common_name="Mule Deer",
            scientific_name="Odocoileus hemionus",
            category=mammal,
            is_game_species=True,
        )
        self.hawk = Species.objects.create(
            common_name="Red-tailed Hawk",
            scientific_name="Buteo jamaicensis",
            category=bird,
        )

        HuntingSeason.objects.create(
            species=self.deer,
            zone="D16",
            weapon="General",
            open_month_day="10-11",
            close_month_day="11-02",
        )

        # A large box containing a smaller one: points inside the small
        # box must resolve to the small (more specific) region.
        self.ocean = Region.objects.create(
            name="Big Box", min_lat=32.0, max_lat=34.0,
            min_lon=-118.0, max_lon=-116.0,
        )
        self.mountain = Region.objects.create(
            name="Small Box", min_lat=32.8, max_lat=33.0,
            min_lon=-116.7, max_lon=-116.5,
        )
        Region.objects.create(
            name="Empty Region", min_lat=10, max_lat=11,
            min_lon=10, max_lon=11,
        )

        self.deer_mountain = self.make_sighting(
            self.deer, 32.9, -116.6, "FEEDING",
            datetime(2026, 11, 5, 15, tzinfo=timezone.utc), count=3,
            notes="Doe and two fawns at the meadow edge",
        )
        self.deer_ocean = self.make_sighting(
            self.deer, 33.5, -117.5, "MOVING",
            datetime(2026, 10, 20, 15, tzinfo=timezone.utc),
        )
        self.hawk_mountain = self.make_sighting(
            self.hawk, 32.85, -116.55, "HUNTING",
            datetime(2026, 11, 20, 15, tzinfo=timezone.utc),
        )
        self.private = self.make_sighting(
            self.hawk, 32.85, -116.55, "HUNTING",
            datetime(2026, 11, 21, 15, tzinfo=timezone.utc),
            is_public=False,
        )

    def make_sighting(self, species, lat, lon, behavior, observed_at,
                      count=1, notes="", is_public=True):
        sighting = Sighting.objects.create(
            user=self.user,
            sighting_type=Sighting.SightingType.ANIMAL,
            description=notes or f"{species.common_name} sighting",
            locationLatitude=lat,
            locationLongitude=lon,
            observed_at=observed_at,
            animal_count=count,
            behavior=behavior,
            notes=notes,
            is_public=is_public,
        )
        Animal_Sighting.objects.create(
            sighting=sighting,
            common_name=species.common_name,
            species=species.scientific_name,
            species_record=species,
        )
        return sighting

    def ids(self, query=""):
        response = self.client.get(f"/api/sightings/{query}")
        self.assertEqual(response.status_code, 200)
        return {row["id"] for row in response.json()}

    # ---------------- search and filtering ----------------

    def test_list_excludes_private_and_includes_metadata(self):
        rows = self.client.get("/api/sightings/").json()

        self.assertEqual(len(rows), 3)
        self.assertNotIn(self.private.id, {r["id"] for r in rows})

        deer = next(r for r in rows if r["id"] == self.deer_mountain.id)
        self.assertEqual(deer["species_id"], self.deer.id)
        self.assertEqual(deer["category"], "Mammal")
        self.assertEqual(deer["region_name"], "Small Box")

    def test_filter_by_species(self):
        self.assertEqual(
            self.ids(f"?species={self.deer.id}"),
            {self.deer_mountain.id, self.deer_ocean.id},
        )

    def test_filter_by_category(self):
        self.assertEqual(self.ids("?category=Bird"), {self.hawk_mountain.id})

    def test_filter_by_region_uses_smallest_box(self):
        self.assertEqual(
            self.ids(f"?region={self.mountain.id}"),
            {self.deer_mountain.id, self.hawk_mountain.id},
        )
        self.assertEqual(
            self.ids(f"?region={self.ocean.id}"), {self.deer_ocean.id}
        )

    def test_filter_by_behavior(self):
        self.assertEqual(self.ids("?behavior=HUNTING"), {self.hawk_mountain.id})

    def test_filter_by_date_range_is_inclusive(self):
        self.assertEqual(
            self.ids("?date_from=2026-11-01&date_to=2026-11-20"),
            {self.deer_mountain.id, self.hawk_mountain.id},
        )

    def test_text_search(self):
        self.assertEqual(self.ids("?q=fawns"), {self.deer_mountain.id})
        self.assertEqual(self.ids("?q=buteo"), {self.hawk_mountain.id})

    def test_combined_filters(self):
        self.assertEqual(
            self.ids(f"?species={self.deer.id}&behavior=FEEDING"),
            {self.deer_mountain.id},
        )

    def test_invalid_filters_rejected(self):
        for query in [
            "?behavior=DANCING",
            "?species=abc",
            "?region=-1",
            "?date_from=11/01/2026",
            "?date_from=2026-11-10&date_to=2026-11-01",
        ]:
            with self.subTest(query=query):
                response = self.client.get(f"/api/sightings/{query}")
                self.assertEqual(response.status_code, 400)

    # ---------------- region assignment ----------------

    def test_new_sighting_is_assigned_a_region(self):
        token = Token.objects.create(user=self.user)

        response = self.client.post(
            "/api/sightings/",
            data=json.dumps({
                "species": "Mule Deer",
                "latitude": 32.9,
                "longitude": -116.6,
                "observedAt": "2026-11-28T12:00:00Z",
                "animalCount": 1,
            }),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {token.key}",
        )

        self.assertEqual(response.status_code, 201)
        sighting = Sighting.objects.get(id=response.json()["id"])
        self.assertEqual(sighting.region_id, self.mountain.id)

    def test_region_lookup(self):
        response = self.client.get("/api/regions/lookup/?lat=32.9&lon=-116.6")
        self.assertEqual(response.json()["region"]["name"], "Small Box")

        response = self.client.get("/api/regions/lookup/?lat=0&lon=0")
        self.assertIsNone(response.json()["region"])

        response = self.client.get("/api/regions/lookup/?lat=abc&lon=0")
        self.assertEqual(response.status_code, 400)

    # ---------------- species ----------------

    def test_species_list_counts_public_sightings(self):
        rows = self.client.get("/api/species/").json()
        counts = {r["common_name"]: r["sighting_count"] for r in rows}

        self.assertEqual(counts["Mule Deer"], 2)
        self.assertEqual(counts["Red-tailed Hawk"], 1)

    def test_species_detail(self):
        response = self.client.get(f"/api/species/{self.deer.id}/")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["common_name"], "Mule Deer")
        self.assertEqual(data["category"], "Mammal")
        self.assertEqual(data["stats"]["sighting_count"], 2)
        self.assertEqual(data["stats"]["animal_count"], 4)
        self.assertEqual(len(data["hunting_seasons"]), 1)
        self.assertEqual(len(data["recent_sightings"]), 2)
        self.assertEqual(len(data["monthly"]), 12)
        self.assertEqual(
            {b["behavior"] for b in data["behaviors"]},
            {"FEEDING", "MOVING"},
        )

    def test_species_detail_not_found(self):
        response = self.client.get("/api/species/999999/")
        self.assertEqual(response.status_code, 404)

    # ---------------- stats ----------------

    def test_stats(self):
        data = self.client.get("/api/stats/").json()

        self.assertEqual(data["totals"]["sightings"], 3)
        self.assertEqual(data["totals"]["animals"], 5)
        self.assertEqual(data["totals"]["species"], 2)
        self.assertEqual(data["totals"]["regions"], 2)

        self.assertEqual(data["top_species"][0]["name"], "Mule Deer")
        self.assertEqual(data["top_species"][0]["sightings"], 2)

        regions = {r["name"]: r["sightings"] for r in data["regions"]}
        self.assertEqual(regions["Small Box"], 2)
        self.assertEqual(regions["Big Box"], 1)
        self.assertEqual(regions["Empty Region"], 0)

        self.assertEqual(len(data["monthly"]), 12)
        self.assertEqual(
            sum(m["sightings"] for m in data["monthly"]),
            sum(
                1 for s in Sighting.objects.filter(is_public=True)
                if s.observed_at >= self.month_start(11)
            ),
        )

    def month_start(self, months_back):
        now = datetime.now(timezone.utc)
        year, month = now.year, now.month - months_back
        while month < 1:
            month += 12
            year -= 1
        return datetime(year, month, 1, tzinfo=timezone.utc)
