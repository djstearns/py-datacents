from __future__ import annotations

import unittest
import warnings
from types import SimpleNamespace

from datacents import CircleConfig, CirclePayoutError, CirclePaymentsClient


class FakeCircleApi:
    def __init__(self, states):
        self.states = iter(states)
        self.request = None

    def create_developer_transaction_transfer(self, request):
        self.request = request
        return SimpleNamespace(data={"id": "tx-1", "state": "INITIATED"})

    def get_transaction(self, id):
        return SimpleNamespace(
            data={"transaction": {"id": id, "state": next(self.states)}}
        )


def circle_config(environment="TESTNET"):
    return CircleConfig(
        api_key="test-key",
        entity_secret="a" * 64,
        environment=environment,
        blockchain="ARC-TESTNET" if environment == "TESTNET" else "ARC-MAINNET",
        token_address="0x" + "1" * 40,
        source_wallet_id="source-wallet",
        source_wallet_address="0x" + "2" * 40,
        poll_interval=0.01,
        poll_timeout=1,
    )


class CircleTests(unittest.TestCase):
    def test_transfer_sends_atomic_usdc_and_waits_for_completion(self):
        api = FakeCircleApi(["COMPLETE"])
        client = CirclePaymentsClient(
            circle_config(),
            transactions_api=api,
            request_factory=lambda payload: payload,
            sleep=lambda _: None,
        )
        payout = client.transfer_usdc(
            contributor_id="hashed-user",
            destination_address="0x" + "3" * 40,
            amount_atomic=1_250_000,
        )

        self.assertEqual(api.request["amounts"], ["1.25"])
        self.assertEqual(api.request["walletId"], "source-wallet")
        self.assertEqual(payout.state, "COMPLETE")
        self.assertEqual(len(payout.idempotency_key), 36)
        self.assertIsNotNone(payout.settled_at)

    def test_transfer_uses_exact_usdc_decimal_format(self):
        api = FakeCircleApi(["COMPLETE"])
        client = CirclePaymentsClient(
            circle_config(),
            transactions_api=api,
            request_factory=lambda payload: payload,
            sleep=lambda _: None,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            client.transfer_usdc(
                contributor_id="hashed-user",
                destination_address="0x" + "3" * 40,
                amount_atomic=9_007_199_254_740_993,
            )
        self.assertEqual(api.request["amounts"], ["9007199254.740993"])

    def test_mainnet_requires_confirmation_for_exact_transfer(self):
        client = CirclePaymentsClient(
            circle_config("MAINNET"),
            transactions_api=FakeCircleApi([]),
            request_factory=lambda payload: payload,
        )
        transfer = {
            "contributor_id": "hashed-user",
            "destination_address": "0x" + "3" * 40,
            "amount_atomic": 500_000,
        }
        with self.assertRaisesRegex(ValueError, "MAINNET"):
            client.transfer_usdc(**transfer)

        confirmation = client.mainnet_confirmation(
            "ARC-MAINNET",
            "0x" + "1" * 40,
            "source-wallet",
            transfer["destination_address"],
            transfer["amount_atomic"],
        )
        self.assertEqual(
            client.transfer_usdc(
                **transfer,
                mainnet_confirmation=confirmation,
                wait=False,
            ).state,
            "INITIATED",
        )

    def test_failed_circle_state_is_not_reported_as_success(self):
        client = CirclePaymentsClient(
            circle_config(),
            transactions_api=FakeCircleApi(["DENIED"]),
            request_factory=lambda payload: payload,
            sleep=lambda _: None,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with self.assertRaisesRegex(CirclePayoutError, "DENIED"):
                client.transfer_usdc(
                    contributor_id="hashed-user",
                    destination_address="0x" + "3" * 40,
                    amount_atomic=100_000_000,
                )
