# py-datacents

A Python library for Home Assistant integrations that publish privacy-conscious
data-product events to Snowflake and submit contributor USDC payouts through
Circle developer-controlled wallets.

## Install

```shell
pip install py-datacents
```

## Publish data to Snowflake

Create a table for each dataset and configure Snowflake Connector
authentication. Pass the database, schema names, and connection properties to
the publisher; credentials are not read from source files or logged.

```python
from datetime import datetime, timezone
from uuid import uuid4

from datacents import SnowflakeConfig, SnowflakePublisher

publisher = SnowflakePublisher(
    SnowflakeConfig(
        database="DATACENTS",
        schemas={
            "utilities": "UTILITIES",
            "content": "CONTENT",
            "cybersecurity": "CYBERSECURITY",
            "weather": "WEATHER",
        },
        properties={
            "account": "your_account",
            "user": "DATACENTS_INGEST",
            "private_key_file": "/run/secrets/snowflake_key.p8",
            "url": "https://your_account.snowflakecomputing.com",
            "role": "DATACENTS_INGEST_ROLE",
        },
    )
)

electric_event = {
    "event_id": str(uuid4()),
    "contributor_id": "hashed_contributor_id",
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "reading_type": "instantaneous",
    "power_w": 500.0,
    "energy_kwh": 0.5,
    "location": {
        "country": "US",
        "state_province": "CA",
        "postal_code_prefix": "941",
        "timezone": "America/Los_Angeles",
    },
    "device_metadata": {
        "device_type": "smart_meter",
        "manufacturer": "example",
    },
}

publisher.publish_batch(
    "utilities.electric_usage_events",
    [electric_event],
)
publisher.close()
```

Supported dataset identifiers and maximum batch sizes are:

| Dataset | Maximum events per batch |
| --- | ---: |
| `utilities.electric_usage_events` | 1000 |
| `utilities.water_usage_events` | 1000 |
| `content.media_playback_events` | 100 |
| `content.voice_assistant_interactions` | 100 |
| `content.content_discovery_events` | 100 |
| `cybersecurity.network_security_events` | 500 |
| `cybersecurity.iot_device_security_events` | 500 |
| `cybersecurity.authentication_events` | 500 |
| `cybersecurity.malware_threat_events` | 500 |
| `weather.weather_sensor_readings` | 1000 |

Nested event fields are flattened to the columns described by the data-product
specifications. Each batch is inserted and committed before the call returns;
keep the source events until it succeeds so the caller can decide how to
recover from a failure.

`SnowpipeStreamingPublisher` remains available for compatibility, but
`snowpipe-streaming` is no longer installed by this project. Install it
separately if you still use that publisher.

## Submit Circle USDC payouts

Use Circle TESTNET credentials for development. Configure a separate client,
wallet set, and credentials for each environment. The entity secret and API key
must come from a secret manager or the Home Assistant integration's protected
configuration; never expose them in frontend code or logs.

```python
from datacents import CircleConfig, CirclePaymentsClient

payments = CirclePaymentsClient(
    CircleConfig(
        api_key="read from a secret store",
        entity_secret="64 hexadecimal characters from a secret store",
        environment="TESTNET",
        blockchain="ARC-TESTNET",
        token_address="the configured USDC token contract",
        source_wallet_id="the platform payout wallet ID",
        source_wallet_address="the platform payout wallet address",
    )
)

payout = payments.transfer_usdc(
    contributor_id="hashed_contributor_id",
    destination_address="verified_contributor_address",
    amount_atomic=5_000_000,  # 5 USDC (six decimal places)
)
```

Transfers use a fresh UUID v4 idempotency key and wait until Circle reports a
terminal state. Only `COMPLETE` is returned as a successful payout. A polling
timeout includes the transaction ID and idempotency key so the existing
transaction can be resumed rather than submitted again.

MAINNET transfers require an exact confirmation string from
`CirclePaymentsClient.mainnet_confirmation(...)` for the chain, token, source
wallet, destination, and amount. USDC amounts are integers in atomic units;
floating-point amounts are not accepted.

## Development

Run the unit tests with:

```shell
PYTHONPATH=src python -m unittest discover -s tests
```

## Publishing

The GitHub Actions workflow runs when changes reach `main`, including after a
PR merge. It builds and validates both distribution formats and runs the tests
on each push. It publishes to PyPI only when the version in `pyproject.toml`
increases from the previous `main` commit; version decreases fail the workflow.

Before the first release:

1. In PyPI account settings, add a trusted publisher for project `py-datacents`,
   owner `djstearns`, repository `py-datacents`, workflow `publish.yml`, and
   GitHub environment `pypi`.
2. Create the `pypi` environment in GitHub repository settings and configure
   required reviewers for release approval.
3. Increase the version in `pyproject.toml` in a release PR, merge it to
   `main`, and approve the workflow deployment.

The workflow uses PyPI Trusted Publishing (OIDC); it does not require a stored
PyPI API token.
