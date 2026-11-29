from __future__ import annotations

import unittest
from uuid import uuid4

from datacents import EventValidationError, validate_and_flatten_batch

from support import electric_event


class EventValidationTests(unittest.TestCase):
    def test_flattens_weather_observation_and_normalizes_timestamp(self):
        event = {
            "event_id": str(uuid4()),
            "contributor_id": "hashed-user",
            "event_timestamp": "2025-01-15T12:00:00-08:00",
            "sensor_id": "pseudonymous-sensor",
            "measurement_type": "temperature",
            "value_number": 21.4,
            "value_text": None,
            "unit": "C",
            "location": {},
        }

        row = validate_and_flatten_batch("weather.weather_sensor_readings", [event])[0]

        self.assertEqual(row["EVENT_TIMESTAMP"], "2025-01-15T20:00:00+00:00")
        self.assertEqual(row["SENSOR_ID"], "pseudonymous-sensor")
        self.assertEqual(row["VALUE_NUMBER"], 21.4)
        self.assertIsNone(row["VALUE_TEXT"])

    def test_rejects_weather_value_shape_or_unit_mismatch(self):
        event = {
            "event_id": str(uuid4()),
            "contributor_id": "hashed-user",
            "event_timestamp": "2025-01-15T12:00:00Z",
            "sensor_id": "pseudonymous-sensor",
            "measurement_type": "temperature",
            "value_number": 21.4,
            "value_text": "sunny",
            "unit": "C",
        }
        with self.assertRaisesRegex(EventValidationError, "null value_text"):
            validate_and_flatten_batch("weather.weather_sensor_readings", [event])

        event["value_text"] = None
        event["unit"] = "F"
        with self.assertRaisesRegex(EventValidationError, "unit for temperature"):
            validate_and_flatten_batch("weather.weather_sensor_readings", [event])

    def test_accepts_weather_condition_as_text_only(self):
        event = {
            "event_id": str(uuid4()),
            "contributor_id": "hashed-user",
            "event_timestamp": "2025-01-15T12:00:00Z",
            "sensor_id": "pseudonymous-sensor",
            "measurement_type": "condition",
            "value_number": None,
            "value_text": "sunny",
            "unit": "condition",
        }

        row = validate_and_flatten_batch("weather.weather_sensor_readings", [event])[0]

        self.assertIsNone(row["VALUE_NUMBER"])
        self.assertEqual(row["VALUE_TEXT"], "sunny")

    def test_flattens_nested_fields_and_normalizes_timestamp(self):
        row = validate_and_flatten_batch(
            "utilities.electric_usage_events", [electric_event()]
        )[0]
        self.assertEqual(row["COUNTRY"], "US")
        self.assertEqual(row["DEVICE_TYPE"], "smart_meter")
        self.assertTrue(row["TIMESTAMP"].endswith("+00:00"))

    def test_rejects_fields_outside_privacy_schema(self):
        event = electric_event()
        event["location"]["street_address"] = "1 Example Street"
        with self.assertRaisesRegex(EventValidationError, "street_address"):
            validate_and_flatten_batch("utilities.electric_usage_events", [event])

    def test_rejects_duplicate_contributor_timestamp(self):
        first = electric_event()
        second = electric_event(event_id=str(uuid4()))
        second["timestamp"] = first["timestamp"]
        with self.assertRaisesRegex(EventValidationError, "duplicate contributor"):
            validate_and_flatten_batch(
                "utilities.electric_usage_events", [first, second]
            )

    def test_rejects_out_of_range_power_reading(self):
        with self.assertRaisesRegex(EventValidationError, "power_w"):
            validate_and_flatten_batch(
                "utilities.electric_usage_events",
                [electric_event(power_w=50_000)],
            )

    def test_rejects_unmasked_security_ip_addresses(self):
        event = {
            "event_id": str(uuid4()),
            "contributor_id": "hashed-user",
            "timestamp": "2025-01-01T12:34:38-08:00",
            "event_type": "port_scan",
            "severity": "medium",
            "source": {"ip_prefix": "192.168.1.25"},
        }
        with self.assertRaisesRegex(EventValidationError, "IPv4 prefix"):
            validate_and_flatten_batch(
                "cybersecurity.network_security_events", [event]
            )

    def test_rounds_security_timestamps_to_minute_in_utc(self):
        event = {
            "event_id": str(uuid4()),
            "contributor_id": "hashed-user",
            "timestamp": "2025-01-01T12:34:38-08:00",
            "event_type": "port_scan",
            "severity": "medium",
        }
        row = validate_and_flatten_batch(
            "cybersecurity.network_security_events", [event]
        )[0]
        self.assertEqual(row["TIMESTAMP"], "2025-01-01T20:35:00+00:00")
