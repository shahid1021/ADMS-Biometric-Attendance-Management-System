"""Device API response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DeviceResponse(BaseModel):
    """Serialized registered device."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    serial_number: str
    device_name: str | None
    platform: str | None
    firmware_version: str | None
    last_seen_at: datetime
