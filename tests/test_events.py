from __future__ import annotations

import unittest
from uuid import uuid4

from datacents import EventValidationError, validate_and_flatten_batch

from support import electric_event


class EventValidationTests(unittest.TestCase):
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
