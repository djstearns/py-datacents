from __future__ import annotations

import unittest

from datacents import SnowflakeConfig, SnowflakePublisher


class FakeCursor:
    def __init__(self):
        self.statement = None
        self.values = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        pass

    def executemany(self, statement, values):
        self.statement = statement
        self.values = values


class FakeConnection:
    def __init__(self):
        self.cursor_instance = FakeCursor()
        self.committed = False
        self.closed = False

    def cursor(self):
        return self.cursor_instance

    def commit(self):
        self.committed = True

    def close(self):
        self.closed = True


class SnowflakePublisherTests(unittest.TestCase):
    def test_inserts_weather_rows_and_commits(self):
        connection = FakeConnection()
        factory_calls = []

        def factory(**kwargs):
            factory_calls.append(kwargs)
            return connection

        publisher = SnowflakePublisher(
            SnowflakeConfig(
                database="DATACENTS",
                schemas={
                    "utilities": "UTILITIES",
                    "content": "CONTENT",
                    "cybersecurity": "CYBERSECURITY",
                    "weather": "WEATHER",
                },
                properties={"account": "test", "user": "test"},
            ),
            connection_factory=factory,
        )
        event = {
            "event_id": "b3f4a881-455f-4d4a-9b41-6b7419e5e1c0",
            "contributor_id": "test-contributor",
            "event_timestamp": "2026-01-15T12:00:00Z",
            "sensor_id": "test-weather-sensor",
            "measurement_type": "temperature",
            "value_number": 21.4,
            "value_text": None,
            "unit": "C",
            "location": {},
        }

        receipt = publisher.publish_event("weather.weather_sensor_readings", event)

        self.assertEqual(receipt.row_count, 1)
        self.assertEqual(factory_calls, [{"account": "test", "user": "test"}])
        self.assertIn("INSERT INTO DATACENTS.WEATHER.weather_sensor_readings", connection.cursor_instance.statement)
        self.assertEqual(len(connection.cursor_instance.values), 1)
        self.assertEqual(
            connection.cursor_instance.values[0][2], "2026-01-15T12:00:00+00:00"
        )
        self.assertTrue(connection.committed)
        publisher.close()
        self.assertTrue(connection.closed)

    def test_does_not_connect_for_empty_batch(self):
        factory_calls = []
        publisher = SnowflakePublisher(
            SnowflakeConfig(
                database="DATACENTS",
                schemas={
                    "utilities": "UTILITIES",
                    "content": "CONTENT",
                    "cybersecurity": "CYBERSECURITY",
                },
                properties={"account": "test"},
            ),
            connection_factory=lambda **kwargs: factory_calls.append(kwargs),
        )

        receipt = publisher.publish_batch("weather.weather_sensor_readings", [])

        self.assertEqual(receipt.row_count, 0)
        self.assertEqual(factory_calls, [])

