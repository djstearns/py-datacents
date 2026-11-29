"""Circle developer-controlled wallet payouts using Circle's Python SDK."""

from __future__ import annotations

import math
import time
import warnings
from dataclasses import dataclass
from datetime import datetime, timezone
from hmac import compare_digest
from typing import Any, Callable, Mapping
from uuid import UUID, uuid4


class CirclePayoutError(RuntimeError):
    """Raised when Circle returns a non-success terminal transaction state."""

    def __init__(
        self,
        message: str,
        *,
        transaction_id: str | None = None,
        idempotency_key: str | None = None,
        state: str | None = None,
    ) -> None:
        self.transaction_id = transaction_id
        self.idempotency_key = idempotency_key
        self.state = state
        super().__init__(message)


class CirclePayoutTimeout(TimeoutError):
    """Raised when a Circle transaction has not reached a terminal state in time."""

    def __init__(self, transaction_id: str, idempotency_key: str) -> None:
        self.transaction_id = transaction_id
        self.idempotency_key = idempotency_key
        super().__init__(
            "Circle transaction did not reach a terminal state before timeout; "
            f"resume polling transaction {transaction_id} with idempotency key "
            f"{idempotency_key}"
        )


@dataclass(frozen=True)
class CircleConfig:
    api_key: str
    entity_secret: str
    environment: str
    blockchain: str
    token_address: str
    source_wallet_id: str
    source_wallet_address: str
    poll_interval: float = 3.0
    poll_timeout: float = 300.0
    large_transfer_threshold_atomic: int = 100_000_000

    def __post_init__(self) -> None:
        for name in (
            "api_key",
            "entity_secret",
            "blockchain",
            "token_address",
            "source_wallet_id",
            "source_wallet_address",
        ):
            if not getattr(self, name):
                raise ValueError(f"{name} must not be empty")
        if self.environment not in {"TESTNET", "MAINNET"}:
            raise ValueError("environment must be TESTNET or MAINNET")
        if (
            not math.isfinite(self.poll_interval)
            or not math.isfinite(self.poll_timeout)
            or self.poll_interval <= 0
            or self.poll_timeout <= 0
        ):
            raise ValueError("poll_interval and poll_timeout must be positive")
        if self.large_transfer_threshold_atomic <= 0:
            raise ValueError("large_transfer_threshold_atomic must be positive")
        if len(self.entity_secret) != 64:
            raise ValueError("entity_secret must be a 32-byte hexadecimal value")
        try:
            int(self.entity_secret, 16)
        except ValueError as exc:
            raise ValueError("entity_secret must be a 32-byte hexadecimal value") from exc


@dataclass(frozen=True)
class CirclePayout:
    contributor_id: str
    environment: str
    source_wallet_id: str
    source_wallet_address: str
    destination_address: str
    asset: str
    blockchain: str
    amount_atomic: int
    idempotency_key: str
    transaction_id: str
    state: str
    settled_at: datetime | None
    transaction_hash: str | None = None


def _circle_sdk(api_key: str, entity_secret: str) -> tuple[Any, Any]:
    try:
        from circle.web3 import developer_controlled_wallets, utils
    except ImportError as exc:
        raise RuntimeError(
            "Circle's developer-controlled-wallets SDK is unavailable; "
            "install the project dependencies"
        ) from exc

    client = utils.init_developer_controlled_wallets_client(
        api_key=api_key,
        entity_secret=entity_secret,
    )
    return (
        developer_controlled_wallets.TransactionsApi(client),
        developer_controlled_wallets.CreateTransferTransactionForDeveloperRequest,
    )


def _as_mapping(value: Any) -> Mapping[str, Any]:
    if isinstance(value, Mapping):
        return value
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        return to_dict()
    raise TypeError("Circle SDK returned a response in an unexpected format")


def _response_data(response: Any) -> Mapping[str, Any]:
    data = getattr(response, "data", None)
    if data is None:
        raise CirclePayoutError("Circle response did not contain data")
    return _as_mapping(data)


def _amount_in_usdc(amount_atomic: int) -> str:
    whole, fractional = divmod(amount_atomic, 1_000_000)
    if not fractional:
        return str(whole)
    return f"{whole}.{fractional:06d}".rstrip("0")


