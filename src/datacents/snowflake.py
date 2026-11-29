"""Direct Snowflake Connector publisher for Datacents event batches."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Sequence

from .events import DATASETS, validate_and_flatten_batch
from .snowpipe import BatchReceipt, _validate_identifier

_ConnectionFactory = Callable[..., Any]


@dataclass(frozen=True)
class SnowflakeConfig:
    database: str
    schemas: Mapping[str, str]
    properties: Mapping[str, Any]
    table_names: Mapping[str, str] | None = None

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
        if not self.properties:
            raise ValueError("Snowflake connection properties must not be empty")


def _snowflake_connection_factory(**kwargs: Any) -> Any:
    try:
        import snowflake.connector
    except ImportError as exc:
        raise RuntimeError(
            "Snowflake Connector is unavailable; install the project dependencies"
        ) from exc
    return snowflake.connector.connect(**kwargs)


class SnowflakePublisher:
    """Publish validated data-product events using Snowflake SQL inserts."""

    def __init__(
        self,
        config: SnowflakeConfig,
        *,
        connection_factory: _ConnectionFactory | None = None,
    ) -> None:
        self._config = config
        self._connection_factory = (
            connection_factory or _snowflake_connection_factory
        )
        self._connection: Any | None = None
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
        columns = tuple(dataset.columns.values())
        qualified_table = ".".join(
            (self._config.database, schema_name, table_name)
        )
        placeholders = ", ".join("%s" for _ in columns)
        column_list = ", ".join(columns)
        statement = (
            f"INSERT INTO {qualified_table} ({column_list}) "
            f"VALUES ({placeholders})"
        )
        values = [tuple(row.get(column) for column in columns) for row in rows]

        connection = self._get_connection()
        with connection.cursor() as cursor:
            cursor.executemany(statement, values)
        connection.commit()
        return BatchReceipt(dataset_name, len(rows), datetime.now(timezone.utc))

    def publish_event(
        self, dataset_name: str, event: Mapping[str, Any]
    ) -> BatchReceipt:
        return self.publish_batch(dataset_name, [event])

    def _get_connection(self) -> Any:
        if self._connection is None:
            self._connection = self._connection_factory(
                **dict(self._config.properties)
            )
        return self._connection

    def close(self) -> None:
        if self._closed:
            return
        if self._connection is not None:
            self._connection.close()
        self._closed = True

    def __enter__(self) -> SnowflakePublisher:
        if self._closed:
            raise RuntimeError("publisher is closed")
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()
