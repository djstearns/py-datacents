# Home Assistant Weather Data Product Specification

Ossie semantic model: [weather-data-product.ossie.yaml](weather-data-product.ossie.yaml)

## Overview

This product stores weather observations reported by Home Assistant weather and
sensor entities. It is designed to support a small personal test deployment as
well as aggregated weather analysis. Each row represents one measurement at one
observation time.

The first release accepts current observations only; forecast periods and raw
Home Assistant payloads are not stored.

## Data Sources and Mapping

Use a Home Assistant weather entity or weather-related sensor. Map each
observation to one row:

- `temperature`, `dew_point`: numeric value in degrees Celsius (`C`)
- `humidity`: numeric relative humidity in percent (`%`)
- `pressure`: numeric atmospheric pressure in hectopascals (`hPa`)
- `wind_speed`, `wind_gust`: numeric speed in meters per second (`m/s`)
- `precipitation`: numeric amount in millimeters (`mm`)
- `uv_index`: numeric UV index (`index`)
- `visibility`: numeric distance in kilometers (`km`)
- `condition`: text condition such as `sunny`, `cloudy`, or `rainy` (`condition`)

Convert source values to these canonical units before upload. Omit readings
whose Home Assistant state is unavailable or invalid.

## Data Schema

```json
{
  "event_id": "uuid",
  "contributor_id": "pseudonymous_contributor_id",
  "event_timestamp": "ISO8601 datetime",
  "sensor_id": "pseudonymous_sensor_id",
  "measurement_type": "temperature|dew_point|humidity|pressure|wind_speed|wind_gust|precipitation|uv_index|visibility|condition",
  "value_number": 21.4,
  "value_text": null,
  "unit": "C",
  "location": {
    "country": "US",
    "state_province": "optional",
    "postal_code_prefix": "first 3 characters only",
    "timezone": "optional IANA timezone"
  }
}
```

For a `condition` observation, set `value_number` to `null` and put the
condition in `value_text`. For all numeric measurements, set `value_text` to
`null`. The table enforces this one-value shape.

The Snowflake bootstrap creates
`DATACENTS.WEATHER.WEATHER_SENSOR_READINGS` and the
`WEATHER_SENSOR_READINGS_HOURLY` numeric aggregate view.
For a manual end-to-end table smoke test after deployment, run
[`scripts/test_weather_product.sql`](../../scripts/test_weather_product.sql)
against the development account.

## Collection and Test Guidance

- Default test interval: 5 minutes; contributors can choose a less frequent
  interval.
- Generate a unique `event_id` for each reading.
- Reuse a pseudonymous `sensor_id` for the same sensor, but do not upload its
  raw Home Assistant `entity_id`, friendly name, or room name.
- Do not upload exact coordinates, street addresses, credentials, or the full
  state/attributes payload.
- A test payload can contain a single temperature observation:

```json
{
  "event_id": "b3f4a881-455f-4d4a-9b41-6b7419e5e1c0",
  "contributor_id": "test-contributor",
  "event_timestamp": "2026-01-15T12:00:00Z",
  "sensor_id": "test-weather-sensor",
  "measurement_type": "temperature",
  "value_number": 21.4,
  "value_text": null,
  "unit": "C",
  "location": {}
}
```

## Privacy and Retention

- Participation must be opt-in and pausable by the Home Assistant user.
- Contributor and sensor identifiers must be pseudonymous.
- Coarse location fields are optional; exact location and raw entity identifiers
  must not be sent.
- Apply the platform's standard deletion and retention policies to raw readings.

## Initial Use Cases

1. Verify end-to-end sensor upload from a personal Home Assistant instance.
2. Compare temperature, humidity, pressure, and precipitation trends over time.
3. Build hourly aggregates without exposing exact household locations.
