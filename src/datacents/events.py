"""Validation and Snowflake column mapping for Datacents data-product events."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Sequence
from uuid import UUID


class EventValidationError(ValueError):
    """Raised when an event does not match its published data-product schema."""


@dataclass(frozen=True)
class Dataset:
    product: str
    table: str
    max_batch_size: int
    columns: Mapping[str, str]
    required: tuple[str, ...]


def _dataset(
    product: str,
    table: str,
    max_batch_size: int,
    columns: Mapping[str, str],
    required: tuple[str, ...],
) -> Dataset:
    return Dataset(product, table, max_batch_size, columns, required)


DATASETS: dict[str, Dataset] = {
    "utilities.electric_usage_events": _dataset(
        "utilities",
        "electric_usage_events",
        1000,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "reading_type": "READING_TYPE",
            "power_w": "POWER_W",
            "energy_kwh": "ENERGY_KWH",
            "voltage_v": "VOLTAGE_V",
            "current_a": "CURRENT_A",
            "power_factor": "POWER_FACTOR",
            "grid_import_kwh": "GRID_IMPORT_KWH",
            "grid_export_kwh": "GRID_EXPORT_KWH",
            "solar_production_kwh": "SOLAR_PRODUCTION_KWH",
            "battery_charge_kwh": "BATTERY_CHARGE_KWH",
            "location.country": "COUNTRY",
            "location.state_province": "STATE_PROVINCE",
            "location.postal_code_prefix": "POSTAL_CODE_PREFIX",
            "location.timezone": "TIMEZONE",
            "device_metadata.device_type": "DEVICE_TYPE",
            "device_metadata.manufacturer": "MANUFACTURER",
            "device_metadata.circuit_name": "CIRCUIT_NAME",
        },
        (
            "event_id",
            "contributor_id",
            "timestamp",
            "reading_type",
            "power_w",
            "energy_kwh",
            "location.country",
            "location.state_province",
            "location.postal_code_prefix",
            "location.timezone",
            "device_metadata.device_type",
            "device_metadata.manufacturer",
        ),
    ),
    "utilities.water_usage_events": _dataset(
        "utilities",
        "water_usage_events",
        1000,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "reading_type": "READING_TYPE",
            "flow_rate_lpm": "FLOW_RATE_LPM",
            "volume_liters": "VOLUME_LITERS",
            "location.country": "COUNTRY",
            "location.state_province": "STATE_PROVINCE",
            "location.postal_code_prefix": "POSTAL_CODE_PREFIX",
            "location.timezone": "TIMEZONE",
            "device_metadata.device_type": "DEVICE_TYPE",
            "device_metadata.manufacturer": "MANUFACTURER",
            "device_metadata.fixture_type": "FIXTURE_TYPE",
        },
        (
            "event_id",
            "contributor_id",
            "timestamp",
            "reading_type",
            "flow_rate_lpm",
            "volume_liters",
            "location.country",
            "location.state_province",
            "location.postal_code_prefix",
            "location.timezone",
            "device_metadata.device_type",
            "device_metadata.manufacturer",
        ),
    ),
    "content.media_playback_events": _dataset(
        "content",
        "media_playback_events",
        100,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "event_type": "EVENT_TYPE",
            "media_type": "MEDIA_TYPE",
            "platform": "PLATFORM",
            "content_metadata.genre": "GENRE",
            "content_metadata.content_rating": "CONTENT_RATING",
            "content_metadata.release_decade": "RELEASE_DECADE",
            "content_metadata.language": "LANGUAGE",
            "content_metadata.duration_seconds": "DURATION_SECONDS",
            "content_metadata.is_live": "IS_LIVE",
            "content_metadata.content_hash": "CONTENT_HASH",
            "playback_metadata.playback_duration_seconds": "PLAYBACK_DURATION_SECONDS",
            "playback_metadata.completion_percentage": "COMPLETION_PERCENTAGE",
            "playback_metadata.device_type": "DEVICE_TYPE",
            "playback_metadata.audio_quality": "AUDIO_QUALITY",
            "playback_metadata.video_quality": "VIDEO_QUALITY",
            "playback_metadata.playback_speed": "PLAYBACK_SPEED",
            "context.time_of_day": "TIME_OF_DAY",
            "context.day_of_week": "DAY_OF_WEEK",
            "context.is_weekend": "IS_WEEKEND",
            "context.device_room": "DEVICE_ROOM",
            "demographic.age_range": "AGE_RANGE",
            "demographic.household_size": "HOUSEHOLD_SIZE",
            "demographic.country": "COUNTRY",
            "demographic.timezone": "TIMEZONE",
        },
        (
            "event_id",
            "contributor_id",
            "timestamp",
            "event_type",
            "media_type",
            "platform",
        ),
    ),
    "content.voice_assistant_interactions": _dataset(
        "content",
        "voice_assistant_interactions",
        100,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "assistant_type": "ASSISTANT_TYPE",
            "interaction_type": "INTERACTION_TYPE",
            "domain": "DOMAIN",
            "intent_category": "INTENT_CATEGORY",
            "success": "SUCCESS",
            "follow_up": "FOLLOW_UP",
            "context.time_of_day": "TIME_OF_DAY",
            "context.day_of_week": "DAY_OF_WEEK",
            "context.device_room": "DEVICE_ROOM",
            "demographic.age_range": "AGE_RANGE",
            "demographic.household_size": "HOUSEHOLD_SIZE",
            "demographic.country": "COUNTRY",
            "demographic.timezone": "TIMEZONE",
        },
        (
            "event_id",
            "contributor_id",
            "timestamp",
            "assistant_type",
            "interaction_type",
            "domain",
            "intent_category",
            "success",
            "follow_up",
        ),
    ),
    "content.content_discovery_events": _dataset(
        "content",
        "content_discovery_events",
        100,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "discovery_method": "DISCOVERY_METHOD",
            "platform": "PLATFORM",
            "resulted_in_playback": "RESULTED_IN_PLAYBACK",
            "time_to_decision_seconds": "TIME_TO_DECISION_SECONDS",
        },
        (
            "event_id",
            "contributor_id",
            "timestamp",
            "discovery_method",
            "platform",
            "resulted_in_playback",
            "time_to_decision_seconds",
        ),
    ),
    "cybersecurity.network_security_events": _dataset(
        "cybersecurity",
        "network_security_events",
        500,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "event_type": "EVENT_TYPE",
            "severity": "SEVERITY",
            "source.ip_prefix": "SOURCE_IP_PREFIX",
            "source.country": "SOURCE_COUNTRY",
            "source.asn": "SOURCE_ASN",
            "source.is_internal": "SOURCE_IS_INTERNAL",
            "source.device_type": "SOURCE_DEVICE_TYPE",
            "destination.ip_prefix": "DESTINATION_IP_PREFIX",
            "destination.port": "DESTINATION_PORT",
            "destination.protocol": "DESTINATION_PROTOCOL",
            "destination.service": "DESTINATION_SERVICE",
            "attack_metadata.attack_type": "ATTACK_TYPE",
            "attack_metadata.attack_signature_id": "ATTACK_SIGNATURE_ID",
            "attack_metadata.attack_category": "ATTACK_CATEGORY",
            "attack_metadata.payload_hash": "PAYLOAD_HASH",
            "attack_metadata.packet_count": "PACKET_COUNT",
            "attack_metadata.byte_count": "BYTE_COUNT",
            "detection_metadata.detection_method": "DETECTION_METHOD",
            "detection_metadata.detector": "DETECTOR",
            "detection_metadata.confidence_score": "CONFIDENCE_SCORE",
            "detection_metadata.false_positive_likelihood": "FALSE_POSITIVE_LIKELIHOOD",
            "response_action.action_taken": "ACTION_TAKEN",
            "response_action.automated": "AUTOMATED",
            "response_action.rule_id": "RULE_ID",
            "location.country": "LOCATION_COUNTRY",
            "location.state_province": "STATE_PROVINCE",
            "location.timezone": "TIMEZONE",
            "location.network_type": "NETWORK_TYPE",
        },
        ("event_id", "contributor_id", "timestamp", "event_type", "severity"),
    ),
    "cybersecurity.iot_device_security_events": _dataset(
        "cybersecurity",
        "iot_device_security_events",
        500,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "event_type": "EVENT_TYPE",
            "device.device_category": "DEVICE_CATEGORY",
            "device.manufacturer": "MANUFACTURER",
            "device.model_category": "MODEL_CATEGORY",
            "device.firmware_version_hash": "FIRMWARE_VERSION_HASH",
            "device.age_months": "AGE_MONTHS",
            "vulnerability.vulnerability_type": "VULNERABILITY_TYPE",
            "vulnerability.cve_id": "CVE_ID",
            "vulnerability.cvss_score": "CVSS_SCORE",
            "vulnerability.exploited": "EXPLOITED",
            "behavioral_anomaly.anomaly_type": "ANOMALY_TYPE",
            "behavioral_anomaly.baseline_deviation_score": "BASELINE_DEVIATION_SCORE",
            "behavioral_anomaly.traffic_destination_country": "TRAFFIC_DESTINATION_COUNTRY",
            "behavioral_anomaly.data_volume_mb": "DATA_VOLUME_MB",
        },
        ("event_id", "contributor_id", "timestamp", "event_type"),
    ),
    "cybersecurity.authentication_events": _dataset(
        "cybersecurity",
        "authentication_events",
        500,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "event_type": "EVENT_TYPE",
            "access_method": "ACCESS_METHOD",
            "device_type": "DEVICE_TYPE",
            "authentication.auth_type": "AUTH_TYPE",
            "authentication.attempt_count": "ATTEMPT_COUNT",
            "authentication.success": "SUCCESS",
            "authentication.lockout_triggered": "LOCKOUT_TRIGGERED",
            "source.ip_prefix": "SOURCE_IP_PREFIX",
            "source.country": "SOURCE_COUNTRY",
            "source.is_tor": "SOURCE_IS_TOR",
            "source.is_vpn": "SOURCE_IS_VPN",
            "source.is_known_device": "SOURCE_IS_KNOWN_DEVICE",
            "context.time_since_last_access_hours": "TIME_SINCE_LAST_ACCESS_HOURS",
            "context.unusual_time": "UNUSUAL_TIME",
            "context.unusual_location": "UNUSUAL_LOCATION",
        },
        (
            "event_id",
            "contributor_id",
            "timestamp",
            "event_type",
            "access_method",
            "device_type",
            "authentication.auth_type",
            "authentication.attempt_count",
            "authentication.success",
            "authentication.lockout_triggered",
        ),
    ),
    "cybersecurity.malware_threat_events": _dataset(
        "cybersecurity",
        "malware_threat_events",
        500,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "timestamp": "TIMESTAMP",
            "threat_type": "THREAT_TYPE",
            "detection_source": "DETECTION_SOURCE",
            "malware_family": "MALWARE_FAMILY",
            "ioc.domain_hash": "IOC_DOMAIN_HASH",
            "ioc.ip_prefix": "IOC_IP_PREFIX",
            "ioc.file_hash": "IOC_FILE_HASH",
            "ioc.url_category": "URL_CATEGORY",
            "impact.devices_affected": "DEVICES_AFFECTED",
            "impact.data_encrypted": "DATA_ENCRYPTED",
            "impact.data_exfiltrated": "DATA_EXFILTRATED",
            "impact.service_disrupted": "SERVICE_DISRUPTED",
            "remediation.action_taken": "REMEDIATION_ACTION",
            "remediation.successful": "REMEDIATION_SUCCESSFUL",
            "remediation.time_to_remediation_minutes": "TIME_TO_REMEDIATION_MINUTES",
        },
        ("event_id", "contributor_id", "timestamp", "threat_type", "detection_source"),
    ),
    "weather.weather_sensor_readings": _dataset(
        "weather",
        "weather_sensor_readings",
        1000,
        {
            "event_id": "EVENT_ID",
            "contributor_id": "CONTRIBUTOR_ID",
            "event_timestamp": "EVENT_TIMESTAMP",
            "sensor_id": "SENSOR_ID",
            "measurement_type": "MEASUREMENT_TYPE",
            "value_number": "VALUE_NUMBER",
            "value_text": "VALUE_TEXT",
            "unit": "UNIT",
            "location.country": "COUNTRY",
            "location.state_province": "STATE_PROVINCE",
            "location.postal_code_prefix": "POSTAL_CODE_PREFIX",
            "location.timezone": "TIMEZONE",
        },
        (
            "event_id",
            "contributor_id",
            "event_timestamp",
            "sensor_id",
            "measurement_type",
            "unit",
        ),
    ),
}


def _get_path(event: Mapping[str, Any], path: str) -> Any:
    value: Any = event
    for component in path.split("."):
        if not isinstance(value, Mapping) or component not in value:
            return None
        value = value[component]
    return value


def _parse_timestamp(value: Any) -> tuple[datetime, str]:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise EventValidationError("timestamp must be an ISO 8601 datetime") from exc
    else:
        raise EventValidationError("timestamp must be an ISO 8601 datetime")

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EventValidationError("timestamp must include a timezone")
    parsed = parsed.astimezone(timezone.utc)
    return parsed, parsed.isoformat()


def _number(value: Any, path: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EventValidationError(f"{path} must be a number")
    if not math.isfinite(value):
        raise EventValidationError(f"{path} must be finite")
    return value


def _validate_private_fields(dataset_name: str, event: Mapping[str, Any]) -> None:
    if dataset_name.startswith("utilities."):
        postal_prefix = _get_path(event, "location.postal_code_prefix")
        if not isinstance(postal_prefix, str) or not re.fullmatch(r"\d{3}", postal_prefix):
            raise EventValidationError(
                "postal_code_prefix must contain only the first three digits"
            )

    if dataset_name == "cybersecurity.network_security_events":
        paths = ("source.ip_prefix", "destination.ip_prefix")
    elif dataset_name == "cybersecurity.authentication_events":
        paths = ("source.ip_prefix",)
    elif dataset_name == "cybersecurity.malware_threat_events":
        paths = ("ioc.ip_prefix",)
    else:
        paths = ()
    for path in paths:
        value = _get_path(event, path)
        if value is not None:
            if not isinstance(value, str):
                raise EventValidationError(f"{path} must be a masked IPv4 prefix")
            match = re.fullmatch(r"(\d{1,3})\.(\d{1,3})\.[xX]\.[xX]", value)
            if match is None or any(int(octet) > 255 for octet in match.groups()):
                raise EventValidationError(
                    f"{path} must contain only a /16 IPv4 prefix (a.b.x.x)"
                )


def _flatten(
    event: Mapping[str, Any], dataset: Dataset, path: str = ""
) -> dict[str, Any]:
    flattened: dict[str, Any] = {}
    for key, value in event.items():
        if not isinstance(key, str):
            raise EventValidationError("event field names must be strings")
        current_path = f"{path}.{key}" if path else key
        if isinstance(value, Mapping):
            if not value and not any(
                column.startswith(f"{current_path}.")
                for column in dataset.columns
            ):
                raise EventValidationError(
                    f"field {current_path!r} is not defined by the "
                    "data-product specification"
                )
            flattened.update(_flatten(value, dataset, current_path))
            continue
        if current_path not in dataset.columns:
            raise EventValidationError(
                f"field {current_path!r} is not defined by the "
                "data-product specification"
            )
        if current_path in {"timestamp", "event_timestamp"}:
            parsed, value = _parse_timestamp(value)
            if dataset.product == "cybersecurity":
                parsed = (parsed + timedelta(seconds=30)).replace(
                    second=0, microsecond=0
                )
                value = parsed.isoformat()
        flattened[dataset.columns[current_path]] = value
    return flattened


def _validate_event(dataset_name: str, event: Mapping[str, Any]) -> dict[str, Any]:
    dataset = DATASETS[dataset_name]
    if not isinstance(event, Mapping):
        raise EventValidationError("each event must be a mapping")

    for path in dataset.required:
        if _get_path(event, path) is None:
            raise EventValidationError(f"required field {path!r} is missing")

    event_id = _get_path(event, "event_id")
    if not isinstance(event_id, str):
        raise EventValidationError("event_id must be a UUID string")
    try:
        event_id = str(UUID(event_id))
    except ValueError as exc:
        raise EventValidationError("event_id must be a UUID string") from exc
    contributor_id = _get_path(event, "contributor_id")
    if not isinstance(contributor_id, str) or not contributor_id.strip():
        raise EventValidationError("contributor_id must be a non-empty hashed ID")

    timestamp_path = (
        "event_timestamp" if dataset_name == "weather.weather_sensor_readings" else "timestamp"
    )
    parsed_timestamp, _ = _parse_timestamp(_get_path(event, timestamp_path))
    if dataset.product == "utilities":
        now = datetime.now(timezone.utc)
        try:
            oldest_allowed = now.replace(year=now.year - 10)
        except ValueError:
            oldest_allowed = now.replace(year=now.year - 10, day=28)
        if parsed_timestamp > now:
            raise EventValidationError("timestamp cannot be in the future")
        if parsed_timestamp < oldest_allowed:
            raise EventValidationError("timestamp cannot be more than 10 years old")

    if dataset_name == "utilities.electric_usage_events":
        power_w = _number(_get_path(event, "power_w"), "power_w")
        energy_kwh = _number(_get_path(event, "energy_kwh"), "energy_kwh")
        if power_w < 0 or power_w >= 50_000:
            raise EventValidationError("power_w must be >= 0 and < 50000")
        if energy_kwh < 0:
            raise EventValidationError("energy_kwh must be non-negative")
        reading_type = _get_path(event, "reading_type")
        if not isinstance(reading_type, str) or reading_type not in {
            "instantaneous",
            "cumulative",
        }:
            raise EventValidationError("reading_type must be instantaneous or cumulative")
    elif dataset_name == "utilities.water_usage_events":
        flow_rate = _number(_get_path(event, "flow_rate_lpm"), "flow_rate_lpm")
        volume_liters = _number(_get_path(event, "volume_liters"), "volume_liters")
        if flow_rate < 0 or flow_rate >= 100:
            raise EventValidationError("flow_rate_lpm must be >= 0 and < 100")
        if volume_liters < 0:
            raise EventValidationError("volume_liters must be non-negative")
        reading_type = _get_path(event, "reading_type")
        if not isinstance(reading_type, str) or reading_type not in {
            "instantaneous",
            "cumulative",
        }:
            raise EventValidationError("reading_type must be instantaneous or cumulative")
    elif dataset_name == "weather.weather_sensor_readings":
        measurement_type = _get_path(event, "measurement_type")
        units = {
            "temperature": "C",
            "dew_point": "C",
            "humidity": "%",
            "pressure": "hPa",
            "wind_speed": "m/s",
            "wind_gust": "m/s",
            "precipitation": "mm",
            "uv_index": "index",
            "visibility": "km",
            "condition": "condition",
        }
        if not isinstance(measurement_type, str) or measurement_type not in units:
            raise EventValidationError("measurement_type is not supported")
        if _get_path(event, "unit") != units[measurement_type]:
            raise EventValidationError(
                f"unit for {measurement_type} must be {units[measurement_type]!r}"
            )
        value_number = _get_path(event, "value_number")
        value_text = _get_path(event, "value_text")
        if measurement_type == "condition":
            if value_number is not None or not isinstance(value_text, str) or not value_text:
                raise EventValidationError(
                    "condition readings require value_text and null value_number"
                )
        else:
            if value_text is not None:
                raise EventValidationError(
                    "numeric readings require null value_text"
                )
            _number(value_number, "value_number")
        sensor_id = _get_path(event, "sensor_id")
        if not isinstance(sensor_id, str) or not sensor_id.strip():
            raise EventValidationError("sensor_id must be a non-empty pseudonymous ID")
        postal_prefix = _get_path(event, "location.postal_code_prefix")
        if postal_prefix is not None and (
            not isinstance(postal_prefix, str) or len(postal_prefix) > 3
        ):
            raise EventValidationError(
                "postal_code_prefix must contain at most the first three characters"
            )

    if dataset_name == "content.media_playback_events":
        event_type = _get_path(event, "event_type")
        if not isinstance(event_type, str) or event_type not in {
            "play",
            "pause",
            "stop",
            "skip",
            "seek",
            "complete",
        }:
            raise EventValidationError("event_type is not a supported media event")
        media_type = _get_path(event, "media_type")
        if not isinstance(media_type, str) or media_type not in {
            "movie",
            "tv_show",
            "music",
            "podcast",
            "audiobook",
            "youtube",
            "game",
        }:
            raise EventValidationError("media_type is not supported")
        percentage = _get_path(event, "playback_metadata.completion_percentage")
        if percentage is not None:
            percentage = _number(percentage, "completion_percentage")
            if not 0 <= percentage <= 100:
                raise EventValidationError(
                    "completion_percentage must be between 0 and 100"
                )
        played = _get_path(event, "playback_metadata.playback_duration_seconds")
        duration = _get_path(event, "content_metadata.duration_seconds")
        if played is not None and duration is not None:
            played = _number(played, "playback_duration_seconds")
            duration = _number(duration, "duration_seconds")
            if played > duration * 1.1:
                raise EventValidationError(
                    "playback duration cannot exceed content duration by more than 10%"
                )
    elif dataset_name == "content.voice_assistant_interactions":
        assistant_type = _get_path(event, "assistant_type")
        if not isinstance(assistant_type, str) or assistant_type not in {
            "alexa",
            "google_assistant",
            "siri",
        }:
            raise EventValidationError("assistant_type is not supported")
    elif dataset_name == "content.content_discovery_events":
        discovery_method = _get_path(event, "discovery_method")
        if not isinstance(discovery_method, str) or discovery_method not in {
            "browse",
            "search",
            "recommendation",
            "autoplay",
            "notification",
        }:
            raise EventValidationError("discovery_method is not supported")

    if dataset_name == "cybersecurity.network_security_events":
        severity = _get_path(event, "severity")
        if not isinstance(severity, str) or severity not in {
            "low",
            "medium",
            "high",
            "critical",
        }:
            raise EventValidationError("severity must be low, medium, high, or critical")

    _validate_private_fields(dataset_name, event)
    return _flatten(event, dataset)


def validate_and_flatten_batch(
    dataset_name: str, events: Sequence[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Validate a batch against a data-product schema and map it to columns."""
    try:
        dataset = DATASETS[dataset_name]
    except KeyError as exc:
        raise EventValidationError(f"unknown dataset {dataset_name!r}") from exc

    if len(events) > dataset.max_batch_size:
        raise EventValidationError(
            f"{dataset_name} accepts at most {dataset.max_batch_size} events per batch"
        )
    if not events:
        return []

    rows = [_validate_event(dataset_name, event) for event in events]
    for row in rows:
        row["EVENT_ID"] = str(UUID(row["EVENT_ID"]))
    event_ids = [row["EVENT_ID"] for row in rows]
    if len(event_ids) != len(set(event_ids)):
        raise EventValidationError("a batch cannot contain duplicate event_id values")

    if dataset.product == "utilities":
        contributor_timestamps = [
            (row["CONTRIBUTOR_ID"], row["TIMESTAMP"]) for row in rows
        ]
        if len(contributor_timestamps) != len(set(contributor_timestamps)):
            raise EventValidationError(
                "a batch cannot contain duplicate contributor/timestamp readings"
            )
    return rows