class CirclePaymentsClient:
    """Submit USDC transfers and wait for Circle's terminal transaction state."""

    TERMINAL_STATES = frozenset({"COMPLETE", "FAILED", "DENIED", "CANCELLED", "STUCK"})

    def __init__(
        self,
        config: CircleConfig,
        *,
        transactions_api: Any | None = None,
        request_factory: Callable[[Mapping[str, Any]], Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._config = config
        if transactions_api is None or request_factory is None:
            sdk_api, sdk_request_factory = _circle_sdk(
                config.api_key, config.entity_secret
            )
            transactions_api = transactions_api or sdk_api
            request_factory = request_factory or (
                lambda payload: sdk_request_factory.from_dict(dict(payload))
            )
        self._transactions_api = transactions_api
        self._request_factory = request_factory
        self._sleep = sleep
        self._monotonic = monotonic

    @staticmethod
    def mainnet_confirmation(
        blockchain: str,
        token_address: str,
        source_wallet_id: str,
        destination_address: str,
        amount_atomic: int,
    ) -> str:
        """Return the exact value a caller must confirm before a mainnet payout."""
        return (
            f"{blockchain}|{token_address}|{source_wallet_id}|"
            f"{destination_address}|{amount_atomic}"
        )

    def transfer_usdc(
        self,
        *,
        contributor_id: str,
        destination_address: str,
        amount_atomic: int,
        idempotency_key: str | None = None,
        mainnet_confirmation: str | None = None,
        wait: bool = True,
    ) -> CirclePayout:
        if not contributor_id:
            raise ValueError("contributor_id must not be empty")
        if not destination_address:
            raise ValueError("destination_address must not be empty")
        if isinstance(amount_atomic, bool) or not isinstance(amount_atomic, int):
            raise TypeError("amount_atomic must be an integer number of USDC units")
        if amount_atomic <= 0:
            raise ValueError("amount_atomic must be a positive integer")
        if self._config.environment == "MAINNET":
            required_confirmation = self.mainnet_confirmation(
                self._config.blockchain,
                self._config.token_address,
                self._config.source_wallet_id,
                destination_address,
                amount_atomic,
            )
            if mainnet_confirmation is None or not compare_digest(
                mainnet_confirmation, required_confirmation
            ):
                raise ValueError(
                    "MAINNET payout requires confirmation of chain, token, source, "
                    "destination, and amount using mainnet_confirmation()"
                )
        if amount_atomic >= self._config.large_transfer_threshold_atomic:
            warnings.warn(
                "USDC payout is above the configured large-transfer threshold",
                RuntimeWarning,
                stacklevel=2,
            )

        key = idempotency_key or str(uuid4())
        try:
            parsed_key = UUID(key)
        except (ValueError, AttributeError) as exc:
            raise ValueError("idempotency_key must be a UUID v4") from exc
        if parsed_key.version != 4:
            raise ValueError("idempotency_key must be a UUID v4")

        request = self._request_factory(
            {
                "walletId": self._config.source_wallet_id,
                "blockchain": self._config.blockchain,
                "destinationAddress": destination_address,
                "tokenAddress": self._config.token_address,
                "amounts": [_amount_in_usdc(amount_atomic)],
                "feeLevel": "MEDIUM",
                "idempotencyKey": key,
            }
        )
        response = self._transactions_api.create_developer_transaction_transfer(
            request
        )
        data = _response_data(response)
        transaction_id = data.get("id")
        state = data.get("state")
        if not transaction_id or not state:
            raise CirclePayoutError(
                "Circle transfer response did not include transaction ID and state"
            )

        if wait:
            data = self.wait_for_transaction(transaction_id, key, initial_data=data)
            state = data["state"]
        if state in {"FAILED", "DENIED", "CANCELLED", "STUCK"}:
            raise CirclePayoutError(
                f"Circle transaction {transaction_id} ended in state {state}",
                transaction_id=str(transaction_id),
                idempotency_key=key,
                state=str(state),
            )
        settled_at = datetime.now(timezone.utc) if state == "COMPLETE" else None
        return CirclePayout(
            contributor_id=contributor_id,
            environment=self._config.environment,
            source_wallet_id=self._config.source_wallet_id,
            source_wallet_address=self._config.source_wallet_address,
            destination_address=destination_address,
            asset="USDC",
            blockchain=self._config.blockchain,
            amount_atomic=amount_atomic,
            idempotency_key=key,
            transaction_id=str(transaction_id),
            state=str(state),
            settled_at=settled_at,
            transaction_hash=data.get("txHash") or data.get("tx_hash"),
        )

    def wait_for_transaction(
        self,
        transaction_id: str,
        idempotency_key: str,
        *,
        initial_data: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        current = dict(initial_data or {})
        state = current.get("state")
        deadline = self._monotonic() + self._config.poll_timeout
        while state not in self.TERMINAL_STATES:
            remaining = deadline - self._monotonic()
            if remaining <= 0:
                raise CirclePayoutTimeout(transaction_id, idempotency_key)
            self._sleep(min(self._config.poll_interval, remaining))
            response = self._transactions_api.get_transaction(id=transaction_id)
            data = _response_data(response)
            transaction = data.get("transaction")
            if transaction is None:
                raise CirclePayoutError(
                    f"Circle response omitted transaction {transaction_id}"
                )
            current = dict(_as_mapping(transaction))
            state = current.get("state")
            if not state:
                raise CirclePayoutError(
                    f"Circle response omitted transaction state for {transaction_id}"
                )

        if state != "COMPLETE":
            raise CirclePayoutError(
                f"Circle transaction {transaction_id} ended in state {state}",
                transaction_id=transaction_id,
                idempotency_key=idempotency_key,
                state=str(state),
            )
        return current
