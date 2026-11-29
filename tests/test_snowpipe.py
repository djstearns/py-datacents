from __future__ import annotations

import unittest

from datacents import SnowpipeConfig, SnowpipeStreamingPublisher

from support import electric_event


class FakeFuture:
    def __init__(self):
        self.timeout = None

    def result(self, timeout=None):
        self.timeout = timeout


class FakeChannel:
    def __init__(self):
        self.rows = None
        self.token = None
        self.future = FakeFuture()

    def append_rows_with_wait(self, rows, token):
        self.rows = rows
        self.token = token
        return self.future


class FakeSnowpipeClient:
    def __init__(self):
        self.channel = FakeChannel()
        self.closed = False

    def get_elastic_channel(self):
        return self.channel

    def close(self):
        self.closed = True


class SnowpipeTests(unittest.TestCase):
    def test_publishes_only_after_waiting_for_acknowledgement(self):
        fake_client = FakeSnowpipeClient()
        factory_calls = []

        def factory(**kwargs):
            factory_calls.append(kwargs)
            return fake_client

        publisher = SnowpipeStreamingPublisher(
            SnowpipeConfig(
                database="DATACENTS",
                schemas={
                    "utilities": "UTILITIES",
                    "content": "CONTENT",
                    "cybersecurity": "CYBERSECURITY",
                },
                properties={"account": "test", "user": "test"},
                acknowledgement_timeout=17,
            ),
            client_factory=factory,
        )
        receipt = publisher.publish_event(
            "utilities.electric_usage_events", electric_event()
        )

        self.assertEqual(receipt.row_count, 1)
        self.assertEqual(fake_client.channel.future.timeout, 17)
        self.assertEqual(factory_calls[0]["schema_name"], "UTILITIES")
        self.assertEqual(factory_calls[0]["table_name"], "electric_usage_events")
        publisher.close()
        self.assertTrue(fake_client.closed)
