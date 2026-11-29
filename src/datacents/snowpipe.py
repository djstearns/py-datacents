"""Snowpipe Streaming publisher for Datacents event batches."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Sequence
from uuid import uuid4

from .events import DATASETS, Dataset, validate_and_flatten_batch

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")
_ClientFactory = Callable[..., Any]


@dataclass(frozen=True)
class SnowpipeConfig:
    database: str
    schemas: Mapping[str, str]
    properties: Mapping[str, Any]
    table_names: Mapping[str, str] | None = None
    client_name: str = "datacents"
    acknowledgement_timeout: float = 60.0

    def __post_init__(self) -> None:
        _validate_identifier(self.database, "database")
        for product in ("utilities", "content", "cybersecurity"):
            if product not in self.schemas:
                raise ValueError(f"schemas must define a Snowflake schema for {product}")
            _validate_identifier(self.schemas[product], f"{product} schema")
        if "weather" in self.schemas:
            _validate_identifier(self.schemas["weather"], "weather schema")
        if self.table_names is not None:
            unknown_tables = set(self.table_names) - set(DATASETS)
            if unknown_tables:
                raise ValueError(
                    f"table_names contains unknown datasets: {sorted(unknown_tables)}"
                )
            for name in DATASETS:
                if name in self.table_names:
                    _validate_identifier(self.table_names[name], f"{name} table")
        if (
            not math.isfinite(self.acknowledgement_timeout)
            or self.acknowledgement_timeout <= 0
        ):
            raise ValueError("acknowledgement_timeout must be positive")
        if not self.properties:
            raise ValueError("Snowpipe connection properties must not be empty")


@dataclass(frozen=True)
class BatchReceipt:
    dataset: str
    row_count: int
    acknowledged_at: datetime


def _validate_identifier(value: str, label: str) -> None:
    if not _IDENTIFIER.fullmatch(value):
        raise ValueError(f"{label} must be a simple Snowflake identifier")


def _snowpipe_client_factory(**kwargs: Any) -> Any:
    try:
        from snowflake.ingest.streaming import StreamingIngestClient
    except ImportError as exc:
        raise RuntimeError(
            "Snowpipe Streaming is unavailable; install snowpipe-streaming separately"
        ) from exc
    return StreamingIngestClient.from_table(**kwargs)


class SnowpipeStreamingPublisher:
    """Publish validated data-product events through Snowpipe Elastic Channels."""

    def __init__(
        self,
        config: SnowpipeConfig,
        *,
        client_factory: _ClientFactory | None = None,
    ) -> None:
        self._config = config
        self._client_factory = client_factory or _snowpipe_client_factory
        self._clients: dict[str, tuple[Any, Any]] = {}
        self._closed = False

    def publish_batch(
        self, dataset_name: str, events: Sequence[Mapping[str, Any]]
    ) -> BatchReceipt:
        if self._closed:
            raise RuntimeError("publisher is closed")
        rows = validate_and_flatten_batch(dataset_name, events)
        if not rows:
            return BatchReceipt(dataset_name, 0, datetime.now(timezone.utc))

        dataset = DATASETS[dataset_name]
        client, channel = self._get_channel(dataset_name, dataset)
        future = channel.append_rows_with_wait(rows, str(uuid4()))
        future.result(timeout=self._config.acknowledgement_timeout)
        return BatchReceipt(dataset_name, len(rows), datetime.now(timezone.utc))

    def publish_event(
        self, dataset_name: str, event: Mapping[str, Any]
    ) -> BatchReceipt:
        return self.publish_batch(dataset_name, [event])

    def _get_channel(self, dataset_name: str, dataset: Dataset) -> tuple[Any, Any]:
        existing = self._clients.get(dataset_name)
        if existing is not None:
            return existing

        schema_name = self._config.schemas.get(dataset.product)
        if schema_name is None:
            raise ValueError(
                f"schemas must define a Snowflake schema for {dataset.product}"
            )
        table_name = (
            self._config.table_names.get(dataset_name, dataset.table)
            if self._config.table_names is not None
            else dataset.table
        )
        client = self._client_factory(
            client_name=f"{self._config.client_name}-{dataset_name.replace('.', '-')}",
            db_name=self._config.database,
            schema_name=schema_name,
            table_name=table_name,
            properties=dict(self._config.properties),
        )
        channel = client.get_elastic_channel()
        self._clients[dataset_name] = (client, channel)
        return client, channel

    def close(self) -> None:
        if self._closed:
            return
        for client, _ in self._clients.values():
            client.close()
        self._closed = True

    def __enter__(self) -> SnowpipeStreamingPublisher:
        if self._closed:
            raise RuntimeError("publisher is closed")
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()
