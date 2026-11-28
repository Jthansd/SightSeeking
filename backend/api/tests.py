
import json

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.authtoken.models import Token

from .models import Animal_Sighting, Sighting
from .views import validate_coordinates, validate_animal_count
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
