from datetime import datetime, timezone
from uuid import uuid4


def electric_event(**overrides):
    event = {
        "event_id": str(uuid4()),
        "contributor_id": "hashed-user",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "reading_type": "instantaneous",
        "power_w": 500,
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
    event.update(overrides)
    return event
